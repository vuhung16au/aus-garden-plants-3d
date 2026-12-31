# Quickstart

## Prerequisites

- **Blender 5.x** (`/Applications/Blender.app/Contents/MacOS/Blender` on macOS)
- **Python 3.10+** (for reference fetching)

## 1. Open an Existing `.blend` Scene

Open any file in `blends/` directly in Blender, e.g.:

```bash
open blends/mat_rushes.blend
```

All scenes are pre-configured for **Cycles** (Metal GPU on macOS, AgX color management, 1200×1200 resolution). Press **F12** in Blender to render.

## 2. Regenerate & Render via CLI

Run a generator script in background mode without opening the Blender UI:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_lilyturf.py
```

This rebuilds the geometry, saves `blends/lilyturfs.blend`, and renders `renders/lilyturfs_preview.png`.

## 3. Add a New Plant

1. Fetch reference images and Wikipedia extracts into `refs/<plant_slug>/`:
   ```bash
   python3 .agents/skills/aus-plant-blender/scripts/fetch_refs.py "kangaroo_paw" "https://en.wikipedia.org/wiki/Anigozanthos"
   ```
2. Create a new script `scripts/generate_<plant_slug>.py` importing `.agents/skills/aus-plant-blender/scripts/blender_plant_kit.py` for scene setup, mulch ground, leaf/organic shaders, and daylight lighting.
3. Run it with `Blender -b --python scripts/generate_<plant_slug>.py` (or ask your AI agent using the `aus-plant-blender` skill).
