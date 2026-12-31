"""
Generate Dianella tasmanica (Tasman Flax Lily) in Blender 5.x,
save blends/dianella_tasmanica.blend, and render renders/dianella_tasmanica_preview.png.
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

rng = random.Random(602)
scene = kit.setup_scene(collections=("DianellaTas_Foliage", "DianellaTas_Panicles", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. BROAD ROBUST STRAP FANS WITH REDDISH BASAL SHEATHS
mesh_l = bpy.data.meshes.new("DianellaTas_Leaves_Mesh")
obj_l = bpy.data.objects.new("DianellaTas_Leaves", mesh_l)
bpy.data.collections["DianellaTas_Foliage"].objects.link(obj_l)

bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new("UVMap")
col_attr = bm.verts.layers.float_color.new("LeafData")

crowns = [(Vector((0.0, 0.0, 0.0)), rng.uniform(0, math.pi))]
for n_c, r0, r1 in [(7, 0.05, 0.12), (12, 0.12, 0.22)]:
    for i in range(n_c):
        ang = (2.0 * math.pi * i / n_c) + rng.uniform(-0.25, 0.25)
        r = rng.uniform(r0, r1)
        crowns.append((Vector((r * math.cos(ang), r * math.sin(ang), rng.uniform(-0.008, 0.008))), ang + rng.uniform(-0.4, 0.4)))

N_SEG = 18


def add_leaf(origin, azim, elev_deg, length, width, arch_drop, twist_deg, age_factor, l_rand):
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    elev = math.radians(elev_deg)
    step = length / N_SEG
    pts, tans = [], []
    cur = origin.copy()
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.4)
        tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * step

    rings = []
    twist_rad = math.radians(twist_deg)
    for s in range(N_SEG + 1):
        t = s / N_SEG
        p, tan = pts[s], tans[s]
        right = tan.cross(Vector((0, 0, 1)))
        right = side_xy if right.length < 1e-4 else right.normalized()
        normal = right.cross(tan).normalized()
        rot_q = Matrix.Rotation(twist_rad * t, 3, tan)
        right = rot_q @ right; normal = rot_q @ normal
        w = width * (0.65 + 0.35 * (t / 0.15)) if t < 0.15 else (width if t < 0.70 else width * max(0.03, 1.0 - ((t - 0.70) / 0.30) ** 1.35))
        hw = w * 0.5
        fold = hw * (0.85 if t < 0.15 else 0.22)
        vl = bm.verts.new(p - right * hw + normal * fold)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * hw + normal * fold)
        for v in (vl, vc, vr):
            v[col_attr] = (l_rand, age_factor, max(0.0, (age_factor - 0.65) * 1.8) * (t ** 3), 1.0)
        rings.append((vl, vc, vr, t))

    for s in range(N_SEG):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0.0, 0.5), (c0, r0, r1, c1, 0.5, 1.0)]:
            f = bm.faces.new((a, b, c, d)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_layer].uv = uv


for c_pos, fan_yaw in crowns:
    n_l = rng.randint(10, 14)
    for k in range(n_l):
        side = 1.0 if k % 2 == 0 else -1.0
        rt = k / max(1, n_l - 1)
        az = fan_yaw + (0.0 if side > 0 else math.pi) + rng.uniform(-0.22, 0.22)
        add_leaf(c_pos, az, 42.0 + 42.0 * rt, rng.uniform(0.45, 0.72), rng.uniform(0.016, 0.024),
                 rng.uniform(0.35, 0.85) * (1.15 - 0.5 * rt), rng.uniform(-20, 20), 1.0 - rt, rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. TALL PANICLES WITH BLUE STAR FLOWERS & LARGE ROYAL-BLUE BERRIES
mesh_p = bpy.data.meshes.new("DianellaTas_Panicles_Mesh")
obj_p = bpy.data.objects.new("DianellaTas_Panicles", mesh_p)
bpy.data.collections["DianellaTas_Panicles"].objects.link(obj_p)
for mn in ("Mat_DTas_Stem", "Mat_DTas_Tepal", "Mat_DTas_Anther", "Mat_DTas_Berry"):
    obj_p.data.materials.append(bpy.data.materials.new(mn))

bm_p = bmesh.new()


def tag_verts(verts, mat_idx):
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f); f.smooth = True; f.material_index = mat_idx


def add_tube(pts, r0, r1, n_r=5, mat_idx=0):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        right = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_p.verts.new(p + (right * math.cos(2 * math.pi * k / n_r) + fwd * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_p.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True; f.material_index = mat_idx


def add_flower(pos, d_dir, scale=1.0):
    d = d_dir.normalized()
    right = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fwd = right.cross(d).normalized()
    for k in range(6):
        ang = 2 * math.pi * k / 6
        rad_d = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        side = d.cross(rad_d).normalized()
        tl, tw = 0.012 * scale, 0.0044 * scale
        vl0 = bm_p.verts.new(pos - side * tw * 0.3); vr0 = bm_p.verts.new(pos + side * tw * 0.3)
        vl1 = bm_p.verts.new(pos + rad_d * tl * 0.55 - d * tl * 0.12 - side * tw * 0.55)
        vr1 = bm_p.verts.new(pos + rad_d * tl * 0.55 - d * tl * 0.12 + side * tw * 0.55)
        vt = bm_p.verts.new(pos + rad_d * tl * 0.92 - d * tl * 0.38)
        f1 = bm_p.faces.new((vl0, vr0, vr1, vl1)); f1.smooth = True; f1.material_index = 1
        f2 = bm_p.faces.new((vl1, vr1, vt)); f2.smooth = True; f2.material_index = 1
    for k in range(6):
        ang = 2 * math.pi * k / 6 + 0.25
        rad_d = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        add_tube([pos + rad_d * 0.001, pos + (d * 0.88 + rad_d * 0.35).normalized() * 0.0085 * scale], 0.00085 * scale, 0.00035 * scale, 4, 2)


for s_i in range(11):
    az = 2 * math.pi * s_i / 11 + rng.uniform(-0.2, 0.2)
    r0 = rng.uniform(0.02, 0.15)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), 0.0))
    tilt = math.radians(rng.uniform(10, 24))
    h = rng.uniform(0.68, 0.96)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (math.tan(tilt) * h * (i / 12.0) ** 1.2) + Vector((0, 0, h * i / 12.0)) for i in range(13)]
    add_tube(pts, 0.0032, 0.0012, 5, 0)
    for b_i in range(6):
        ub = 0.52 + 0.45 * (b_i / 5.0)
        i0 = min(11, int(ub * 12))
        bo = pts[i0].lerp(pts[i0 + 1], ub * 12 - i0)
        ba = az + rng.uniform(-1.8, 1.8)
        bd = Vector((math.cos(ba) * 0.7, math.sin(ba) * 0.7, rng.uniform(0.25, 0.6))).normalized()
        bl = rng.uniform(0.09, 0.17)
        bpts = [bo + bd * (bl * k / 3.0) for k in range(4)]
        add_tube(bpts, 0.0014, 0.0007, 4, 0)
        for pd in range(4):
            pb = bpts[min(2, pd)].lerp(bpts[min(3, pd + 1)], 0.5)
            pa = ba + rng.uniform(-1.0, 1.0)
            pe = pb + Vector((math.cos(pa) * 0.020, math.sin(pa) * 0.020, -0.014))
            add_tube([pb, pe], 0.0006, 0.00045, 4, 0)
            pdir = (pe - pb).normalized()
            if b_i <= 1 and rng.random() < 0.55:
                ret = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=rng.uniform(0.0065, 0.0085))
                for v in ret["verts"]:
                    v.co.z *= 1.15
                    v.co += pe + pdir * 0.007
                tag_verts(ret["verts"], 3)
            else:
                add_flower(pe, pdir, rng.uniform(0.95, 1.25))

bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
bm_p.to_mesh(mesh_p)
bm_p.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
# Reddish-burgundy basal sheath tint (like Tasred / D. tasmanica)
obj_l.data.materials.append(kit.build_leaf_shader("Mat_DTas_Leaf", (0.04, 0.15, 0.02), (0.09, 0.24, 0.03), sheath_col=(0.35, 0.04, 0.04)))
kit.build_organic_mat("Mat_DTas_Stem", (0.12, 0.08, 0.05), (0.20, 0.11, 0.09), rough=0.42)
kit.build_organic_mat("Mat_DTas_Tepal", (0.14, 0.17, 0.68), (0.28, 0.34, 0.88), rough=0.35, sss=0.28)
kit.build_organic_mat("Mat_DTas_Anther", (0.88, 0.62, 0.03), (0.98, 0.80, 0.10), rough=0.40, sss=0.18)
kit.build_organic_mat("Mat_DTas_Berry", (0.04, 0.09, 0.52), (0.10, 0.18, 0.74), rough=0.14, coat=0.70)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.95, 0.85), target_loc=(0.0, 0.0, 0.38), focus_dist=1.90)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "dianella_tasmanica.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "dianella_tasmanica_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Dianella tasmanica.")
