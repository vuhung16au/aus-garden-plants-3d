# Blends Guide

All `.blend` files in `blends/` are organized into clean collections so you can inspect, render, or append individual plants into larger landscape scenes.

## Collection Layout

Each herbaceous plant scene follows a consistent collection hierarchy:
- `<Plant>_Foliage` — Multi-crown tussock or distichous fan leaves with `UVMap` and `LeafData` vertex color attributes.
- `<Plant>_Spikes` / `<Plant>_Panicles` — Inflorescences using multi-material slots (stems, bracts, outer/inner tepals, anthers, berries).
- `Garden_Ground` — Sculpted dark humus bed, 2,000+ instanced bark mulch chips, and weathered sandstone pebbles.
- `Studio_Rig` — Nishita sky world, `Aus_Afternoon_Sun` lamp, and `Camera_Hero` (50 mm, f/5.6 DoF).

## Appending a Plant into Another Scene

1. Open your target scene in Blender.
2. **File → Append** → select e.g. `blends/flax_lilies.blend`.
3. Open **Collection** and select `FlaxLily_Foliage` and `FlaxLily_Panicles`.
4. Position/scale the appended collections on your terrain.
