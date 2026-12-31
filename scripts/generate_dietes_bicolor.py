"""
Generate Dietes bicolor (Peacock Iris / Spanish Iris) in Blender 5.x,
save blends/dietes_bicolor.blend, and render renders/dietes_bicolor_preview.png.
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

rng = random.Random(605)
scene = kit.setup_scene(collections=("DietesB_Foliage", "DietesB_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. GRACEFUL NARROWER ARCHING IRIS FANS
mesh_l = bpy.data.meshes.new("DietesB_Leaves_Mesh")
obj_l = bpy.data.objects.new("DietesB_Leaves", mesh_l)
bpy.data.collections["DietesB_Foliage"].objects.link(obj_l)
bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")

crowns = [(Vector((0, 0, 0)), rng.uniform(0, math.pi))]
for n_c, r0, r1 in [(6, 0.04, 0.10), (11, 0.10, 0.18)]:
    for i in range(n_c):
        ang = 2 * math.pi * i / n_c + rng.uniform(-0.25, 0.25)
        r = rng.uniform(r0, r1)
        crowns.append((Vector((r * math.cos(ang), r * math.sin(ang), 0)), ang + rng.uniform(-0.4, 0.4)))


def add_blade(origin, azim, elev_deg, length, width, arch_drop, l_rand):
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0))
    elev = math.radians(elev_deg)
    n_seg = 14
    pts, tans = [], []
    cur = origin.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        pitch = elev - arch_drop * (t ** 1.45)
        tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * (length / n_seg)
    rings = []
    for s in range(n_seg + 1):
        t = s / n_seg
        p, tan = pts[s], tans[s]
        right = tan.cross(Vector((0, 0, 1)))
        right = side_xy if right.length < 1e-4 else right.normalized()
        normal = right.cross(tan).normalized()
        w = width * (1.0 - 0.15 * t if t < 0.72 else max(0.03, 1.0 - ((t - 0.72) / 0.28) ** 1.3))
        hw = w * 0.5
        vl = bm.verts.new(p - right * hw + normal * hw * 0.14)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * hw + normal * hw * 0.14)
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
    for k in range(11):
        side = 1 if k % 2 == 0 else -1
        rt = k / 10.0
        az = fy + (0 if side > 0 else math.pi) + rng.uniform(-0.2, 0.2)
        add_blade(c_pos, az, 48.0 + 34.0 * rt, rng.uniform(0.42, 0.66), rng.uniform(0.011, 0.016), rng.uniform(0.32, 0.68), rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. CREAMY-YELLOW FLOWERS WITH BOLD MAROON-BROWN EYESPOTS
mesh_f = bpy.data.meshes.new("DietesB_Flowers_Mesh")
obj_f = bpy.data.objects.new("DietesB_Flowers", mesh_f)
bpy.data.collections["DietesB_Flowers"].objects.link(obj_f)
for mn in ("Mat_DietesB_Stem", "Mat_DietesB_YellowPetal", "Mat_DietesB_MaroonSpot"):
    obj_f.data.materials.append(bpy.data.materials.new(mn))
bm_f = bmesh.new()


def add_tube(pts, r0, r1, mat_idx=0):
    n_r = 6
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        right = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_f.verts.new(p + (right * math.cos(2 * math.pi * k / n_r) + fwd * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_f.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True; f.material_index = mat_idx


def add_bicolor_flower(pos, up_dir, scale=1.0):
    d = up_dir.normalized()
    right = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fwd = right.cross(d).normalized()
    for k in range(3):
        ang = 2 * math.pi * k / 3
        rad = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        side = d.cross(rad).normalized()
        plen, pwid = 0.034 * scale, 0.022 * scale
        p1 = pos + rad * (plen * 0.36) + d * (0.002 * scale)
        p2 = pos + rad * (plen * 0.85) - d * (0.005 * scale)
        p3 = pos + rad * plen - d * (0.010 * scale)
        v0l, v0r = bm_f.verts.new(pos - side * pwid * 0.18), bm_f.verts.new(pos + side * pwid * 0.18)
        v1l, v1r = bm_f.verts.new(p1 - side * pwid * 0.45), bm_f.verts.new(p1 + side * pwid * 0.45)
        v2l, v2r = bm_f.verts.new(p2 - side * pwid * 0.48), bm_f.verts.new(p2 + side * pwid * 0.48)
        vt = bm_f.verts.new(p3)
        f_m = bm_f.faces.new((v0l, v0r, v1r, v1l)); f_m.smooth = True; f_m.material_index = 2  # Maroon eyespot!
        f_y1 = bm_f.faces.new((v1l, v1r, v2r, v2l)); f_y1.smooth = True; f_y1.material_index = 1
        f_y2 = bm_f.faces.new((v2l, v2r, vt)); f_y2.smooth = True; f_y2.material_index = 1

        # Smaller inner yellow standards
        ang_i = ang + math.pi / 3
        rad_i = (right * math.cos(ang_i) + fwd * math.sin(ang_i)).normalized()
        side_i = d.cross(rad_i).normalized()
        pm = pos + rad_i * (0.018 * scale) + d * (0.008 * scale)
        pt = pos + rad_i * (0.028 * scale) + d * (0.005 * scale)
        il0, ir0 = bm_f.verts.new(pos - side_i * 0.003 * scale), bm_f.verts.new(pos + side_i * 0.003 * scale)
        il1, ir1 = bm_f.verts.new(pm - side_i * 0.009 * scale), bm_f.verts.new(pm + side_i * 0.009 * scale)
        it = bm_f.verts.new(pt)
        f_i1 = bm_f.faces.new((il0, ir0, ir1, il1)); f_i1.smooth = True; f_i1.material_index = 1
        f_i2 = bm_f.faces.new((il1, ir1, it)); f_i2.smooth = True; f_i2.material_index = 1


for s_i in range(11):
    az = 2 * math.pi * s_i / 11 + rng.uniform(-0.2, 0.2)
    orig = Vector((rng.uniform(0.02, 0.13) * math.cos(az), rng.uniform(0.02, 0.13) * math.sin(az), 0))
    h = rng.uniform(0.55, 0.78)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (0.16 * (i / 8.0) ** 1.2) + Vector((0, 0, h * i / 8.0)) for i in range(9)]
    add_tube(pts, 0.0030, 0.0015, 0)
    add_bicolor_flower(pts[-1], Vector((dxy.x * 0.2, dxy.y * 0.2, 1.0)), rng.uniform(0.9, 1.15))
    for b_i in range(2):
        bo = pts[5 + b_i]
        ba = az + (0.9 if b_i == 0 else -0.9)
        be = bo + Vector((math.cos(ba) * 0.09, math.sin(ba) * 0.09, 0.10))
        add_tube([bo, be], 0.0018, 0.0012, 0)
        add_bicolor_flower(be, Vector((math.cos(ba) * 0.25, math.sin(ba) * 0.25, 1.0)), rng.uniform(0.85, 1.1))

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_l.data.materials.append(kit.build_leaf_shader("Mat_DietesB_Leaf", (0.045, 0.165, 0.022), (0.095, 0.26, 0.032)))
kit.build_organic_mat("Mat_DietesB_Stem", (0.07, 0.20, 0.025), (0.12, 0.28, 0.04), rough=0.40)
kit.build_organic_mat("Mat_DietesB_YellowPetal", (0.92, 0.84, 0.36), (0.99, 0.94, 0.56), rough=0.34, sss=0.32)
kit.build_organic_mat("Mat_DietesB_MaroonSpot", (0.16, 0.025, 0.015), (0.32, 0.06, 0.02), rough=0.38, sss=0.10)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.80, 0.82), target_loc=(0.0, 0.0, 0.36), focus_dist=1.75)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "dietes_bicolor.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "dietes_bicolor_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Dietes bicolor.")
