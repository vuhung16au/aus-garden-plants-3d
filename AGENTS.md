# AGENTS.md — Australian Garden Plants

Guidance for AI coding agents working in this repository.

## Primary Workflow Skill

When adding, modifying, or rendering any plant or turf model, **read and follow** [`.agents/skills/aus-plant-blender/SKILL.md`](.agents/skills/aus-plant-blender/SKILL.md).

- **If the user provides reference links/images:** pass them to `.agents/skills/aus-plant-blender/scripts/fetch_refs.py`.
- **If the user does NOT provide images:** run `search_web` for botanical morphology and run `fetch_refs.py "<plant_name>"` (with no URLs) to search Wikipedia and download reference images into `refs/<plant_slug>/`, then inspect them before modeling.

## Repository Layout & Output Paths

Keep the repository root clean (only `README.md`, `QUICKSTART.md`, `AGENTS.md` at root). Always place generated artifacts in their designated directories:

- `scripts/generate_<plant_slug>.py` — Standalone Blender Python generator scripts (import `blender_plant_kit.py` from `.agents/skills/aus-plant-blender/scripts/`).
- `blends/<plant_slug>.blend` — Saved Blender 5.x scenes (do not commit `.blend1` auto-backups).
- `renders/<plant_slug>_preview.png` — 1200×1200 Cycles preview renders (96 samples, AgX).
- `refs/<plant_slug>/` — Downloaded reference images, Wikipedia extracts, and `references.md`.
- `docs/plants/<plant_slug>.md` — Horticultural info sheet following [`.agents/skills/aus-plant-blender/info_sheet_template.md`](.agents/skills/aus-plant-blender/info_sheet_template.md) (Description, Uses, Position, Size, Density, Soil Type, Flowering, Best Planting Time, Care, Where It Works).

## Blender 5.x & Performance Conventions

- **Scene reset:** Use `blender_plant_kit.setup_scene()` or `bpy.ops.wm.read_homefile(use_empty=True)`. Never call `bpy.ops.wm.read_factory_settings()` in a live MCP Blender session (it unregisters the MCP addon).
- **Shader nodes:** Look up nodes by `type` (e.g., `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")`), never by localized name.
- **`bmesh` performance:** When tagging newly created primitives (`create_icosphere`, `create_cube`), iterate `v.link_faces` (`O(1)`) rather than scanning `bm.faces` (`O(N²)`).
- **Headless execution:** Prefer running generator scripts via:
  ```bash
  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_<plant_slug>.py
  ```
- **Visual verification:** Always inspect rendered images in `renders/` with `read_file` (or `look` in live Blender) to verify framing, materials, and botanical accuracy before reporting completion.
