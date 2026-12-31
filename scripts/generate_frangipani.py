"""
Generate realistic Frangipani (Plumeria rubra) matching real Sydney garden trees:
  - Short stout dark-grey-brown trunk branching into a wide umbrella dome (50+ tips)
  - Dense overlapping terminal rosettes of large broad glossy leaves with herringbone veins
  - Showy bouquets of large 5-petal pinwheel flowers (golden-yellow throat, creamy-white, soft pink blush)

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_frangipani.py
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

rng = random.Random(101)
scene = kit.setup_scene(
    collections=("Frangipani_Trunk", "Frangipani_Leaves", "Frangipani_Flowers", "Garden_Ground", "Studio_Rig"),
    samples=96,
)

# ---------------------------------------------------------------------------
# 1. WIDE UMBRELLA-DOME DICHOTOMOUS BRANCHING (50+ terminal tips)
# ---------------------------------------------------------------------------
mesh_t = bpy.data.meshes.new("Frangipani_Trunk_Mesh")
obj_t = bpy.data.objects.new("Frangipani_Trunk", mesh_t)
bpy.data.collections["Frangipani_Trunk"].objects.link(obj_t)

bm_t = bmesh.new()
uv_t = bm_t.loops.layers.uv.new("UVMap")
tip_nodes = []


def add_branch_seg(pts, r0, r1, n_ring=10, cap_end=False):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        ring = []
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring
            wob = 1.0 + 0.04 * math.sin(ang * 3 + i)
            ring.append(bm_t.verts.new(p + (rt * math.cos(ang) + fw * math.sin(ang)) * (rad * wob)))
        rings.append((ring, u))
    for i in range(len(rings) - 1):
        r_a, u0 = rings[i]
        r_b, u1 = rings[i + 1]
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            f = bm_t.faces.new((r_a[k], r_a[k2], r_b[k2], r_b[k]))
            f.smooth = True
            for loop, uv in zip(f.loops, [(k / n_ring, u0), ((k + 1) / n_ring, u0), ((k + 1) / n_ring, u1), (k / n_ring, u1)]):
                loop[uv_t].uv = uv
    if cap_end:
        last_ring, _ = rings[-1]
        tan = (pts[-1] - pts[-2]).normalized()
        v_tip = bm_t.verts.new(pts[-1] + tan * (r1 * 0.45))
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            f = bm_t.faces.new((last_ring[k], last_ring[k2], v_tip))
            f.smooth = True


def grow_plumeria(p_start, dir_v, radius, length, depth):
    n_pts = 6
    pts = [p_start.copy()]
    cur = p_start.copy()
    d = dir_v.normalized()
    for i in range(1, n_pts):
        out_xy = Vector((cur.x, cur.y, 0.0))
        if out_xy.length > 0.05 and depth >= 2:
            out_xy.normalize()
            d = (d + out_xy * 0.08 + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0.04))).normalized()
        else:
            d = (d + Vector((rng.uniform(-0.07, 0.07), rng.uniform(-0.07, 0.07), 0.08))).normalized()
        cur = cur + d * (length / (n_pts - 1))
        pts.append(cur.copy())

    r_end = max(0.015, radius * (0.76 if depth > 0 else 0.88))
    add_branch_seg(pts, radius, r_end, n_ring=(14 if depth == 0 else 8), cap_end=(depth >= 4))

    if depth >= 4:
        tip_nodes.append((pts[-1], d))
        return

    n_fork = 3 if depth == 0 else (3 if depth == 1 else 2)
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    base_az = rng.uniform(0, 2 * math.pi)
    spread = math.radians(rng.uniform(32.0, 48.0) if depth <= 1 else rng.uniform(24.0, 38.0))
    for k in range(n_fork):
        az = base_az + 2.0 * math.pi * k / n_fork + rng.uniform(-0.35, 0.35)
        rad_dir = (rt * math.cos(az) + fw * math.sin(az)).normalized()
        child_dir = (d * math.cos(spread) + rad_dir * math.sin(spread) + Vector((0, 0, 0.08))).normalized()
        grow_plumeria(pts[-1] - d * (r_end * 0.5), child_dir, r_end * 0.88, length * rng.uniform(0.76, 0.88), depth + 1)


grow_plumeria(Vector((0.0, 0.0, -0.02)), Vector((0.03, -0.02, 1.0)), radius=0.095, length=0.48, depth=0)
bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
bm_t.to_mesh(mesh_t)
bm_t.free()

# ---------------------------------------------------------------------------
# 2. LUSH OVERLAPPING ROSETTES OF LARGE OBOVATE LEAVES (Frangipani_Leaves)
# ---------------------------------------------------------------------------
mesh_l = bpy.data.meshes.new("Frangipani_Leaves_Mesh")
obj_l = bpy.data.objects.new("Frangipani_Leaves", mesh_l)
bpy.data.collections["Frangipani_Leaves"].objects.link(obj_l)

bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")


def add_plumeria_leaf(origin, dir_v, length, max_w, l_rand):
    d = dir_v.normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    right = d.cross(up_ref).normalized()
    normal = right.cross(d).normalized()
    if normal.z < 0:
        normal = -normal
        right = -right

    n_seg = 10
    rings = []
    cur = origin.copy()
    step = length / n_seg
    for s in range(n_seg + 1):
        t = s / n_seg
        tan = (d + Vector((0, 0, -0.42 * (t ** 1.4)))).normalized()
        if t < 0.14:
            w = max_w * 0.10
        else:
            u = (t - 0.14) / 0.86
            w = max_w * math.sin(math.pi * (u ** 0.72))
        hw = w * 0.5
        fold = hw * 0.18
        vl = bm_l.verts.new(cur - right * hw + normal * fold)
        vc = bm_l.verts.new(cur)
        vr = bm_l.verts.new(cur + right * hw + normal * fold)
        for v in (vl, vc, vr):
            v[col_l] = (l_rand, t, 0.0, 1.0)
        rings.append((vl, vc, vr, t))
        cur = cur + tan * step

    for s in range(n_seg):
        l0, c0, r0, t0 = rings[s]
        l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d_v, u0, u1 in [(l0, c0, c1, l1, 0.0, 0.5), (c0, r0, r1, c1, 0.5, 1.0)]:
            f = bm_l.faces.new((a, b, c, d_v))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_l].uv = uv


for tip_pos, tip_dir in tip_nodes:
    rt = tip_dir.cross(Vector((1, 0, 0)) if abs(tip_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(tip_dir).normalized()
    n_leaves = rng.randint(18, 24)
    for i in range(n_leaves):
        ang = i * 2.39996 + rng.uniform(-0.14, 0.14)
        elev = rng.uniform(0.05, 0.85)
        rad_dir = (rt * math.cos(ang) + fw * math.sin(ang)).normalized()
        l_dir = (rad_dir * math.cos(elev) + tip_dir * math.sin(elev)).normalized()
        add_plumeria_leaf(
            tip_pos - tip_dir * (0.04 * (i / n_leaves)),
            l_dir,
            rng.uniform(0.24, 0.34),
            rng.uniform(0.085, 0.125),
            rng.random(),
        )

bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(mesh_l)
bm_l.free()

# ---------------------------------------------------------------------------
# 3. SHOWY PINWHEEL FLOWER BOUQUETS (Frangipani_Flowers)
# ---------------------------------------------------------------------------
mesh_f = bpy.data.meshes.new("Frangipani_Flowers_Mesh")
obj_f = bpy.data.objects.new("Frangipani_Flowers", mesh_f)
bpy.data.collections["Frangipani_Flowers"].objects.link(obj_f)

for mname in ("Mat_Frangipani_Pedicel", "Mat_Frangipani_Petal"):
    obj_f.data.materials.append(bpy.data.materials.new(mname))

bm_f = bmesh.new()
uv_f = bm_f.loops.layers.uv.new("UVMap")


def add_pedicel(p0, p1, r=0.0032):
    d = (p1 - p0).normalized()
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()
    n = 6
    v0 = [bm_f.verts.new(p0 + (rt * math.cos(2 * math.pi * k / n) + fw * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    v1 = [bm_f.verts.new(p1 + (rt * math.cos(2 * math.pi * k / n) + fw * math.sin(2 * math.pi * k / n)) * (r * 0.8)) for k in range(n)]
    for k in range(n):
        k2 = (k + 1) % n
        f = bm_f.faces.new((v0[k], v0[k2], v1[k2], v1[k]))
        f.smooth = True
        f.material_index = 0


def add_frangipani_flower(pos, normal_dir, scale=1.0):
    d = normal_dir.normalized()
    rt = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(d).normalized()

    for k in range(5):
        ang = 2.0 * math.pi * k / 5.0
        rad_dir = (rt * math.cos(ang) + fw * math.sin(ang)).normalized()
        side = d.cross(rad_dir).normalized()
        p_len = 0.045 * scale
        p_wid = 0.026 * scale

        rings = []
        for s in range(5):
            t = s / 4.0
            lift = d * (0.010 * scale * (1.0 - (1.0 - t) ** 2) + 0.006 * scale * math.sin(t * math.pi))
            center = pos + rad_dir * (p_len * t) + lift
            w = p_wid * math.sin(math.pi * (0.15 + 0.82 * t))
            twist = 0.30 * t
            edge_dir = (side * math.cos(twist) + d * math.sin(twist)).normalized()
            vl = bm_f.verts.new(center - edge_dir * (w * 0.5))
            vr = bm_f.verts.new(center + edge_dir * (w * 0.5))
            rings.append((vl, vr, t))
        for s in range(4):
            l0, r0, t0 = rings[s]
            l1, r1, t1 = rings[s + 1]
            f = bm_f.faces.new((l0, r0, r1, l1))
            f.smooth = True
            f.material_index = 1
            for loop, uv in zip(f.loops, [(0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1)]):
                loop[uv_f].uv = uv


for tip_pos, tip_dir in tip_nodes:
    if rng.random() < 0.25:
        continue
    rt = tip_dir.cross(Vector((1, 0, 0)) if abs(tip_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
    fw = rt.cross(tip_dir).normalized()
    stalk_top = tip_pos + tip_dir * 0.08
    add_pedicel(tip_pos, stalk_top, r=0.0045)
    n_fl = rng.randint(8, 12)
    for k in range(n_fl):
        ang = 2.0 * math.pi * k / n_fl + rng.uniform(-0.2, 0.2)
        rad = (rt * math.cos(ang) + fw * math.sin(ang)).normalized()
        fl_pos = stalk_top + rad * rng.uniform(0.030, 0.070) + tip_dir * rng.uniform(0.015, 0.055)
        add_pedicel(stalk_top, fl_pos, r=0.0024)
        out_bias = Vector((fl_pos.x, fl_pos.y, 0.35)).normalized()
        fl_norm = (tip_dir * 0.5 + rad * 0.4 + out_bias * 0.4).normalized()
        add_frangipani_flower(fl_pos, fl_norm, scale=rng.uniform(0.95, 1.25))

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

# ---------------------------------------------------------------------------
# 4. GROUND, REALISTIC SHADERS & CAMERA
# ---------------------------------------------------------------------------
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

mat_bark = kit.build_organic_mat("Mat_Frangipani_Bark", (0.09, 0.08, 0.065), (0.19, 0.165, 0.135), rough=0.82, sss=0.0, noise_scale=22.0, bump_str=0.50)
obj_t.data.materials.append(mat_bark)

mat_leaf = kit.build_leaf_shader("Mat_Frangipani_Leaf", col_deep=(0.025, 0.125, 0.016), col_fresh=(0.065, 0.215, 0.024), sheath_col=(0.08, 0.18, 0.03), vein_scale=18.0)
obj_l.data.materials.append(mat_leaf)

kit.build_organic_mat("Mat_Frangipani_Pedicel", (0.28, 0.04, 0.04), (0.42, 0.08, 0.06), rough=0.45, sss=0.14)

mat_pet = bpy.data.materials["Mat_Frangipani_Petal"]
mat_pet.use_nodes = True
nt_p = mat_pet.node_tree
bsdf_p = kit.get_principled(nt_p)
tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
sep_p = nt_p.nodes.new("ShaderNodeSeparateXYZ")
nt_p.links.new(tc_p.outputs["UV"], sep_p.inputs["Vector"])

ramp_p = nt_p.nodes.new("ShaderNodeValToRGB")
ramp_p.color_ramp.elements[0].position = 0.08
ramp_p.color_ramp.elements[0].color = (0.98, 0.65, 0.02, 1.0)
e_mid = ramp_p.color_ramp.elements.new(0.42)
e_mid.color = (0.98, 0.97, 0.94, 1.0)
ramp_p.color_ramp.elements[2].position = 0.92
ramp_p.color_ramp.elements[2].color = (0.95, 0.72, 0.80, 1.0)
nt_p.links.new(sep_p.outputs["Y"], ramp_p.inputs["Fac"])
nt_p.links.new(ramp_p.outputs["Color"], bsdf_p.inputs["Base Color"])
kit.set_sock(bsdf_p, "Roughness", 0.28)
kit.set_sock(bsdf_p, "Subsurface Weight", 0.36)
kit.set_sock(bsdf_p, "Subsurface Scale", 0.008)

kit.setup_lighting_and_camera(cam_loc=(0.25, -3.95, 1.55), target_loc=(0.0, 0.0, 1.05), focus_dist=3.90)

blend_path = os.path.join(REPO_ROOT, "blends", "frangipani.blend")
render_path = os.path.join(REPO_ROOT, "renders", "frangipani_preview.png")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({len(tip_nodes)} branch tips).")
