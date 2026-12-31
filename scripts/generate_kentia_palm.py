"""
Generate Kentia Palm (Howea forsteriana) in Blender 5.x,
save blends/kentia_palm.blend, and render renders/kentia_palm_preview.png.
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

rng = random.Random(303)
scene = kit.setup_scene(collections=("Kentia_Trunk", "Kentia_Fronds", "Garden_Ground", "Studio_Rig"), samples=96)

# ---------------------------------------------------------------------------
# 1. RINGED GREEN-AND-TAN TRUNK (Kentia_Trunk)
# ---------------------------------------------------------------------------
mesh_t = bpy.data.meshes.new("Kentia_Trunk_Mesh")
obj_t = bpy.data.objects.new("Kentia_Trunk", mesh_t)
bpy.data.collections["Kentia_Trunk"].objects.link(obj_t)

bm_t = bmesh.new()
uv_t = bm_t.loops.layers.uv.new("UVMap")

trunk_h = 1.65
n_rings = 48
n_seg = 16
rings = []
crown_center = Vector((0.0, 0.0, trunk_h))

for i in range(n_rings + 1):
    t = i / n_rings
    z = -0.02 + (trunk_h + 0.02) * t
    # Subtle natural lean
    cx = 0.05 * math.sin(t * 2.2)
    cy = -0.03 * math.sin(t * 1.8)
    # Swollen bulbous base + raised leaf-scar rings
    base_r = 0.068 * (1.35 if t < 0.08 else (1.0 - 0.18 * t))
    ring_bump = 0.0045 * max(0.0, math.sin(t * 28.0 * math.pi))
    rad = base_r + ring_bump
    ring = []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        ring.append(bm_t.verts.new(Vector((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, z))))
    rings.append((ring, t))
    if i == n_rings:
        crown_center = Vector((cx, cy, z))

for i in range(n_rings):
    r0, t0 = rings[i]
    r1, t1 = rings[i + 1]
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        f = bm_t.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        f.smooth = True
        for loop, uv in zip(f.loops, [(k / n_seg, t0), ((k + 1) / n_seg, t0), ((k + 1) / n_seg, t1), (k / n_seg, t1)]):
            loop[uv_t].uv = uv

bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
bm_t.to_mesh(mesh_t)
bm_t.free()

# ---------------------------------------------------------------------------
# 2. ARCHING PINNATE FRONDS WITH REDUPLICATE LEAFLETS (Kentia_Fronds)
# ---------------------------------------------------------------------------
mesh_f = bpy.data.meshes.new("Kentia_Fronds_Mesh")
obj_f = bpy.data.objects.new("Kentia_Fronds", mesh_f)
bpy.data.collections["Kentia_Fronds"].objects.link(obj_f)

bm_f = bmesh.new()
uv_f = bm_f.loops.layers.uv.new("UVMap")
col_f = bm_f.verts.layers.float_color.new("LeafData")


def add_rachis(pts, r0=0.012, r1=0.0025):
    n_r = 6
    r_list = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tan.z) > 0.9 else Vector((0.0, 0.0, 1.0))
        right = tan.cross(up_ref).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1.0 - u) + r1 * u
        r_list.append([bm_f.verts.new(p + (right * math.cos(2 * math.pi * k / n_r) + fwd * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(r_list) - 1):
        a, b = r_list[i], r_list[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_f.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True


def add_leaflet(origin, dir_v, length, width, l_rand):
    d = dir_v.normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    right = d.cross(up_ref).normalized()
    normal = right.cross(d).normalized()
    if normal.z < 0:
        normal = -normal
        right = -right

    n_seg = 6
    rings = []
    cur = origin.copy()
    step = length / n_seg
    for s in range(n_seg + 1):
        t = s / n_seg
        # Graceful weeping droop of Howea forsteriana leaflets
        tan = (d + Vector((0, 0, -0.95 * (t ** 1.5)))).normalized()
        w = width * math.sin(math.pi * (0.12 + 0.85 * t))
        hw = w * 0.5
        # Reduplicate (inverted-V roof) fold!
        fold = -hw * 0.32
        vl = bm_f.verts.new(cur - right * hw + normal * fold)
        vc = bm_f.verts.new(cur)
        vr = bm_f.verts.new(cur + right * hw + normal * fold)
        for v in (vl, vc, vr):
            v[col_f] = (l_rand, t, 0.0, 1.0)
        rings.append((vl, vc, vr, t))
        cur = cur + tan * step

    for s in range(n_seg):
        l0, c0, r0, t0 = rings[s]
        l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d_v, u0, u1 in [(l0, c0, c1, l1, 0.0, 0.5), (c0, r0, r1, c1, 0.5, 1.0)]:
            f = bm_f.faces.new((a, b, c, d_v))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_f].uv = uv


n_fronds = 13
for f_idx in range(n_fronds):
    tier = f_idx / max(1, n_fronds - 1)  # 0 = lower arching, 1 = upper upright
    azim = f_idx * 2.39996 + rng.uniform(-0.15, 0.15)
    elev_deg = 32.0 + 42.0 * tier + rng.uniform(-4.0, 4.0)
    frond_len = rng.uniform(1.65, 2.25)
    arch_drop = rng.uniform(0.85, 1.35) * (1.2 - 0.5 * tier)

    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    elev = math.radians(elev_deg)
    n_rpts = 20
    pts = []
    cur = crown_center.copy() + Vector((0, 0, -0.04 * (1.0 - tier)))
    for s in range(n_rpts + 1):
        t = s / n_rpts
        pitch = elev - arch_drop * (t ** 1.3)
        tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy())
        cur = cur + tan * (frond_len / n_rpts)
    add_rachis(pts)

    # Pinnae (leaflets) along upper 72% of rachis
    n_pairs = 24
    for p_i in range(n_pairs):
        u_p = 0.28 + 0.70 * (p_i / max(1, n_pairs - 1))
        idx_f = u_p * n_rpts
        i0 = min(n_rpts - 1, int(idx_f))
        pos_p = pts[i0].lerp(pts[i0 + 1], idx_f - i0)
        tan_p = (pts[i0 + 1] - pts[i0]).normalized()
        right_p = tan_p.cross(Vector((0, 0, 1))).normalized() if abs(tan_p.z) < 0.95 else side_xy
        # Leaflet length peaks in middle of frond
        l_len = 0.44 * math.sin(math.pi * (0.15 + 0.80 * (p_i / n_pairs)))
        l_wid = 0.028
        for s_sign in (-1.0, 1.0):
            l_dir = (right_p * s_sign * 0.88 + tan_p * 0.42 + Vector((0, 0, 0.10))).normalized()
            add_leaflet(pos_p, l_dir, l_len, l_wid, rng.random())

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

# ---------------------------------------------------------------------------
# 3. GROUND, RINGED TRUNK SHADER & CAMERA
# ---------------------------------------------------------------------------
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

# Ringed green & tan trunk shader
mat_trunk = bpy.data.materials.new("Mat_Kentia_Trunk")
mat_trunk.use_nodes = True
nt_t = mat_trunk.node_tree
bsdf_t = kit.get_principled(nt_t)
tc_t = nt_t.nodes.new("ShaderNodeTexCoord")
wave_t = nt_t.nodes.new("ShaderNodeTexWave")
wave_t.wave_type = 'BANDS'
wave_t.bands_direction = 'Y'
wave_t.inputs["Scale"].default_value = 14.0
wave_t.inputs["Distortion"].default_value = 3.2
wave_t.inputs["Detail"].default_value = 4.0
nt_t.links.new(tc_t.outputs["UV"], wave_t.inputs["Vector"])
ramp_t = nt_t.nodes.new("ShaderNodeValToRGB")
ramp_t.color_ramp.elements[0].position = 0.22
ramp_t.color_ramp.elements[0].color = (0.045, 0.105, 0.022, 1.0)  # Weathered green internodes
ramp_t.color_ramp.elements[1].position = 0.78
ramp_t.color_ramp.elements[1].color = (0.28, 0.23, 0.16, 1.0)     # Tan leaf-scar rings
nt_t.links.new(wave_t.outputs["Fac"], ramp_t.inputs["Fac"])
nt_t.links.new(ramp_t.outputs["Color"], bsdf_t.inputs["Base Color"])
kit.set_sock(bsdf_t, "Roughness", 0.62)
bmp_t = nt_t.nodes.new("ShaderNodeBump")
bmp_t.inputs["Strength"].default_value = 0.35
nt_t.links.new(wave_t.outputs["Fac"], bmp_t.inputs["Height"])
nt_t.links.new(bmp_t.outputs["Normal"], bsdf_t.inputs["Normal"])
obj_t.data.materials.append(mat_trunk)

mat_frond = kit.build_leaf_shader("Mat_Kentia_Frond", col_deep=(0.022, 0.095, 0.015), col_fresh=(0.055, 0.175, 0.022), sheath_col=(0.05, 0.14, 0.02), vein_scale=18.0)
obj_f.data.materials.append(mat_frond)

kit.setup_lighting_and_camera(cam_loc=(0.35, -5.60, 2.25), target_loc=(0.0, 0.0, 1.65), focus_dist=5.55)

blend_path = os.path.join(REPO_ROOT, "blends", "kentia_palm.blend")
render_path = os.path.join(REPO_ROOT, "renders", "kentia_palm_preview.png")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({n_fronds} fronds).")
