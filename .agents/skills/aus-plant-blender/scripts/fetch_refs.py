#!/usr/bin/env python3
"""
Fetch botanical reference pages and images (Wikipedia + share.google + direct URLs)
into <repo_root>/refs/<plant_slug>/.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA_BOT = "AusGardenPlantsBot/1.0 (local)"
UA_BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def download_file(url: str, out_path: str, ua: str = UA_BROWSER) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=20) as r, open(out_path, "wb") as f:
        data = r.read()
        f.write(data)
    return len(data)


def fetch_url_json(url: str) -> dict:
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA_BOT})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(3.0 * (attempt + 1))
                continue
            raise


def fetch_wikipedia_images(title: str, refs_dir: str, limit: int = 3) -> list[str]:
    saved = []
    api = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "titles": title,
        "prop": "images|extracts",
        "explaintext": "1",
        "exintro": "1",
        "imlimit": "15",
        "format": "json",
    })
    data = fetch_url_json(api)

    imgs = []
    for p in data.get("query", {}).get("pages", {}).values():
        ext = p.get("extract", "")
        if ext:
            with open(os.path.join(refs_dir, f"{slugify(title)}_extract.txt"), "w") as f:
                f.write(ext)
        for im in p.get("images", []):
            t = im["title"]
            if t.lower().endswith((".jpg", ".jpeg", ".png")) and not any(
                skip in t.lower() for skip in ("commons-logo", "wiki", "edit-icon", "ambox", "symbol", "map", "range")
            ):
                imgs.append(t)

    if not imgs:
        return saved

    time.sleep(1.0)
    api2 = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "titles": "|".join(imgs[:limit]),
        "prop": "imageinfo",
        "iiprop": "url|size",
        "iiurlwidth": "1024",
        "format": "json",
    })
    data2 = fetch_url_json(api2)

    for p2 in data2.get("query", {}).get("pages", {}).values():
        for ii in p2.get("imageinfo", []):
            iu = (ii.get("thumburl") or ii["url"]).split("?")[0]
            fname = os.path.basename(urllib.parse.unquote(ii["url"].split("?")[0]))
            out_path = os.path.join(refs_dir, fname)
            if not os.path.exists(out_path):
                time.sleep(1.2)
                try:
                    nbytes = download_file(iu, out_path, ua=UA_BOT)
                    print(f"Saved {fname} ({ii.get('width')}x{ii.get('height')}, {nbytes} bytes)")
                    saved.append(fname)
                except Exception as e:
                    print(f"Failed {fname}: {e}")
    return saved


def resolve_share_google(url: str) -> list[str]:
    code = url.rstrip("/").split("/")[-1]
    u = f"https://www.google.com/share.google?q={code}"
    req = urllib.request.Request(u, headers={"User-Agent": UA_BROWSER})
    with urllib.request.urlopen(req, timeout=15) as r:
        html = r.read().decode("utf-8", errors="ignore")
    urls = re.findall(r'https?://[^\s"\'<>]+', html)
    return [
        x.replace("&amp;", "&")
        for x in urls
        if not any(d in x for d in ("google.com", "gstatic.com", "w3.org", "googleapis.com", "schema.org"))
    ]


def search_wikipedia(query: str, limit: int = 2) -> list[str]:
    """Search Wikipedia for matching plant articles when no URLs are provided."""
    api = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": str(limit),
        "format": "json",
    })
    data = fetch_url_json(api)
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def main():
    if len(sys.argv) < 2:
        print("Usage: fetch_refs.py <plant_name> [url1 url2 ...]")
        sys.exit(1)

    plant_name = sys.argv[1]
    urls = sys.argv[2:]
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
    refs_dir = os.path.join(repo_root, "refs", slugify(plant_name))
    os.makedirs(refs_dir, exist_ok=True)
    print(f"Saving references to {refs_dir}")

    if not urls:
        titles = search_wikipedia(plant_name, limit=2)
        print(f"No URLs provided; Wikipedia search for '{plant_name}' matched: {titles}")
        for title in titles:
            fetch_wikipedia_images(title, refs_dir)
        return

    seen_urls = set()
    for idx, u in enumerate(urls, 1):
        if "en.wikipedia.org/wiki/" in u:
            title = urllib.parse.unquote(u.split("/wiki/")[-1])
            fetch_wikipedia_images(title, refs_dir)
        elif "share.google/" in u:
            resolved = resolve_share_google(u)
            img_urls = [x for x in resolved if any(e in x.lower() for e in (".jpg", ".jpeg", ".png", ".webp"))]
            target = img_urls[0] if img_urls else (resolved[0] if resolved else None)
            if target and target not in seen_urls:
                seen_urls.add(target)
                ext = ".png" if ".png" in target.lower() else (".webp" if ".webp" in target.lower() else ".jpg")
                fname = f"{slugify(plant_name)}_ref_{idx}{ext}"
                try:
                    nbytes = download_file(target, os.path.join(refs_dir, fname))
                    print(f"Saved {fname} from {target} ({nbytes} bytes)")
                except Exception as e:
                    print(f"Failed {target}: {e}")
        else:
            fname = os.path.basename(urllib.parse.urlparse(u).path) or f"ref_{idx}.jpg"
            try:
                nbytes = download_file(u, os.path.join(refs_dir, fname))
                print(f"Saved {fname} ({nbytes} bytes)")
            except Exception as e:
                print(f"Failed {u}: {e}")


if __name__ == "__main__":
    main()
