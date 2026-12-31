"""
Generate Frangipani (Plumeria rubra / obtusa) in Blender 5.x,
save blends/frangipani.blend, and render renders/frangipani_preview.png.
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

rng = random.Random(101)
scene = kit.setup_scene(collections=("Frangipani_Trunk", "Frangipani_Leaves", "Frangipani_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

# ---------------------------------------------------------------------------
# 1. TRUNK & DICHOTOMOUS SUCCULENT BRANCHES
# ---------------------------------------------------------------------------
mesh_t = bpy.data.meshes.new("Frangipani_Trunk_Mesh")
obj_t = bpy.data.objects.new("Frangipani_Trunk", mesh_t)
bpy.data.collections["Frangipani_Trunk"].objects.link(obj_t)

bm_t = bmesh.new()
uv_t = bm_t.loops.layers.uv.new("UVMap")
tip_nodes = []  # (pos, dir) of terminal branch tips


def add_branch_seg(pts, r0, r1, n_ring=12, cap_end=False):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tan.z) > 0.9 else Vector((0.0, 0.0, 1.0))
        right = tan.cross(up_ref).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        ring = []
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring
            wob = 1.0 + 0.04 * math.sin(ang * 3 + i)
            ring.append(bm_t.verts.new(p + (right * math.cos(ang) + fwd * math.sin(ang)) * (rad * wob)))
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
    n_pts = 7
    pts = []
    cur = p_start.copy()
    d = dir_v.normalized()
    for i in range(n_pts):
        pts.append(cur.copy())
        if i < n_pts - 1:
            # Slight organic curve upward/outward
            d = (d + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0.10))).normalized()
            cur = cur + d * (length / (n_pts - 1))

    r_end = max(0.017, radius * (0.74 if depth > 0 else 0.88))
    add_branch_seg(pts, radius, r_end, n_ring=(14 if depth == 0 else 10), cap_end=(depth >= 3))

    if depth >= 3:
        tip_nodes.append((pts[-1], d))
        return

    # Dichotomous / trichotomous fork (classic Plumeria architecture)
    n_fork = 3 if depth == 0 else rng.choice([2, 2, 3])
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(d.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = d.cross(up_ref).normalized()
    fwd = right.cross(d).normalized()
    base_az = rng.uniform(0, 2 * math.pi)
    spread = math.radians(rng.uniform(28.0, 42.0))
    for k in range(n_fork):
        az = base_az + 2.0 * math.pi * k / n_fork + rng.uniform(-0.3, 0.3)
        rad_dir = (right * math.cos(az) + fwd * math.sin(az)).normalized()
        child_dir = (d * math.cos(spread) + rad_dir * math.sin(spread) + Vector((0, 0, 0.12))).normalized()
        grow_plumeria(pts[-1] - d * (r_end * 0.45), child_dir, r_end * 0.88, length * rng.uniform(0.72, 0.86), depth + 1)


grow_plumeria(Vector((0.0, 0.0, -0.02)), Vector((0.04, -0.03, 1.0)), radius=0.095, length=0.82, depth=0)
bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
bm_t.to_mesh(mesh_t)
bm_t.free()

# ---------------------------------------------------------------------------
# 2. TERMINAL ROSETTE OBOVATE LEAVES (Frangipani_Leaves)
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
        # Droop slightly toward tip
        tan = (d + Vector((0, 0, -0.45 * (t ** 1.4)))).normalized()
        # Petiole (t < 0.18) -> obovate lamina (widest at t ~ 0.65) -> pointed apex
        if t < 0.18:
            w = max_w * 0.09
        else:
            u = (t - 0.18) / 0.82
            w = max_w * math.sin(math.pi * (u ** 0.72))
        hw = w * 0.5
        fold = hw * 0.16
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
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(tip_dir.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = tip_dir.cross(up_ref).normalized()
    fwd = right.cross(tip_dir).normalized()
    n_leaves = rng.randint(11, 15)
    for i in range(n_leaves):
        ang = i * 2.39996 + rng.uniform(-0.15, 0.15)  # Golden angle spiral
        elev = rng.uniform(0.15, 0.85)
        rad_dir = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        l_dir = (rad_dir * math.cos(elev) + tip_dir * math.sin(elev)).normalized()
        add_plumeria_leaf(tip_pos - tip_dir * (0.02 * (i / n_leaves)), l_dir,
                          rng.uniform(0.20, 0.30), rng.uniform(0.065, 0.090), rng.random())

bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(mesh_l)
bm_l.free()

# ---------------------------------------------------------------------------
# 3. PINWHEEL FRANGIPANI FLOWERS IN TERMINAL CYMES (Frangipani_Flowers)
# ---------------------------------------------------------------------------
mesh_f = bpy.data.meshes.new("Frangipani_Flowers_Mesh")
obj_f = bpy.data.objects.new("Frangipani_Flowers", mesh_f)
bpy.data.collections["Frangipani_Flowers"].objects.link(obj_f)

for mname in ("Mat_Frangipani_Pedicel", "Mat_Frangipani_Petal"):
    obj_f.data.materials.append(bpy.data.materials.new(mname))

bm_f = bmesh.new()
uv_f = bm_f.loops.layers.uv.new("UVMap")


def add_pedicel(p0, p1, r=0.0028):
    d = (p1 - p0).normalized()
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(d.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = d.cross(up_ref).normalized()
    fwd = right.cross(d).normalized()
    n = 6
    v0 = [bm_f.verts.new(p0 + (right * math.cos(2 * math.pi * k / n) + fwd * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
    v1 = [bm_f.verts.new(p1 + (right * math.cos(2 * math.pi * k / n) + fwd * math.sin(2 * math.pi * k / n)) * (r * 0.8)) for k in range(n)]
    for k in range(n):
        k2 = (k + 1) % n
        f = bm_f.faces.new((v0[k], v0[k2], v1[k2], v1[k]))
        f.smooth = True
        f.material_index = 0


def add_frangipani_flower(pos, normal_dir, scale=1.0):
    d = normal_dir.normalized()
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(d.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = d.cross(up_ref).normalized()
    fwd = right.cross(d).normalized()

    # 5 overlapping contorted pinwheel petals
    for k in range(5):
        ang = 2.0 * math.pi * k / 5.0
        rad_dir = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        side = d.cross(rad_dir).normalized()
        p_len = 0.036 * scale
        p_wid = 0.019 * scale

        rings = []
        for s in range(5):
            t = s / 4.0
            # Funnel at base -> flare outward -> gentle twist (contorted pinwheel)
            lift = d * (0.008 * scale * (1.0 - (1.0 - t) ** 2) + 0.006 * scale * math.sin(t * math.pi))
            center = pos + rad_dir * (p_len * t) + lift
            w = p_wid * math.sin(math.pi * (0.15 + 0.82 * t))
            twist = 0.28 * t
            # Slight overlap tilt so each petal tucks under its neighbor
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
    if rng.random() < 0.15:
        continue
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(tip_dir.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = tip_dir.cross(up_ref).normalized()
    fwd = right.cross(tip_dir).normalized()
    stalk_top = tip_pos + tip_dir * 0.06
    add_pedicel(tip_pos, stalk_top, r=0.004)
    n_fl = rng.randint(5, 8)
    for k in range(n_fl):
        ang = 2.0 * math.pi * k / n_fl + rng.uniform(-0.2, 0.2)
        rad = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
        fl_pos = stalk_top + rad * rng.uniform(0.025, 0.055) + tip_dir * rng.uniform(0.015, 0.045)
        add_pedicel(stalk_top, fl_pos, r=0.0022)
        fl_norm = (tip_dir * 0.7 + rad * 0.5).normalized()
        add_frangipani_flower(fl_pos, fl_norm, scale=rng.uniform(0.85, 1.15))

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

# ---------------------------------------------------------------------------
# 4. GROUND, SHADERS & CAMERA
# ---------------------------------------------------------------------------
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

mat_bark = kit.build_organic_mat("Mat_Frangipani_Bark", (0.16, 0.14, 0.12), (0.28, 0.25, 0.21), rough=0.78, sss=0.0, noise_scale=18.0, bump_str=0.45)
obj_t.data.materials.append(mat_bark)

mat_leaf = kit.build_leaf_shader("Mat_Frangipani_Leaf", col_deep=(0.032, 0.135, 0.018), col_fresh=(0.075, 0.220, 0.028), sheath_col=(0.12, 0.20, 0.04), vein_scale=16.0)
obj_l.data.materials.append(mat_leaf)

kit.build_organic_mat("Mat_Frangipani_Pedicel", (0.16, 0.22, 0.05), (0.32, 0.12, 0.10), rough=0.45, sss=0.12)

# Petal shader: golden-yellow throat -> creamy-white outer petal
mat_pet = bpy.data.materials["Mat_Frangipani_Petal"]
mat_pet.use_nodes = True
nt_p = mat_pet.node_tree
bsdf_p = kit.get_principled(nt_p)
tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
sep_p = nt_p.nodes.new("ShaderNodeSeparateXYZ")
nt_p.links.new(tc_p.outputs["UV"], sep_p.inputs["Vector"])
ramp_p = nt_p.nodes.new("ShaderNodeValToRGB")
ramp_p.color_ramp.elements[0].position = 0.05
ramp_p.color_ramp.elements[0].color = (0.98, 0.68, 0.03, 1.0)  # Golden-yellow eye
ramp_p.color_ramp.elements[1].position = 0.48
ramp_p.color_ramp.elements[1].color = (0.97, 0.96, 0.91, 1.0)  # Creamy-white waxy petal
nt_p.links.new(sep_p.outputs["Y"], ramp_p.inputs["Fac"])
nt_p.links.new(ramp_p.outputs["Color"], bsdf_p.inputs["Base Color"])
kit.set_sock(bsdf_p, "Roughness", 0.30)
kit.set_sock(bsdf_p, "Subsurface Weight", 0.35)
kit.set_sock(bsdf_p, "Subsurface Scale", 0.008)

kit.setup_lighting_and_camera(cam_loc=(0.30, -4.65, 2.05), target_loc=(0.0, 0.0, 1.45), focus_dist=4.60)

blend_path = os.path.join(REPO_ROOT, "blends", "frangipani.blend")
render_path = os.path.join(REPO_ROOT, "renders", "frangipani_preview.png")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({len(tip_nodes)} branch tips).")
