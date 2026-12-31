---
name: aus-plant-blender
description: >-
  Creates realistic, botanically accurate 3D plant models in Blender 5.x (Cycles
  + Metal GPU + AgX), saves reference images and notes to refs/<plant>/, and
  renders 1200x1200 previews. Use when adding or modifying Australian garden
  plants, creating .blend files from prompts, or implementing plant backlog
  prompts.
---

# Australian Garden Plant Blender Workflow

## Workflow Checklist

1. **Fetch & save references** to `refs/<plant_slug>/`:
   - **If the user provides links/images**: run `python3 .agents/skills/aus-plant-blender/scripts/fetch_refs.py "<plant_name>" "<url1>" "<url2>" ...`
   - **If the user does NOT provide images/links**:
     1. Run `search_web` using the plant name and botanical keywords (habit, leaves, flowers, fruit, Australian cultivars) to identify the exact species and morphology.
     2. Search Wikipedia and download images automatically by running `python3 .agents/skills/aus-plant-blender/scripts/fetch_refs.py "<plant_name>"` (without URLs, it searches Wikipedia for the plant keywords and downloads the top matching article images), and pass any additional image/Wikipedia URLs found via `search_web`.
   - Inspect all downloaded images with `read_file` to verify leaf shape, basal sheath, flower/spike morphology, and habit, and use them to guide the Blender model.
   - Save botanical notes and source URLs in `refs/<plant_slug>/references.md`.
2. **Reset Blender & configure Cycles**:
   - Always use `bpy.ops.wm.read_homefile(use_empty=True)` (never `read_factory_settings`, which disables the MCP addon).
   - Use `blender_plant_kit.setup_scene()` to configure Cycles, Metal GPU, AgX, and standard collections (`<Plant>_Foliage`, `<Plant>_Flowers`, `Garden_Ground`, `Studio_Rig`).
3. **Build botanical geometry** via `bmesh`:
   - **Foliage**: Multi-crown rhizome clump, 3-vertex-wide (concavo-convex/keeled) blades with UV `(u=width, v=length)` and `LeafData` float_color `(rand, age, dryness, 1.0)`. Match species-specific leaf apex (e.g. *Lomandra* 2–3-toothed notch vs *Dianella*/*Liriope* acute tip).
   - **Inflorescence**: Species-accurate scape/panicle/raceme with separate material slots for stems, bracts, outer/inner tepals, anthers, and berries.
   - **Ground**: Use `blender_plant_kit.build_garden_ground()` for the 12 m × 12 m mulch bed, 2,000+ organic bark chips, and sandstone pebbles.
4. **Create procedural shaders**:
   - Look up Principled BSDF by type: `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")`.
   - Use `blender_plant_kit.build_leaf_shader()` and `build_organic_mat()` for waxy cuticle, parallel venation bump, subsurface scattering, and dry tips.
5. **Light, inspect, save & render**:
   - Use `blender_plant_kit.setup_lighting_and_camera()` (Nishita sky + afternoon sun + 50 mm f/5.6 DoF camera).
   - Preview with `look` (`mode="camera"` and close-up `mode="angles"` on flowers).
   - Save generator script to `scripts/generate_<plant_slug>.py`, Blender scene to `blends/<plant_slug>.blend`, and 1200×1200 (96 samples) render to `renders/<plant_slug>_preview.png`.
6. **Create Plant Info Sheet (`docs/plants/<plant_slug>.md`)**:
   - Generate a Markdown horticultural info sheet following [info_sheet_template.md](info_sheet_template.md) (inspired by Ozbreed's *Yalba* info sheet and `bestplants.com.au/where-it-works/sydney-central-nsw/`).
   - Include **Description**, **Uses**, **Position**, **Size**, **Density**, **Soil Type**, **Flowering**, **Best Planting Time**, **Care**, and **Where It Works** (Australian states/territories: QLD, NSW, ACT, VIC, TAS, NT, SA, WA).
   - If the user provides these fields in the prompt, use them; otherwise populate them accurately from `search_web` and Wikipedia extracts.
   - Link the rendered preview (`../../renders/<plant_slug>_preview.png`) and Blender file (`../../blends/<plant_slug>.blend`).

## Helper Scripts

- **`scripts/fetch_refs.py`**: Resolves Wikipedia pages/API images and `share.google` redirects, downloads images into `refs/<plant_slug>/`, and avoids duplicate downloads.
- **`scripts/blender_plant_kit.py`**: Importable inside Blender `execute_blender_code` (`sys.path.insert(0, ".agents/skills/aus-plant-blender/scripts")`) providing:
  - `setup_scene(collections)`
  - `build_garden_ground(rng, chip_count=2200, pebble_count=8)`
  - `build_leaf_shader(name, col_deep, col_fresh, sheath_col, dry_col)`
  - `build_organic_mat(name, col_a, col_b, rough=0.4, sss=0.12, coat=0.0, noise_scale=40.0, bump_str=0.08)`
  - `setup_lighting_and_camera(cam_loc, target_loc, focus_dist)`
