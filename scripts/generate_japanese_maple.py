"""
Generate realistic Japanese Maple (Acer palmatum) in Blender 5.x:
  - Sinuous, gnarled dark mossy-brown multi-stemmed trunk & tiered branches
  - 9,000+ vibrant crimson-scarlet 7-lobed palmate leaves in dense cloud-like layers

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_japanese_maple.py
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

rng = random.Random(202)
scene = kit.setup_scene(collections=("Maple_Trunk", "Maple_Leaves", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. SINUOUS GNARLED TRUNK & TIERED BRANCHES
mesh_t = bpy.data.meshes.new("Maple_Trunk_Mesh")
obj_t = bpy.data.objects.new("Maple_Trunk", mesh_t)
bpy.data.collections["Maple_Trunk"].objects.link(obj_t)
bm_t = bmesh.new()

foliage_pads = []  # (center, radius_xy, radius_z)


def add_branch_tube(pts, r0, r1, n_ring=8):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        rings.append([bm_t.verts.new(p + (rt * math.cos(2 * math.pi * k / n_ring) + fw * math.sin(2 * math.pi * k / n_ring)) * rad) for k in range(n_ring)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            f = bm_t.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True


def grow_maple(p_start, dir_v, radius, length, depth):
    n_pts = 6
    pts = [p_start.copy()]
    cur = p_start.copy()
    d = dir_v.normalized()
    for _ in range(1, n_pts):
        arch = -0.07 if depth >= 2 else 0.03
        d = (d + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), arch))).normalized()
        cur = cur + d * (length / (n_pts - 1))
        pts.append(cur.copy())

    r_end = max(0.0025, radius * 0.64)
    add_branch_tube(pts, radius, r_end, n_ring=(10 if depth == 0 else (7 if depth < 3 else 5)))

    if depth >= 3:
        foliage_pads.append((pts[-1], rng.uniform(0.24, 0.38), rng.uniform(0.10, 0.16)))
        return
    if depth == 2:
        foliage_pads.append((pts[-1], rng.uniform(0.20, 0.32), rng.uniform(0.09, 0.14)))

    n_ch = 3 if depth <= 1 else 2
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    baz = rng.uniform(0, 6.28)
    for k in range(n_ch):
        az = baz + 2.0 * math.pi * k / n_ch + rng.uniform(-0.4, 0.4)
        sp = math.radians(rng.uniform(32.0, 56.0))
        rad = (rt * math.cos(az) + fw * math.sin(az)).normalized()
        c_dir = (d * math.cos(sp) + rad * math.sin(sp)).normalized()
        grow_maple(pts[-1] - d * (r_end * 0.4), c_dir, r_end * 0.85, length * rng.uniform(0.70, 0.85), depth + 1)


grow_maple(Vector((0.0, 0.0, -0.02)), Vector((0.14, 0.06, 0.98)), radius=0.075, length=0.62, depth=0)
grow_maple(Vector((-0.03, 0.02, 0.04)), Vector((-0.34, -0.18, 0.92)), radius=0.048, length=0.52, depth=1)
grow_maple(Vector((0.03, -0.02, 0.04)), Vector((0.30, -0.25, 0.92)), radius=0.042, length=0.48, depth=1)

bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
bm_t.to_mesh(mesh_t)
bm_t.free()

# 2. DENSE CLOUD-LIKE LAYERS OF 7-LOBED PALMATE CRIMSON LEAVES (~9,000 leaves)
mesh_l = bpy.data.meshes.new("Maple_Leaves_Mesh")
obj_l = bpy.data.objects.new("Maple_Leaves", mesh_l)
bpy.data.collections["Maple_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

LOBE_ANGLES = [math.radians(a) for a in (-110, -72, -35, 0, 35, 72, 110)]
LOBE_LENS = [0.50, 0.78, 0.92, 1.0, 0.92, 0.78, 0.50]


def add_palmate_leaf(pos, fwd_dir, size, l_rand):
    d = fwd_dir.normalized()
    up_ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    rt = d.cross(up_ref).normalized()
    nrm = rt.cross(d).normalized()
    if nrm.z < 0:
        nrm = -nrm; rt = -rt

    base = pos + d * (size * 0.2)
    vc = bm_l.verts.new(base + nrm * (size * 0.04))
    vc[col_l] = (l_rand, 0.0, 0.0, 1.0)

    ring_v, ring_uv = [], []
    for idx, (ang, llen) in enumerate(zip(LOBE_ANGLES, LOBE_LENS)):
        ld = (d * math.cos(ang) + rt * math.sin(ang)).normalized()
        tip = base + ld * (size * llen) - nrm * (size * 0.06 * llen)
        if idx > 0:
            sang = 0.5 * (LOBE_ANGLES[idx - 1] + ang)
            sdir = (d * math.cos(sang) + rt * math.sin(sang)).normalized()
            vs = bm_l.verts.new(base + sdir * (size * 0.24))
            vs[col_l] = (l_rand, 0.3, 0.0, 1.0)
            ring_v.append(vs); ring_uv.append((0.5, 0.3))
        vt = bm_l.verts.new(tip)
        vt[col_l] = (l_rand, 1.0, 0.0, 1.0)
        ring_v.append(vt); ring_uv.append((0.5, 1.0))

    for i in range(len(ring_v)):
        j = (i + 1) % len(ring_v)
        f = bm_l.faces.new((vc, ring_v[i], ring_v[j]))
        f.smooth = True
        for loop, uv in zip(f.loops, [(0.5, 0.1), ring_uv[i], ring_uv[j]]):
            loop[uv_l].uv = uv


leaf_count = 0
for pad_c, rad_xy, rad_z in foliage_pads:
    n_lf = rng.randint(150, 210)
    for _ in range(n_lf):
        a = rng.uniform(0, 6.28)
        rr = (rng.random() ** 0.6) * rad_xy
        off = Vector((rr * math.cos(a), rr * math.sin(a), rng.uniform(-rad_z, rad_z)))
        ld = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.35, 0.35))).normalized()
        add_palmate_leaf(pad_c + off, ld, size=rng.uniform(0.065, 0.105), l_rand=rng.random())
        leaf_count += 1

bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(mesh_l)
bm_l.free()

# 3. GROUND, DARK MOSSY BARK, VIBRANT CRIMSON-SCARLET FOLIAGE & CAMERA
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_t.data.materials.append(kit.build_organic_mat("Mat_Maple_Bark", (0.045, 0.038, 0.025), (0.10, 0.095, 0.055), rough=0.82, bump_str=0.45))

obj_l.data.materials.append(
    kit.build_leaf_shader(
        "Mat_Maple_Leaf",
        col_deep=(0.35, 0.012, 0.008),
        col_fresh=(0.78, 0.055, 0.012),
        sheath_col=(0.45, 0.02, 0.01),
        dry_col=(0.85, 0.18, 0.015),
        vein_scale=14.0,
    )
)

kit.setup_lighting_and_camera(cam_loc=(0.25, -3.70, 1.45), target_loc=(0.0, 0.0, 0.95), focus_dist=3.65)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "japanese_maple.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "japanese_maple_preview.png")
bpy.ops.render.render(write_still=True)
print(f"Done Japanese Maple ({leaf_count} leaves across {len(foliage_pads)} pads).")
