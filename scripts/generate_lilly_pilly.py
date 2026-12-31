"""
Generate Lilly Pilly (Syzygium australe) in Blender 5.x,
save blends/lilly_pilly.blend, and render renders/lilly_pilly_preview.png.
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

rng = random.Random(901)
scene = kit.setup_scene(collections=("LillyPilly_Wood", "LillyPilly_Leaves", "LillyPilly_Berries", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. MULTI-STEMMED DENSE HEDGING SHRUB ARCHITECTURE
mesh_w = bpy.data.meshes.new("LillyPilly_Wood_Mesh")
obj_w = bpy.data.objects.new("LillyPilly_Wood", mesh_w)
bpy.data.collections["LillyPilly_Wood"].objects.link(obj_w)
bm_w = bmesh.new()

twig_nodes = []


def add_tube(bm_t, pts, r0, r1, n_r=7):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_t.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_t.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True


def grow_shrub(p_start, dir_v, radius, length, depth):
    pts = [p_start.copy()]
    cur = p_start.copy()
    d = dir_v.normalized()
    for _ in range(4):
        d = (d + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.12))).normalized()
        cur = cur + d * (length / 4.0)
        pts.append(cur.copy())
    r_end = max(0.002, radius * 0.65)
    add_tube(bm_w, pts, radius, r_end, 6 if depth < 2 else 4)
    if depth >= 2:
        twig_nodes.append((pts[-1], d, depth))
    if depth >= 3:
        return
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    n_ch = 3 if depth <= 1 else 2
    baz = rng.uniform(0, 6.28)
    for k in range(n_ch):
        az = baz + 2 * math.pi * k / n_ch + rng.uniform(-0.3, 0.3)
        sp = math.radians(rng.uniform(25, 45))
        rad = (rt * math.cos(az) + fw * math.sin(az)).normalized()
        grow_shrub(pts[-1], (d * math.cos(sp) + rad * math.sin(sp)).normalized(), r_end * 0.85, length * 0.72, depth + 1)


for s_i in range(4):
    az = 2 * math.pi * s_i / 4 + rng.uniform(-0.2, 0.2)
    grow_shrub(Vector((0.03 * math.cos(az), 0.03 * math.sin(az), -0.01)),
               Vector((0.25 * math.cos(az), 0.25 * math.sin(az), 0.96)), 0.028, 0.42, 0)

bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
bm_w.to_mesh(mesh_w)
bm_w.free()

# 2. GLOSSY ELLIPTIC LEAVES WITH BRONZE-PINK NEW FLUSH + MAGENTA BERRIES
mesh_l = bpy.data.meshes.new("LillyPilly_Leaves_Mesh")
obj_l = bpy.data.objects.new("LillyPilly_Leaves", mesh_l)
bpy.data.collections["LillyPilly_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_b = bpy.data.meshes.new("LillyPilly_Berries_Mesh")
obj_b = bpy.data.objects.new("LillyPilly_Berries", mesh_b)
bpy.data.collections["LillyPilly_Berries"].objects.link(obj_b)
bm_b = bmesh.new()


def add_elliptic_leaf(orig, dir_v, length, width, bronze_f):
    d = dir_v.normalized()
    rt = d.cross(Vector((0, 0, 1)))
    rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
    up = rt.cross(d).normalized()
    p1 = orig + d * (length * 0.45) + up * (length * 0.06)
    p2 = orig + d * length - up * (length * 0.04)
    v0 = bm_l.verts.new(orig)
    v1l = bm_l.verts.new(p1 - rt * (width * 0.5))
    v1r = bm_l.verts.new(p1 + rt * (width * 0.5))
    v2 = bm_l.verts.new(p2)
    for v in (v0, v1l, v1r, v2):
        v[col_l] = (bronze_f, 0.5, 0.0, 1.0)
    f = bm_l.faces.new((v0, v1r, v2, v1l))
    f.smooth = True
    for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
        loop[uv_l].uv = uv


for t_pos, t_dir, depth in twig_nodes:
    n_lf = rng.randint(10, 16)
    is_outer = (depth >= 3)
    for _ in range(n_lf):
        off = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(-0.05, 0.07)))
        ld = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.6))).normalized()
        bronze = rng.uniform(0.65, 1.0) if (is_outer and rng.random() < 0.35) else rng.uniform(0.0, 0.4)
        add_elliptic_leaf(t_pos + off, ld, rng.uniform(0.048, 0.075), rng.uniform(0.022, 0.034), bronze)
    if is_outer and rng.random() < 0.45:
        for _ in range(rng.randint(2, 4)):
            bp = t_pos + Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(-0.04, 0.04)))
            ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=rng.uniform(0.006, 0.009))
            for v in ret["verts"]:
                v.co.z *= 1.15
                v.co += bp

for b_obj, m_obj in [(bm_l, mesh_l), (bm_b, mesh_b)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    for f in b_obj.faces:
        f.smooth = True
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_w.data.materials.append(kit.build_organic_mat("Mat_LillyPilly_Bark", (0.14, 0.10, 0.08), (0.24, 0.18, 0.14), rough=0.72))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_LillyPilly_Leaf", (0.022, 0.125, 0.018), (0.48, 0.12, 0.08), sheath_col=(0.04, 0.14, 0.02)))
obj_b.data.materials.append(kit.build_organic_mat("Mat_LillyPilly_Berry", (0.55, 0.03, 0.25), (0.78, 0.08, 0.40), rough=0.16, coat=0.65, sss=0.2))

kit.setup_lighting_and_camera(cam_loc=(0.20, -2.15, 0.95), target_loc=(0.0, 0.0, 0.55), focus_dist=2.10)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "lilly_pilly.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "lilly_pilly_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Lilly Pilly.")
