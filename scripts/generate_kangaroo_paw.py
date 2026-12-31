"""
Generate Kangaroo Paw (Anigozanthos flavidus) in Blender 5.x,
save blends/kangaroo_paw.blend, and render renders/kangaroo_paw_preview.png.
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

rng = random.Random(903)
scene = kit.setup_scene(collections=("KangarooPaw_Foliage", "KangarooPaw_Stalks", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. SWORD-LIKE IRIS-STYLE BASAL FANS
mesh_l = bpy.data.meshes.new("KangarooPaw_Leaves_Mesh")
obj_l = bpy.data.objects.new("KangarooPaw_Leaves", mesh_l)
bpy.data.collections["KangarooPaw_Foliage"].objects.link(obj_l)
bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")

crowns = [(Vector((0, 0, 0)), rng.uniform(0, math.pi))]
for i in range(8):
    ang = 2 * math.pi * i / 8 + rng.uniform(-0.2, 0.2)
    crowns.append((Vector((0.09 * math.cos(ang), 0.09 * math.sin(ang), 0)), ang + rng.uniform(-0.4, 0.4)))


def add_blade(orig, az, elev_deg, length, width, arch, l_rand):
    dxy = Vector((math.cos(az), math.sin(az), 0))
    sxy = Vector((-math.sin(az), math.cos(az), 0))
    elev = math.radians(elev_deg)
    n_seg = 12
    pts, tans = [], []
    cur = orig.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        pitch = elev - arch * (t ** 1.4)
        tan = (dxy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * (length / n_seg)
    rings = []
    for s in range(n_seg + 1):
        t = s / n_seg
        p, tan = pts[s], tans[s]
        rt = tan.cross(Vector((0, 0, 1)))
        rt = sxy if rt.length < 1e-4 else rt.normalized()
        nrm = rt.cross(tan).normalized()
        w = width * (1.0 - 0.1 * t if t < 0.72 else max(0.05, 1.0 - ((t - 0.72) / 0.28) ** 1.3))
        hw = w * 0.5
        vl = bm.verts.new(p - rt * hw + nrm * hw * 0.14)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + rt * hw + nrm * hw * 0.14)
        for v in (vl, vc, vr):
            v[col_l] = (l_rand, t, 0.0, 1.0)
        rings.append((vl, vc, vr, t))
    for s in range(n_seg):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
            f = bm.faces.new((a, b, c, d)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_l].uv = uv


for c_pos, fy in crowns:
    for k in range(10):
        side = 1 if k % 2 == 0 else -1
        rt = k / 9.0
        add_blade(c_pos, fy + (0 if side > 0 else math.pi) + rng.uniform(-0.2, 0.2),
                  48.0 + 34.0 * rt, rng.uniform(0.38, 0.58), rng.uniform(0.014, 0.022), rng.uniform(0.35, 0.75), rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. TALL VELVETY STALKS WITH TUBULAR PAW-SHAPED BLOOMS
mesh_s = bpy.data.meshes.new("KangarooPaw_Stalks_Mesh")
obj_s = bpy.data.objects.new("KangarooPaw_Stalks", mesh_s)
bpy.data.collections["KangarooPaw_Stalks"].objects.link(obj_s)
for mn in ("Mat_KPaw_Stem", "Mat_KPaw_RedTube", "Mat_KPaw_GreenTip"):
    obj_s.data.materials.append(bpy.data.materials.new(mn))
bm_s = bmesh.new()


def add_tube(pts, r0, r1, n_r=6, mat_idx=0):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_s.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_s.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True; f.material_index = mat_idx


def add_paw_bloom(pos, out_dir):
    d = out_dir.normalized()
    # Curved velvety tubular flower (red base -> flared green-gold 6-clawed paw tip)
    p0 = pos
    p1 = pos + d * 0.014 + Vector((0, 0, 0.004))
    p2 = p1 + d * 0.018 + Vector((0, 0, -0.006))
    add_tube([p0, p1, p2], 0.0038, 0.0045, 6, mat_idx=1)
    rt = d.cross(Vector((0, 0, 1)))
    rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
    up = rt.cross(d).normalized()
    for k in range(5):
        ang = -0.7 + 1.4 * (k / 4.0)
        claw_d = (d * 0.7 + rt * math.sin(ang) * 0.6 + up * 0.35).normalized()
        add_tube([p2, p2 + claw_d * 0.011], 0.0018, 0.0006, 4, mat_idx=2)


for s_i in range(9):
    az = 2 * math.pi * s_i / 9 + rng.uniform(-0.2, 0.2)
    orig = Vector((rng.uniform(0.02, 0.11) * math.cos(az), rng.uniform(0.02, 0.11) * math.sin(az), 0))
    h = rng.uniform(0.75, 1.05)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (0.14 * (i / 10.0) ** 1.2) + Vector((0, 0, h * i / 10.0)) for i in range(11)]
    add_tube(pts, 0.0048, 0.0028, 7, 0)
    # Fork into 2-3 paw-bearing racemes at top
    for b_i in range(3):
        bo = pts[-2] if b_i < 2 else pts[-3]
        ba = az + (b_i - 1) * 0.9
        bd = Vector((math.cos(ba) * 0.45, math.sin(ba) * 0.45, 0.88)).normalized()
        bpts = [bo + bd * (0.12 * k / 5.0) for k in range(6)]
        add_tube(bpts, 0.0028, 0.0018, 6, 1)
        for p_k in range(1, 6):
            add_paw_bloom(bpts[p_k], (bd * 0.4 + Vector((math.cos(ba + p_k), math.sin(ba + p_k), 0.2))).normalized())

bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
bm_s.to_mesh(mesh_s)
bm_s.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_l.data.materials.append(kit.build_leaf_shader("Mat_KPaw_Leaf", (0.04, 0.15, 0.02), (0.09, 0.24, 0.03)))
kit.build_organic_mat("Mat_KPaw_Stem", (0.28, 0.12, 0.06), (0.48, 0.16, 0.08), rough=0.72)
kit.build_organic_mat("Mat_KPaw_RedTube", (0.58, 0.04, 0.03), (0.82, 0.10, 0.05), rough=0.78, sss=0.18)
kit.build_organic_mat("Mat_KPaw_GreenTip", (0.22, 0.48, 0.05), (0.55, 0.65, 0.10), rough=0.72, sss=0.22)

kit.setup_lighting_and_camera(cam_loc=(0.18, -2.10, 0.96), target_loc=(0.0, 0.0, 0.48), focus_dist=2.05)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "kangaroo_paw.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "kangaroo_paw_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Kangaroo Paw.")
