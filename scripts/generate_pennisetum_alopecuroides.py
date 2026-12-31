"""
Generate Pennisetum alopecuroides (Swamp Foxtail / Fountain Grass) in Blender 5.x,
save blends/pennisetum_alopecuroides.blend, and render renders/pennisetum_alopecuroides_preview.png.
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KIT_DIR = os.path.join(REPO_ROOT, ".agents", "skills", "aus-plant-blender", "scripts")
if KIT_DIR not in sys.path:
    sys.path.insert(0, KIT_DIR)
import blender_plant_kit as kit

rng = random.Random(609)
scene = kit.setup_scene(collections=("Pennisetum_Blades", "Pennisetum_Plumes", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. DENSE ARCHING FOUNTAIN GRASS BLADES
mesh_l = bpy.data.meshes.new("Pennisetum_Blades_Mesh")
obj_l = bpy.data.objects.new("Pennisetum_Blades", mesh_l)
bpy.data.collections["Pennisetum_Blades"].objects.link(obj_l)
bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")

crowns = [Vector((0, 0, 0))]
for n_c, r0, r1 in [(6, 0.04, 0.09), (12, 0.09, 0.17)]:
    for i in range(n_c):
        ang = 2 * math.pi * i / n_c + rng.uniform(-0.25, 0.25)
        r = rng.uniform(r0, r1)
        crowns.append(Vector((r * math.cos(ang), r * math.sin(ang), 0)))

N_SEG = 16


def add_grass_blade(origin, azim, elev_deg, length, width, arch_drop, age_f, l_rand):
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0))
    elev = math.radians(elev_deg)
    pts, tans = [], []
    cur = origin.copy()
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.35)
        tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * (length / N_SEG)
    rings = []
    for s in range(N_SEG + 1):
        t = s / N_SEG
        p, tan = pts[s], tans[s]
        right = tan.cross(Vector((0, 0, 1)))
        right = side_xy if right.length < 1e-4 else right.normalized()
        normal = right.cross(tan).normalized()
        w = width * max(0.05, 1.0 - t ** 1.4)
        hw = w * 0.5
        vl = bm.verts.new(p - right * hw + normal * hw * 0.2)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * hw + normal * hw * 0.2)
        for v in (vl, vc, vr):
            v[col_l] = (l_rand, age_f, max(0.0, (age_f - 0.6) * 1.8) * (t ** 2.2), 1.0)
        rings.append((vl, vc, vr, t))
    for s in range(N_SEG):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
            f = bm.faces.new((a, b, c, d)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_l].uv = uv


for c_pos in crowns:
    for b in range(22):
        lt = b / 21.0
        az = rng.uniform(0, 6.28)
        add_grass_blade(c_pos, az, 80.0 - 48.0 * lt, rng.uniform(0.42, 0.65), rng.uniform(0.005, 0.008),
                        rng.uniform(0.75, 1.35) * (0.6 + 0.6 * lt), lt, rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. FEATHERY FOXTAIL PLUMES (Pennisetum_Plumes)
mesh_p = bpy.data.meshes.new("Pennisetum_Plumes_Mesh")
obj_p = bpy.data.objects.new("Pennisetum_Plumes", mesh_p)
bpy.data.collections["Pennisetum_Plumes"].objects.link(obj_p)
for mn in ("Mat_Pennisetum_Culm", "Mat_Pennisetum_Plume"):
    obj_p.data.materials.append(bpy.data.materials.new(mn))
bm_p = bmesh.new()

for p_i in range(20):
    az = 2 * math.pi * p_i / 20 + rng.uniform(-0.2, 0.2)
    r0 = rng.uniform(0.02, 0.12)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), 0))
    dxy = Vector((math.cos(az), math.sin(az), 0))
    elev = math.radians(rng.uniform(55, 78))
    arch = rng.uniform(0.45, 0.95)
    plen = rng.uniform(0.50, 0.72)

    pts = []
    cur = orig.copy()
    for s in range(17):
        t = s / 16.0
        pitch = elev - arch * (t ** 1.35)
        tan = (dxy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy())
        cur = cur + tan * (plen / 16.0)

    # Culm stem
    for i in range(16):
        p0, p1 = pts[i], pts[i + 1]
        tan = (p1 - p0).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        v0 = [bm_p.verts.new(p0 + (rt * math.cos(2 * math.pi * k / 5) + fw * math.sin(2 * math.pi * k / 5)) * 0.0018) for k in range(5)]
        v1 = [bm_p.verts.new(p1 + (rt * math.cos(2 * math.pi * k / 5) + fw * math.sin(2 * math.pi * k / 5)) * 0.0014) for k in range(5)]
        for k in range(5):
            k2 = (k + 1) % 5
            f = bm_p.faces.new((v0[k], v0[k2], v1[k2], v1[k])); f.smooth = True; f.material_index = 0

    # Feathery bottlebrush bristles along upper 32% of culm (pts[11..16])
    for idx in range(11, 17):
        p_base = pts[idx]
        tan = (pts[min(16, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        taper = math.sin(math.pi * (0.15 + 0.80 * (idx - 11) / 5.0))
        for b_k in range(16):
            ba = 2 * math.pi * b_k / 16 + idx * 0.3
            rad = (rt * math.cos(ba) + fw * math.sin(ba)).normalized()
            bdir = (rad * 0.8 + tan * 0.55).normalized()
            blen = 0.024 * taper * rng.uniform(0.8, 1.2)
            side = tan.cross(rad).normalized()
            vl = bm_p.verts.new(p_base - side * 0.0012)
            vr = bm_p.verts.new(p_base + side * 0.0012)
            vt = bm_p.verts.new(p_base + bdir * blen)
            f = bm_p.faces.new((vl, vr, vt)); f.smooth = True; f.material_index = 1

bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
bm_p.to_mesh(mesh_p)
bm_p.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Pennisetum_Leaf", (0.045, 0.145, 0.02), (0.11, 0.25, 0.035)))
kit.build_organic_mat("Mat_Pennisetum_Culm", (0.12, 0.18, 0.04), (0.20, 0.24, 0.08), rough=0.45)
kit.build_organic_mat("Mat_Pennisetum_Plume", (0.72, 0.62, 0.52), (0.90, 0.82, 0.72), rough=0.55, sss=0.35)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.65, 0.72), target_loc=(0.0, 0.0, 0.28), focus_dist=1.62)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "pennisetum_alopecuroides.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "pennisetum_alopecuroides_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Pennisetum alopecuroides.")
