# Scripts Guide

## Generator Scripts (`scripts/`)

### `scripts/generate_gum_tree.py`
Procedural Ghost Gum (*Corymbia aparrerinja*) generator creating trunk, branching canopy, foliage sprigs, outback ground, and lighting.

### `scripts/generate_lilyturf.py`
Procedural Lilyturf (*Liriope muscari*) generator using `blender_plant_kit.py`:
- Builds 330 arching strap-like leaves across 19 rhizome crowns (`Lilyturf_Foliage`).
- Builds 12 purple raceme flower spikes with 22 whorls of lilac-purple buds, 6-tepaled flowers, and yellow anthers (`Lilyturf_Spikes`).
- Generates the mulch bed, 2,000 bark chips, and 7 pebbles (`Garden_Ground`).
- Saves `blends/lilyturfs.blend` and renders `renders/lilyturfs_preview.png`.

**Run:**
```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_lilyturf.py
```

## Shared Skill Utilities (`.agents/skills/aus-plant-blender/scripts/`)

### `fetch_refs.py`
Downloads Wikipedia extracts/images and resolves `share.google` links into `refs/<plant_slug>/`.

```bash
python3 .agents/skills/aus-plant-blender/scripts/fetch_refs.py "mat_rushes" "https://en.wikipedia.org/wiki/Lomandra"
```

### `blender_plant_kit.py`
Reusable Blender 5.x module imported by plant generator scripts:
- `setup_scene(collections, samples=96)` — Resets scene, enables Cycles + Metal GPU + AgX, creates collections.
- `build_garden_ground(rng, chip_count=2200, pebble_count=8)` — Builds organic humus mound, bark chips, and sandstone pebbles.
- `build_leaf_shader(...)` — Procedural leaf shader with parallel venation bump, basal sheath tint, waxy coat, subsurface scattering, and dry tips.
- `build_organic_mat(...)` — Procedural organic shader for stems, petals, buds, anthers, and berries.
- `setup_lighting_and_camera(...)` — Nishita daylight sky, afternoon sun lamp, and 50 mm f/5.6 DoF `Camera_Hero`.
