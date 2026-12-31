# Blender Scenes (`blends/`)

This directory contains self-contained Blender 5.x `.blend` files for each Australian garden plant.

## Files

- `corymbia_aparrerinja.blend` — Ghost Gum (*Corymbia aparrerinja*) hero tree and outback ground scene.
- `nsw_gum_tree.blend` — NSW native gum tree variant.
- `mat_rushes.blend` — Mat Rush (*Lomandra longifolia*) tussock with 427 concavo-convex notched blades and 12 spiny-headed flower spikes.
- `flax_lilies.blend` — Flax Lily (*Dianella caerulea*) with 268 distichous fan leaves, 12 branching panicles, violet-blue star flowers, yellow anthers, and cobalt-blue berries.
- `lilyturfs.blend` — Lilyturf (*Liriope muscari*) with 330 arching strap leaves and 12 purple raceme flower spikes.

## How to Use

1. **Interactive editing:** Open any `.blend` file in Blender (`open blends/mat_rushes.blend`).
2. **Render:** Scenes use Cycles (Metal GPU + denoising, AgX, 1200×1200). Press `F12` or run:
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b blends/mat_rushes.blend -o //../renders/mat_rushes_custom_ -f 1
   ```
3. **Asset linking/appending:** In another Blender project, use **File → Append** and select the plant's collections (e.g., `MatRush_Tussock`, `MatRush_Spikes`, or `FlaxLily_Foliage`, `FlaxLily_Panicles`).
