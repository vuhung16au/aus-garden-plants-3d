"""
Generate Imperial Bromeliad (Alcantarea imperialis) in Blender 5.x,
save blends/imperial_bromeliad.blend, and render renders/imperial_bromeliad_preview.png.
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KIT_DIR = os.path.join(REPO_ROOT, ".agents", "skills", "aus-plant-blender", "scripts")
if KIT_DIR not in sys.path:
    sys.path.insert(0, KIT_DIR)
import blender_plant_kit as kit

rng = random.Random(1002)
scene = kit.setup_scene(collections=("Bromeliad_Rosette", "Garden_Ground", "Studio_Rig"), samples=96)

# ARCHITECTURAL SPIRAL ROSETTE OF BROAD BURGUNDY-GREEN STRAP LEAVES
mesh_l = bpy.data.meshes.new("Bromeliad_Leaves_Mesh")
obj_l = bpy.data.objects.new("Bromeliad_Leaves", mesh_l)
bpy.data.collections["Bromeliad_Rosette"].objects.link(obj_l)
bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")

N_SEG = 20


def add_bromeliad_leaf(azim, elev_deg, length, max_w, arch_drop, l_rand):
    dxy = Vector((math.cos(azim), math.sin(azim), 0))
    sxy = Vector((-math.sin(azim), math.cos(azim), 0))
    elev = math.radians(elev_deg)
    pts, tans = [], []
    cur = Vector((dxy.x * 0.03, dxy.y * 0.03, 0.04))
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.45)
        tan = (dxy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * (length / N_SEG)

    rings = []
    for s in range(N_SEG + 1):
        t = s / N_SEG
        p, tan = pts[s], tans[s]
        rt = tan.cross(Vector((0, 0, 1)))
        rt = sxy if rt.length < 1e-4 else rt.normalized()
        nrm = rt.cross(tan).normalized()
        # Broad clasping base -> wide strap -> abruptly rounded/pointed recurved tip
        w = max_w * (1.15 - 0.15 * t if t < 0.75 else max(0.06, 1.0 - ((t - 0.75) / 0.25) ** 1.5))
        hw = w * 0.5
        # Deeply channeled U-cup cross section!
        cup = hw * 0.36
        vl = bm.verts.new(p - rt * hw + nrm * cup)
        vm_l = bm.verts.new(p - rt * (hw * 0.5) + nrm * (cup * 0.35))
        vc = bm.verts.new(p)
        vm_r = bm.verts.new(p + rt * (hw * 0.5) + nrm * (cup * 0.35))
        vr = bm.verts.new(p + rt * hw + nrm * cup)
        verts = [vl, vm_l, vc, vm_r, vr]
        for v in verts:
            v[col_l] = (l_rand, t, 0.0, 1.0)
        rings.append((verts, t))

    u_c = [0.0, 0.25, 0.5, 0.75, 1.0]
    for s in range(N_SEG):
        r0, t0 = rings[s]; r1, t1 = rings[s + 1]
        for k in range(4):
            f = bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k])); f.smooth = True
            for loop, uv in zip(f.loops, [(u_c[k], t0), (u_c[k + 1], t0), (u_c[k + 1], t1), (u_c[k], t1)]):
                loop[uv_l].uv = uv


n_leaves = 44
for i in range(n_leaves):
    tier = i / float(n_leaves - 1)  # 0 = outer arching, 1 = inner upright cup
    az = i * 2.39996 + rng.uniform(-0.08, 0.08)
    elev = 26.0 + 56.0 * tier
    length = rng.uniform(0.55, 0.72) * (1.05 - 0.40 * tier)
    width = rng.uniform(0.095, 0.125) * (1.05 - 0.25 * tier)
    arch = rng.uniform(0.55, 0.95) * (1.15 - 0.75 * tier)
    add_bromeliad_leaf(az, elev, length, width, arch, rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
# Dramatic Alcantarea imperialis burgundy-plum & sage-green leaf shader
obj_l.data.materials.append(
    kit.build_leaf_shader("Mat_Bromeliad_Leaf", (0.14, 0.04, 0.06), (0.08, 0.16, 0.09), sheath_col=(0.24, 0.03, 0.06), vein_scale=18.0)
)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.65, 0.85), target_loc=(0.0, 0.0, 0.22), focus_dist=1.70)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "imperial_bromeliad.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "imperial_bromeliad_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Imperial Bromeliad.")
