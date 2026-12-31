# Australian Garden Plants (Blender 5.x)

Botanically accurate 3D procedural plant models, Blender scenes, and Cycles renders for Australian native and garden plants.

## Project Structure

```
Aus-garden-plants/
├── README.md                  # Project overview & directory guide
├── QUICKSTART.md              # Fast-track guide to open, render, or add plants
├── blends/                    # Saved Blender (.blend) scenes
│   └── README.md
├── renders/                   # Rendered 1200x1200 Cycles preview images
├── scripts/                   # Standalone Blender Python generator scripts
├── refs/                      # Botanical reference images & notes per species
│   └── README.md
├── docs/                      # Detailed documentation for scripts, blends, refs
│   ├── scripts.md
│   ├── blends.md
│   └── references.md
├── .agents/skills/            # Reusable agent skill & shared plant kit
│   └── aus-plant-blender/
└── TODOs/                     # Backlog prompts & tasks
```

## Available Plants

| Plant | Species | Blend File | Preview |
|---|---|---|---|
| Ghost Gum | *Corymbia aparrerinja* | `blends/corymbia_aparrerinja.blend` | `renders/corymbia_aparrerinja_preview.png` |
| Mat Rush | *Lomandra longifolia* | `blends/mat_rushes.blend` | `renders/mat_rushes_preview.png` |
| Flax Lily | *Dianella caerulea* | `blends/flax_lilies.blend` | `renders/flax_lilies_preview.png` |
| Lilyturf | *Liriope muscari* | `blends/lilyturfs.blend` | `renders/lilyturfs_preview.png` |

## Render Gallery & Documentation

- **[Plant & Turf Render Gallery (`docs/gallery.md`)](docs/gallery.md)** — Visual catalog of all 58 rendered `.blend` models
- **[WIP / Needs Fix Gallery (`docs/gallery-needs-fix.md`)](docs/gallery-needs-fix.md)** — 6 plants currently marked WIP (needs fix)
- [Quickstart Guide](QUICKSTART.md)
- [Scripts Guide](docs/scripts.md)
- [Blends Guide](docs/blends.md)
- [References Guide](docs/references.md)
