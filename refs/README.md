# Botanical References (`refs/`)

Reference images, Wikipedia extracts, and botanical morphology notes organized by plant slug.

## Subdirectories

- `corymbia_aparrerinja/` — Ghost Gum reference photo.
- `mat_rushes/` — *Lomandra longifolia* botanical plates, habit photos, spike close-ups, and `references.md`.
- `flax_lilies/` — *Dianella caerulea* habit, flower, berry, and botanical plate references plus `references.md`.
- `lilyturfs/` — *Liriope muscari* flower spike and habit photos plus `references.md`.

## Adding New References

Use the shared fetcher script from the `aus-plant-blender` skill:

```bash
python3 .agents/skills/aus-plant-blender/scripts/fetch_refs.py "<plant_name>" "<url1>" "<url2>"
```

It automatically resolves Wikipedia API images and `share.google` redirects and saves them to `refs/<plant_slug>/`.
