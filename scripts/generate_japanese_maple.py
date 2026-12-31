"""
Generate Japanese Maple (Acer palmatum) in Blender 5.x,
save blends/japanese_maple.blend, and render renders/japanese_maple_preview.png.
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

rng = random.Random(202)
scene = kit.setup_scene(collections=("Maple_Trunk", "Maple_Leaves", "Garden_Ground", "Studio_Rig"), samples=96)

# ---------------------------------------------------------------------------
# 1. SINUOUS LAYERED TRUNK & FINE DECIDUOUS BRANCHING (Maple_Trunk)
# ---------------------------------------------------------------------------
mesh_t = bpy.data.meshes.new("Maple_Trunk_Mesh")
obj_t = bpy.data.objects.new("Maple_Trunk", mesh_t)
bpy.data.collections["Maple_Trunk"].objects.link(obj_t)
bm_t = bmesh.new()

twig_tips = []


def add_branch_tube(pts, r0, r1, n_ring=8):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tan.z) > 0.9 else Vector((0.0, 0.0, 1.0))
        right = tan.cross(up_ref).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        rings.append([bm_t.verts.new(p + (right * math.cos(2 * math.pi * k / n_ring) + fwd * math.sin(2 * math.pi * k / n_ring)) * rad) for k in range(n_ring)])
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
    for i in range(1, n_pts):
        # Tiered horizontal-arching grace on outer limbs
        arch = -0.06 if depth >= 2 else 0.04
        d = (d + Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), arch))).normalized()
        cur = cur + d * (length / (n_pts - 1))
        pts.append(cur.copy())

    r_end = max(0.0022, radius * 0.64)
    add_branch_tube(pts, radius, r_end, n_ring=(10 if depth == 0 else (7 if depth < 3 else 5)))

    if depth >= 4:
        twig_tips.append((pts[-1], d))
        return
    if depth >= 2:
        twig_tips.append((pts[len(pts) // 2], d))

    n_children = 3 if depth <= 1 else 2
    up_ref = Vector((1.0, 0.0, 0.0)) if abs(d.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    right = d.cross(up_ref).normalized()
    fwd = right.cross(d).normalized()
    base_az = rng.uniform(0, 6.28)
    for k in range(n_children):
        az = base_az + 2.0 * math.pi * k / n_children + rng.uniform(-0.4, 0.4)
        spread = math.radians(rng.uniform(28.0, 52.0))
        rad = (right * math.cos(az) + fwd * math.sin(az)).normalized()
        c_dir = (d * math.cos(spread) + rad * math.sin(spread)).normalized()
        grow_maple(pts[-1], c_dir, r_end * 0.85, length * rng.uniform(0.68, 0.82), depth + 1)


# Sinuous primary trunk + 1 secondary basal stem
grow_maple(Vector((0.0, 0.0, -0.02)), Vector((0.12, 0.05, 1.0)), radius=0.068, length=0.72, depth=0)
grow_maple(Vector((-0.03, 0.02, 0.05)), Vector((-0.28, -0.15, 0.95)), radius=0.038, length=0.58, depth=1)

bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
bm_t.to_mesh(mesh_t)
bm_t.free()

# ---------------------------------------------------------------------------
# 2. 7-LOBED PALMATE JAPANESE MAPLE LEAVES (Maple_Leaves)
# ---------------------------------------------------------------------------
mesh_l = bpy.data.meshes.new("Maple_Leaves_Mesh")
obj_l = bpy.data.objects.new("Maple_Leaves", mesh_l)
bpy.data.collections["Maple_Leaves"].objects.link(obj_l)

bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

# 7-lobed palmate silhouette in local XY (petiole at (0,0), lobes radiating)
LOBE_ANGLES = [math.radians(a) for a in (-112, -74, -36, 0, 36, 74, 112)]
LOBE_LENS = [0.50, 0.78, 0.92, 1.0, 0.92, 0.78, 0.50]


def add_palmate_leaf(pos, fwd_dir, size, l_rand):
    d = fwd_dir.normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    right = d.cross(up_ref).normalized()
    normal = right.cross(d).normalized()
    if normal.z < 0:
        normal = -normal
        right = -right

    # Slight petiole offset
    base = pos + d * (size * 0.28)
    v_center = bm_l.verts.new(base + normal * (size * 0.04))
    v_center[col_l] = (l_rand, 0.0, 0.0, 1.0)

    ring_verts = []
    ring_uvs = []
    for idx, (ang, llen) in enumerate(zip(LOBE_ANGLES, LOBE_LENS)):
        l_dir = (d * math.cos(ang) + right * math.sin(ang)).normalized()
        side = normal.cross(l_dir).normalized()
        tip_p = base + l_dir * (size * llen) - normal * (size * 0.06 * llen)
        mid_l = base + l_dir * (size * llen * 0.55) - side * (size * 0.11)
        mid_r = base + l_dir * (size * llen * 0.55) + side * (size * 0.11)

        if idx > 0:
            # Deeply incised sinus between lobes
            s_ang = 0.5 * (LOBE_ANGLES[idx - 1] + ang)
            s_dir = (d * math.cos(s_ang) + right * math.sin(s_ang)).normalized()
            v_sin = bm_l.verts.new(base + s_dir * (size * 0.24))
            v_sin[col_l] = (l_rand, 0.3, 0.0, 1.0)
            ring_verts.append(v_sin)
            ring_uvs.append((0.5 + 0.2 * math.sin(s_ang), 0.3))

        for pt, u_off, t_val in [(mid_l, 0.3, 0.6), (tip_p, 0.5, 1.0), (mid_r, 0.7, 0.6)]:
            vv = bm_l.verts.new(pt)
            vv[col_l] = (l_rand, t_val, 0.0, 1.0)
            ring_verts.append(vv)
            ring_uvs.append((u_off, t_val))

    # Close base notch
    v_base_l = bm_l.verts.new(base - right * (size * 0.12) - d * (size * 0.06))
    v_base_r = bm_l.verts.new(base + right * (size * 0.12) - d * (size * 0.06))
    for vv in (v_base_l, v_base_r):
        vv[col_l] = (l_rand, 0.1, 0.0, 1.0)

    all_v = [v_base_l] + ring_verts + [v_base_r]
    all_uv = [(0.4, 0.05)] + ring_uvs + [(0.6, 0.05)]

    for i in range(len(all_v)):
        j = (i + 1) % len(all_v)
        f = bm_l.faces.new((v_center, all_v[i], all_v[j]))
        f.smooth = True
        for loop, uv in zip(f.loops, [(0.5, 0.1), all_uv[i], all_uv[j]]):
            loop[uv_l].uv = uv


leaf_count = 0
for t_pos, t_dir in twig_tips:
    n_cl = rng.randint(14, 20)
    for _ in range(n_cl):
        off = Vector((rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), rng.uniform(-0.05, 0.07)))
        l_dir = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.35, 0.45))).normalized()
        add_palmate_leaf(t_pos + off, l_dir, size=rng.uniform(0.068, 0.110), l_rand=rng.random())
        leaf_count += 1

bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(mesh_l)
bm_l.free()

# ---------------------------------------------------------------------------
# 3. GROUND, SHADERS (Crimson/Scarlet Autumn Acer) & CAMERA
# ---------------------------------------------------------------------------
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

mat_bark = kit.build_organic_mat("Mat_Maple_Bark", (0.07, 0.055, 0.048), (0.15, 0.125, 0.105), rough=0.72, sss=0.0, noise_scale=24.0, bump_str=0.35)
obj_t.data.materials.append(mat_bark)

# Rich crimson-red to burnt-orange Japanese Maple foliage
mat_leaf = kit.build_leaf_shader(
    "Mat_Maple_Leaf",
    col_deep=(0.24, 0.015, 0.012),
    col_fresh=(0.62, 0.075, 0.018),
    sheath_col=(0.45, 0.03, 0.015),
    dry_col=(0.72, 0.22, 0.02),
    vein_scale=14.0,
)
obj_l.data.materials.append(mat_leaf)

kit.setup_lighting_and_camera(cam_loc=(0.25, -3.85, 1.55), target_loc=(0.0, 0.0, 1.05), focus_dist=3.80)

blend_path = os.path.join(REPO_ROOT, "blends", "japanese_maple.blend")
render_path = os.path.join(REPO_ROOT, "renders", "japanese_maple_preview.png")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({leaf_count} palmate leaves).")
