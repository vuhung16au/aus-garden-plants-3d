"""
Generate Lomandra hystrix (Creek Mat-rush) in Blender 5.x,
save blends/lomandra_hystrix.blend, and render renders/lomandra_hystrix_preview.png.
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

rng = random.Random(603)
scene = kit.setup_scene(collections=("LomandraHys_Foliage", "LomandraHys_Panicles", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. LUSH WEEPING BRIGHT-GREEN STRAP FOLIAGE
mesh_l = bpy.data.meshes.new("LomandraHys_Blades_Mesh")
obj_l = bpy.data.objects.new("LomandraHys_Blades", mesh_l)
bpy.data.collections["LomandraHys_Foliage"].objects.link(obj_l)

bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new("UVMap")
col_attr = bm.verts.layers.float_color.new("LeafData")

crowns = [Vector((0.0, 0.0, 0.0))]
for n_c, r0, r1 in [(7, 0.06, 0.12), (14, 0.12, 0.23)]:
    for i in range(n_c):
        ang = (2.0 * math.pi * i / n_c) + rng.uniform(-0.22, 0.22)
        r = rng.uniform(r0, r1)
        crowns.append(Vector((r * math.cos(ang), r * math.sin(ang), rng.uniform(-0.01, 0.01))))

N_SEG = 20


def add_blade(origin, azim, elev_deg, length, width, arch_drop, twist_deg, age_factor, l_rand):
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    elev = math.radians(elev_deg)
    step = length / N_SEG
    pts, tans = [], []
    cur = origin.copy()
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.35)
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
        w = width * (1.3 - 0.3 * t / 0.12) if t < 0.12 else (width if t < 0.78 else width * max(0.08, 1.0 - ((t - 0.78) / 0.22) ** 1.3))
        hw = w * 0.5
        groove = hw * (0.4 if t < 0.14 else 0.2)
        vl = bm.verts.new(p - right * hw + normal * groove)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * hw + normal * groove)
        for v in (vl, vc, vr):
            v[col_attr] = (l_rand, age_factor, max(0.0, (age_factor - 0.65) * 1.6) * (t ** 2.5), 1.0)
        rings.append((vl, vc, vr, t))

    for s in range(N_SEG):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0.0, 0.5), (c0, r0, r1, c1, 0.5, 1.0)]:
            f = bm.faces.new((a, b, c, d)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_layer].uv = uv


for c_pos in crowns:
    c_rad = Vector((c_pos.x, c_pos.y, 0)).length
    out_az = math.atan2(c_pos.y, c_pos.x) if c_rad > 0.01 else rng.uniform(0, 6.28)
    n_b = rng.randint(15, 20)
    for b in range(n_b):
        lt = b / max(1, n_b - 1)
        az = ((2 * math.pi * b / n_b) if c_rad < 0.02 else out_az + rng.uniform(-1.6, 1.6)) + rng.uniform(-0.2, 0.2)
        add_blade(c_pos, az, max(24.0, 82.0 - 48.0 * lt), rng.uniform(0.65, 0.98), rng.uniform(0.014, 0.020),
                  rng.uniform(0.65, 1.25) * (0.55 + 0.65 * lt), rng.uniform(-35, 35),
                  min(1.0, 0.25 * (c_rad / 0.23) + 0.75 * lt), rng.random())

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. MULTI-BRANCHED CREAMY-YELLOW FLOWER PANICLES (like lomandra_hystrix.jpg)
mesh_p = bpy.data.meshes.new("LomandraHys_Panicles_Mesh")
obj_p = bpy.data.objects.new("LomandraHys_Panicles", mesh_p)
bpy.data.collections["LomandraHys_Panicles"].objects.link(obj_p)
for mn in ("Mat_LHys_Scape", "Mat_LHys_Flower"):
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


def add_whorl(center, tan_v, n_fl=6, rad=0.005):
    right = tan_v.cross(Vector((1, 0, 0)) if abs(tan_v.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fwd = right.cross(tan_v).normalized()
    for k in range(n_fl):
        ang = 2 * math.pi * k / n_fl + rng.uniform(-0.2, 0.2)
        p = center + (right * math.cos(ang) + fwd * math.sin(ang)) * rad
        ret = bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=rng.uniform(0.0032, 0.0046))
        for v in ret["verts"]:
            v.co += p
        tag_verts(ret["verts"], 1)


for s_i in range(14):
    az = 2 * math.pi * s_i / 14 + rng.uniform(-0.2, 0.2)
    r0 = rng.uniform(0.02, 0.14)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), 0.0))
    tilt = math.radians(rng.uniform(12, 28))
    h = rng.uniform(0.58, 0.82)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (math.tan(tilt) * h * (i / 12.0) ** 1.2) + Vector((0, 0, h * i / 12.0)) for i in range(13)]
    add_tube(pts, 0.0045, 0.0020, 6, 0)
    for b_i in range(5):
        ub = 0.50 + 0.44 * (b_i / 4.0)
        i0 = min(11, int(ub * 12))
        bo = pts[i0].lerp(pts[i0 + 1], ub * 12 - i0)
        ba = az + rng.uniform(-1.5, 1.5)
        bd = Vector((math.cos(ba) * 0.65, math.sin(ba) * 0.65, rng.uniform(0.35, 0.75))).normalized()
        bl = rng.uniform(0.08, 0.16) * (1.1 - 0.4 * b_i / 4.0)
        bpts = [bo + bd * (bl * k / 4.0) for k in range(5)]
        add_tube(bpts, 0.0022, 0.0010, 4, 0)
        for w in range(8):
            wu = 0.18 + 0.80 * (w / 7.0)
            wi = min(3, int(wu * 4))
            wp = bpts[wi].lerp(bpts[wi + 1], wu * 4 - wi)
            add_whorl(wp, bd, n_fl=6, rad=0.0045)

bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
bm_p.to_mesh(mesh_p)
bm_p.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_l.data.materials.append(kit.build_leaf_shader("Mat_LHys_Leaf", (0.055, 0.185, 0.020), (0.135, 0.340, 0.032)))
kit.build_organic_mat("Mat_LHys_Scape", (0.08, 0.22, 0.03), (0.14, 0.30, 0.05), rough=0.38)
kit.build_organic_mat("Mat_LHys_Flower", (0.86, 0.82, 0.54), (0.97, 0.94, 0.78), rough=0.38, sss=0.28)

kit.setup_lighting_and_camera(cam_loc=(0.20, -2.05, 0.88), target_loc=(0.0, 0.0, 0.36), focus_dist=2.00)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "lomandra_hystrix.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "lomandra_hystrix_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Lomandra hystrix.")
