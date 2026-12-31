"""
Generate Coastal Rosemary (Westringia fruticosa) in Blender 5.x,
save blends/westringia.blend, and render renders/westringia_preview.png.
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

rng = random.Random(904)
scene = kit.setup_scene(collections=("Westringia_Wood", "Westringia_Leaves", "Westringia_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. DENSE ROUNDED MOUND OF FINE BRANCHES
mesh_w = bpy.data.meshes.new("Westringia_Wood_Mesh")
obj_w = bpy.data.objects.new("Westringia_Wood", mesh_w)
bpy.data.collections["Westringia_Wood"].objects.link(obj_w)
bm_w = bmesh.new()
twig_nodes = []


def add_tube(bm_t, pts, r0, r1, n_r=5):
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


def grow(p_s, d_v, r, ln, depth):
    pts = [p_s.copy()]
    cur = p_s.copy()
    d = d_v.normalized()
    for _ in range(3):
        d = (d + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0.08))).normalized()
        cur = cur + d * (ln / 3.0)
        pts.append(cur.copy())
    re = max(0.0018, r * 0.65)
    add_tube(bm_w, pts, r, re, 5)
    if depth >= 2:
        twig_nodes.append((pts, d))
    if depth >= 3:
        return
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    baz = rng.uniform(0, 6.28)
    for k in range(3):
        az = baz + 2 * math.pi * k / 3 + rng.uniform(-0.3, 0.3)
        sp = math.radians(rng.uniform(28, 52))
        rad = (rt * math.cos(az) + fw * math.sin(az)).normalized()
        grow(pts[-1], (d * math.cos(sp) + rad * math.sin(sp)).normalized(), re * 0.85, ln * 0.72, depth + 1)


for s_i in range(5):
    az = 2 * math.pi * s_i / 5 + rng.uniform(-0.2, 0.2)
    grow(Vector((0.02 * math.cos(az), 0.02 * math.sin(az), -0.01)),
         Vector((0.42 * math.cos(az), 0.42 * math.sin(az), 0.90)), 0.018, 0.22, 0)

bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
bm_w.to_mesh(mesh_w)
bm_w.free()

# 2. WHORLED SILVERY-GREY ROSEMARY-LIKE NEEDLE LEAVES + WHITE/MAUVE FLOWERS
mesh_l = bpy.data.meshes.new("Westringia_Leaves_Mesh")
obj_l = bpy.data.objects.new("Westringia_Leaves", mesh_l)
bpy.data.collections["Westringia_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_f = bpy.data.meshes.new("Westringia_Flowers_Mesh")
obj_f = bpy.data.objects.new("Westringia_Flowers", mesh_f)
bpy.data.collections["Westringia_Flowers"].objects.link(obj_f)
bm_f = bmesh.new()

for pts, t_dir in twig_nodes:
    rt = t_dir.cross(Vector((1, 0, 0)) if abs(t_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(t_dir).normalized()
    # Whorls of 4 narrow leaves along twigs
    for w_i in range(6):
        u = w_i / 5.0
        i0 = min(len(pts) - 2, int(u * (len(pts) - 1)))
        wp = pts[i0].lerp(pts[i0 + 1], u * (len(pts) - 1) - i0)
        for k in range(4):
            ang = 2 * math.pi * k / 4 + w_i * 0.4
            ld = ((rt * math.cos(ang) + fw * math.sin(ang)) * 0.85 + t_dir * 0.45).normalized()
            side = ld.cross(Vector((0, 0, 1)))
            side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
            ln, wd = rng.uniform(0.016, 0.024), 0.0032
            v0 = bm_l.verts.new(wp)
            v1l = bm_l.verts.new(wp + ld * ln * 0.5 - side * wd * 0.5)
            v1r = bm_l.verts.new(wp + ld * ln * 0.5 + side * wd * 0.5)
            v2 = bm_l.verts.new(wp + ld * ln)
            lr = rng.random()
            for v in (v0, v1l, v1r, v2):
                v[col_l] = (lr, 0.5, 0.0, 1.0)
            f = bm_l.faces.new((v0, v1r, v2, v1l))
            f.smooth = True
            for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                loop[uv_l].uv = uv

    # Small white/pale-mauve axillary flowers near outer nodes
    if rng.random() < 0.65:
        for _ in range(rng.randint(2, 4)):
            fp = pts[-1] + Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.01, 0.02)))
            for p_k in range(5):
                pa = 2 * math.pi * p_k / 5
                rad = Vector((math.cos(pa), math.sin(pa), 0))
                side = Vector((-math.sin(pa), math.cos(pa), 0))
                vl = bm_f.verts.new(fp - side * 0.002)
                vr = bm_f.verts.new(fp + side * 0.002)
                vt = bm_f.verts.new(fp + rad * 0.007 + Vector((0, 0, 0.002)))
                f = bm_f.faces.new((vl, vr, vt))
                f.smooth = True

for b_obj, m_obj in [(bm_l, mesh_l), (bm_f, mesh_f)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_w.data.materials.append(kit.build_organic_mat("Mat_Westringia_Bark", (0.20, 0.17, 0.14), (0.34, 0.30, 0.25), rough=0.78))
# Silvery-grey sage-green foliage
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Westringia_Leaf", (0.14, 0.22, 0.16), (0.26, 0.36, 0.28), sheath_col=(0.18, 0.24, 0.18)))
obj_f.data.materials.append(kit.build_organic_mat("Mat_Westringia_Flower", (0.92, 0.90, 0.95), (0.82, 0.76, 0.92), rough=0.35, sss=0.3))

kit.setup_lighting_and_camera(cam_loc=(0.16, -1.55, 0.72), target_loc=(0.0, 0.0, 0.32), focus_dist=1.50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "westringia.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "westringia_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Westringia.")
