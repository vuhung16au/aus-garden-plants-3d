"""
Generate Dwarf Bottlebrush (Callistemon 'Little John') in Blender 5.x,
save blends/bottlebrush.blend, and render renders/bottlebrush_preview.png.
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

rng = random.Random(902)
scene = kit.setup_scene(collections=("Bottlebrush_Wood", "Bottlebrush_Leaves", "Bottlebrush_Brushes", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. COMPACT WOODY SHRUB BRANCHES
mesh_w = bpy.data.meshes.new("Bottlebrush_Wood_Mesh")
obj_w = bpy.data.objects.new("Bottlebrush_Wood", mesh_w)
bpy.data.collections["Bottlebrush_Wood"].objects.link(obj_w)
bm_w = bmesh.new()
twig_tips = []


def add_tube(bm_t, pts, r0, r1, n_r=6, mat_idx=0):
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
            f.material_index = mat_idx


def grow(p_s, d_v, r, ln, depth):
    pts = [p_s.copy()]
    cur = p_s.copy()
    d = d_v.normalized()
    for _ in range(4):
        d = (d + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0.10))).normalized()
        cur = cur + d * (ln / 4.0)
        pts.append(cur.copy())
    re = max(0.0025, r * 0.65)
    add_tube(bm_w, pts, r, re, 6)
    if depth >= 2:
        twig_tips.append((pts, d))
        return
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    baz = rng.uniform(0, 6.28)
    for k in range(3):
        az = baz + 2 * math.pi * k / 3 + rng.uniform(-0.3, 0.3)
        sp = math.radians(rng.uniform(28, 48))
        rad = (rt * math.cos(az) + fw * math.sin(az)).normalized()
        grow(pts[-1], (d * math.cos(sp) + rad * math.sin(sp)).normalized(), re * 0.85, ln * 0.72, depth + 1)


for s_i in range(4):
    az = 2 * math.pi * s_i / 4 + rng.uniform(-0.2, 0.2)
    grow(Vector((0.02 * math.cos(az), 0.02 * math.sin(az), -0.01)),
         Vector((0.35 * math.cos(az), 0.35 * math.sin(az), 0.92)), 0.024, 0.28, 0)

bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
bm_w.to_mesh(mesh_w)
bm_w.free()

# 2. BLUE-GREEN LANCEOLATE LEAVES + CRIMSON BOTTLEBRUSH FLOWERS
mesh_l = bpy.data.meshes.new("Bottlebrush_Leaves_Mesh")
obj_l = bpy.data.objects.new("Bottlebrush_Leaves", mesh_l)
bpy.data.collections["Bottlebrush_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_f = bpy.data.meshes.new("Bottlebrush_Brushes_Mesh")
obj_f = bpy.data.objects.new("Bottlebrush_Brushes", mesh_f)
bpy.data.collections["Bottlebrush_Brushes"].objects.link(obj_f)
for mn in ("Mat_Bottle_Crimson", "Mat_Bottle_GoldTip"):
    obj_f.data.materials.append(bpy.data.materials.new(mn))
bm_f = bmesh.new()


def tag_verts(verts, mat_idx):
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f); f.smooth = True; f.material_index = mat_idx


for pts, t_dir in twig_tips:
    # Leaves spiraling along the twig
    for idx in range(len(pts) - 1):
        for k in range(7):
            p = pts[idx].lerp(pts[idx + 1], k / 7.0)
            ang = k * 2.4 + idx
            rt = t_dir.cross(Vector((1, 0, 0)) if abs(t_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
            fw = rt.cross(t_dir).normalized()
            ld = ((rt * math.cos(ang) + fw * math.sin(ang)) * 0.75 + t_dir * 0.55).normalized()
            side = ld.cross(Vector((0, 0, 1)))
            side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
            ln, wd = rng.uniform(0.045, 0.068), rng.uniform(0.008, 0.012)
            v0 = bm_l.verts.new(p)
            v1l = bm_l.verts.new(p + ld * (ln * 0.45) - side * (wd * 0.5))
            v1r = bm_l.verts.new(p + ld * (ln * 0.45) + side * (wd * 0.5))
            v2 = bm_l.verts.new(p + ld * ln)
            lr = rng.random()
            for v in (v0, v1l, v1r, v2):
                v[col_l] = (lr, 0.5, 0.0, 1.0)
            f = bm_l.faces.new((v0, v1r, v2, v1l))
            f.smooth = True
            for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                loop[uv_l].uv = uv

    # Cylindrical crimson bottlebrush flower spike near tip!
    if rng.random() < 0.78:
        b_start = pts[-1]
        b_len = rng.uniform(0.065, 0.095)
        rt = t_dir.cross(Vector((1, 0, 0)) if abs(t_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(t_dir).normalized()
        for ring_i in range(14):
            u = ring_i / 13.0
            cp = b_start + t_dir * (b_len * u)
            taper = math.sin(math.pi * (0.12 + 0.80 * u))
            for st_k in range(12):
                sa = 2 * math.pi * st_k / 12 + ring_i * 0.4
                sdir = ((rt * math.cos(sa) + fw * math.sin(sa)) * 0.92 + t_dir * 0.25).normalized()
                slen = 0.022 * taper * rng.uniform(0.85, 1.15)
                tip = cp + sdir * slen
                add_tube(bm_f, [cp, tip], 0.0008, 0.0004, 4, mat_idx=0)
                ret = bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=0.0011)
                for v in ret["verts"]:
                    v.co += tip
                tag_verts(ret["verts"], 1)

for b_obj, m_obj in [(bm_l, mesh_l), (bm_f, mesh_f)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_w.data.materials.append(kit.build_organic_mat("Mat_Bottle_Bark", (0.16, 0.12, 0.09), (0.28, 0.22, 0.17), rough=0.80))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Bottle_Leaf", (0.04, 0.15, 0.08), (0.08, 0.22, 0.12)))
kit.build_organic_mat("Mat_Bottle_Crimson", (0.55, 0.015, 0.02), (0.82, 0.04, 0.04), rough=0.38, sss=0.25)
kit.build_organic_mat("Mat_Bottle_GoldTip", (0.90, 0.65, 0.03), (0.98, 0.82, 0.10), rough=0.40, sss=0.2)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.65, 0.78), target_loc=(0.0, 0.0, 0.38), focus_dist=1.60)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "bottlebrush.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "bottlebrush_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Bottlebrush.")
