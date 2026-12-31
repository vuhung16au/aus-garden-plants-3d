# References Guide

Each folder under `refs/<plant_slug>/` stores the visual and botanical source material used to model that species accurately in Blender.

## Contents per Plant

- **Downloaded photos & botanical plates** (`.jpg`, `.png`) — Used to verify silhouette, leaf width/arch, basal sheath color, flower structure, and ground mulch context.
- **Wikipedia text extracts** (`*_extract.txt`) — Quick botanical descriptions.
- **`references.md`** — Curated summary of source URLs and key diagnostic morphological traits to model (e.g., *Lomandra*'s 2–3-toothed leaf apex and spiny bracts vs. *Dianella*'s conduplicate sheath and yellow-anthered blue star flowers).

## Workflow

1. Run `fetch_refs.py` to populate `refs/<plant_slug>/`.
2. Inspect the images before writing geometry so proportions, colors, and diagnostic features match real specimens.
3. Document the key traits in `refs/<plant_slug>/references.md` for future iterations.
