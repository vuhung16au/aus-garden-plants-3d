"""
Standalone Blender 5.x script to generate Lilyturf (Liriope muscari),
save lilyturfs.blend, and render lilyturfs_preview.png.

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python generate_lilyturf.py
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

rng = random.Random(512)
scene = kit.setup_scene(collections=("Lilyturf_Foliage", "Lilyturf_Spikes", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. BUILD LIRIOPE MUSCARI ARCHING FOLIAGE
mesh_l = bpy.data.meshes.new("Lilyturf_Leaves_Mesh")
obj_l = bpy.data.objects.new("Lilyturf_Leaves", mesh_l)
bpy.data.collections["Lilyturf_Foliage"].objects.link(obj_l)

bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new("UVMap")
col_attr = bm.verts.layers.float_color.new("LeafData")

crowns = [Vector((0.0, 0.0, 0.0))]
for n_c, r0, r1 in [(6, 0.035, 0.085), (12, 0.085, 0.16)]:
    for i in range(n_c):
        ang = (2.0 * math.pi * i / n_c) + rng.uniform(-0.25, 0.25)
        r = rng.uniform(r0, r1)
        crowns.append(Vector((r * math.cos(ang), r * math.sin(ang), rng.uniform(-0.006, 0.006))))

N_SEG = 18


def add_liriope_leaf(origin, azim, elev_deg, length, width, arch_drop, twist_deg, age_factor, leaf_rand):
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    elev = math.radians(elev_deg)
    step_len = length / N_SEG
    pts, tangents = [], []
    cur = origin.copy()
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.35)
        tan = (dir_xy * math.cos(pitch) + Vector((0.0, 0.0, math.sin(pitch)))).normalized()
        pts.append(cur.copy())
        tangents.append(tan)
        cur = cur + tan * step_len

    rings = []
    twist_rad = math.radians(twist_deg)
    for s in range(N_SEG + 1):
        t = s / N_SEG
        p, tan = pts[s], tangents[s]
        right = tan.cross(Vector((0.0, 0.0, 1.0)))
        right = side_xy if right.length < 1e-4 else right.normalized()
        normal = right.cross(tan).normalized()
        rot_q = Matrix.Rotation(twist_rad * t, 3, tan)
        right = rot_q @ right
        normal = rot_q @ normal

        if t < 0.14:
            w = width * (0.75 + 0.25 * (t / 0.14))
        elif t < 0.72:
            w = width
        else:
            w = width * max(0.03, 1.0 - ((t - 0.72) / 0.28) ** 1.4)

        half_w = w * 0.5
        groove = half_w * (0.35 if t < 0.15 else 0.18)
        dryness = max(0.0, (age_factor - 0.65) * 1.8) * (t ** 3.2)
        vl = bm.verts.new(p + right * (-half_w) + normal * groove)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * (half_w) + normal * groove)
        for v in (vl, vc, vr):
            v[col_attr] = (leaf_rand, age_factor, min(1.0, dryness), 1.0)
        rings.append((vl, vc, vr, t))

    for s in range(N_SEG):
        l0, c0, r0, t0 = rings[s]
        l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0.0, 0.5), (c0, r0, r1, c1, 0.5, 1.0)]:
            f = bm.faces.new((a, b, c, d))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_layer].uv = uv


leaf_count = 0
for c_pos in crowns:
    c_rad = Vector((c_pos.x, c_pos.y, 0.0)).length
    out_azim = math.atan2(c_pos.y, c_pos.x) if c_rad > 0.01 else rng.uniform(0, 6.28)
    n_b = rng.randint(15, 20)
    for b in range(n_b):
        lt = b / max(1, n_b - 1)
        azim = ((2.0 * math.pi * b / n_b) if c_rad < 0.02 else out_azim + rng.uniform(-1.7, 1.7)) + rng.uniform(-0.2, 0.2)
        elev_deg = 78.0 - 46.0 * lt + rng.uniform(-5.0, 5.0)
        length = rng.uniform(0.32, 0.48) * (0.85 + 0.22 * math.sin(lt * math.pi))
        width = rng.uniform(0.010, 0.015)
        arch_drop = rng.uniform(0.65, 1.25) * (0.55 + 0.65 * lt)
        add_liriope_leaf(
            c_pos + Vector((rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), 0.0)),
            azim, elev_deg, length, width, arch_drop, rng.uniform(-30, 30),
            min(1.0, 0.25 * (c_rad / 0.16) + 0.75 * lt), rng.random()
        )
        leaf_count += 1

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. BUILD GRAPE-HYACINTH-LIKE PURPLE SPIKES (O(1) face tagging)
mesh_s = bpy.data.meshes.new("Lilyturf_Spikes_Mesh")
obj_s = bpy.data.objects.new("Lilyturf_Spikes", mesh_s)
bpy.data.collections["Lilyturf_Spikes"].objects.link(obj_s)

for mname in ("Mat_Liriope_Scape", "Mat_Liriope_Petal", "Mat_Liriope_Bud", "Mat_Liriope_Anther"):
    obj_s.data.materials.append(bpy.data.materials.new(mname))

bm_s = bmesh.new()


def add_tube_s(pts, r0, r1, n_ring=6, mat_idx=0):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tan.z) > 0.9 else Vector((0.0, 0.0, 1.0))
        right = tan.cross(up_ref).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        rings.append([bm_s.verts.new(p + (right * math.cos(2 * math.pi * k / n_ring) + fwd * math.sin(2 * math.pi * k / n_ring)) * rad) for k in range(n_ring)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            f = bm_s.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True
            f.material_index = mat_idx


def tag_icosphere(verts, mat_idx):
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f)
                f.smooth = True
                f.material_index = mat_idx


def add_liriope_bud(pos, out_dir, rad=0.0034):
    ret = bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=rad)
    rot = out_dir.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for v in ret["verts"]:
        v.co.z *= 1.25
        v.co = (Matrix.Translation(pos + out_dir * rad) @ rot) @ v.co
    tag_icosphere(ret["verts"], 2)


def add_liriope_flower(pos, out_dir, scale=1.0):
    d = out_dir.normalized()
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(d.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = d.cross(up_ref).normalized()
    fwd = right.cross(d).normalized()
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        rad_dir = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        side = d.cross(rad_dir).normalized()
        t_len = 0.0052 * scale
        t_wid = 0.0026 * scale
        p_mid = pos + d * (t_len * 0.45) + rad_dir * (t_len * 0.55)
        p_tip = pos + d * (t_len * 0.65) + rad_dir * (t_len * 0.95)
        vl0 = bm_s.verts.new(pos + side * (-t_wid * 0.35))
        vr0 = bm_s.verts.new(pos + side * (t_wid * 0.35))
        vl1 = bm_s.verts.new(p_mid + side * (-t_wid * 0.55))
        vr1 = bm_s.verts.new(p_mid + side * (t_wid * 0.55))
        vt = bm_s.verts.new(p_tip)
        f1 = bm_s.faces.new((vl0, vr0, vr1, vl1)); f1.smooth = True; f1.material_index = 1
        f2 = bm_s.faces.new((vl1, vr1, vt)); f2.smooth = True; f2.material_index = 1
    ret = bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.0014 * scale)
    for v in ret["verts"]:
        v.co += pos + d * (0.0022 * scale)
    tag_icosphere(ret["verts"], 3)


for s_idx in range(12):
    azim = (2.0 * math.pi * s_idx / 12.0) + rng.uniform(-0.22, 0.22)
    r_orig = rng.uniform(0.015, 0.11)
    orig = Vector((r_orig * math.cos(azim), r_orig * math.sin(azim), 0.0))
    tilt = math.radians(rng.uniform(4.0, 18.0))
    height = rng.uniform(0.38, 0.52)
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    pts = [orig + dir_xy * (math.tan(tilt) * height * (i / 14.0) ** 1.15) + Vector((0, 0, height * i / 14.0)) for i in range(15)]
    add_tube_s(pts, 0.0038, 0.0020, n_ring=7, mat_idx=0)

    n_whorls = 22
    for w_i in range(n_whorls):
        u_w = 0.56 + 0.43 * (w_i / max(1, n_whorls - 1))
        idx_f = u_w * 14
        i0 = min(13, int(idx_f))
        pos_w = pts[i0].lerp(pts[i0 + 1], idx_f - i0)
        tan_w = (pts[i0 + 1] - pts[i0]).normalized()
        right = tan_w.cross(Vector((1.0, 0.0, 0.0)) if abs(tan_w.z) > 0.9 else Vector((0.0, 0.0, 1.0))).normalized()
        fwd = right.cross(tan_w).normalized()

        n_cl = rng.randint(5, 7)
        taper = 1.0 - 0.35 * (w_i / max(1, n_whorls - 1))
        for c_i in range(n_cl):
            c_ang = (2.0 * math.pi * c_i / n_cl) + w_i * 0.45 + rng.uniform(-0.2, 0.2)
            rad_dir = (right * math.cos(c_ang) + fwd * math.sin(c_ang)).normalized()
            ped_dir = (rad_dir * 0.85 + tan_w * rng.uniform(0.1, 0.4)).normalized()
            ped_end = pos_w + ped_dir * (0.0065 * taper)
            add_tube_s([pos_w, ped_end], 0.0007, 0.0005, n_ring=4, mat_idx=0)
            if u_w < 0.82 and rng.random() < 0.48:
                add_liriope_flower(ped_end, ped_dir, scale=taper * rng.uniform(0.9, 1.15))
            else:
                add_liriope_bud(ped_end, ped_dir, rad=0.0030 * taper)

bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
bm_s.to_mesh(mesh_s)
bm_s.free()

# 3. GROUND, SHADERS & LIGHTING VIA BLENDER PLANT KIT
kit.build_garden_ground(rng, chip_count=2000, pebble_count=7)

mat_leaf = kit.build_leaf_shader("Mat_Liriope_Leaf", col_deep=(0.025, 0.115, 0.015), col_fresh=(0.075, 0.220, 0.025))
obj_l.data.materials.append(mat_leaf)

kit.build_organic_mat("Mat_Liriope_Scape", (0.14, 0.06, 0.12), (0.24, 0.11, 0.20), rough=0.42, sss=0.12)
kit.build_organic_mat("Mat_Liriope_Petal", (0.36, 0.20, 0.68), (0.56, 0.38, 0.84), rough=0.34, sss=0.28)
kit.build_organic_mat("Mat_Liriope_Bud", (0.42, 0.25, 0.72), (0.64, 0.46, 0.88), rough=0.26, sss=0.24, coat=0.35)
kit.build_organic_mat("Mat_Liriope_Anther", (0.88, 0.72, 0.12), (0.98, 0.86, 0.28), rough=0.45, sss=0.18)

kit.setup_lighting_and_camera(cam_loc=(0.14, -1.25, 0.58), target_loc=(0.0, 0.0, 0.22), focus_dist=1.20)

blend_path = os.path.join(REPO_ROOT, "blends", "lilyturfs.blend")
render_path = os.path.join(REPO_ROOT, "renders", "lilyturfs_preview.png")
os.makedirs(os.path.dirname(blend_path), exist_ok=True)
os.makedirs(os.path.dirname(render_path), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({leaf_count} leaves).")
