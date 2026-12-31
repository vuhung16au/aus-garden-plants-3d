"""
Generate Australian Bird's Nest Fern (Asplenium australasicum) in Blender 5.x,
save blends/birds_nest_fern.blend, and render renders/birds_nest_fern_preview.png.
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

rng = random.Random(404)
scene = kit.setup_scene(collections=("Fern_Nest_Core", "Fern_Fronds", "Garden_Ground", "Studio_Rig"), samples=96)

# ---------------------------------------------------------------------------
# 1. SCALY FIBROUS NEST CORE (Fern_Nest_Core)
# ---------------------------------------------------------------------------
mesh_c = bpy.data.meshes.new("Fern_Nest_Core_Mesh")
obj_c = bpy.data.objects.new("Fern_Nest_Core", mesh_c)
bpy.data.collections["Fern_Nest_Core"].objects.link(obj_c)
bm_c = bmesh.new()
ret = bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.14)
for v in ret["verts"]:
    v.co.z = v.co.z * 0.65 + 0.04
    v.co.x += rng.uniform(-0.01, 0.01)
    v.co.y += rng.uniform(-0.01, 0.01)
for f in bm_c.faces:
    f.smooth = True
bm_c.to_mesh(mesh_c)
bm_c.free()

# ---------------------------------------------------------------------------
# 2. FUNNEL ROSETTE OF WAVY-MARGINED STRAP FRONDS (Fern_Fronds)
# ---------------------------------------------------------------------------
mesh_f = bpy.data.meshes.new("Fern_Fronds_Mesh")
obj_f = bpy.data.objects.new("Fern_Fronds", mesh_f)
bpy.data.collections["Fern_Fronds"].objects.link(obj_f)

bm_f = bmesh.new()
uv_f = bm_f.loops.layers.uv.new("UVMap")
col_f = bm_f.verts.layers.float_color.new("LeafData")

N_SEG = 26


def add_fern_frond(origin, azim, elev_deg, length, max_w, arch_drop, wave_phase, f_rand):
    """
    Broad, glossy strap frond with acutely keeled central midrib and wavy/undulating margins.
    5 verts across (far_L, mid_L, center_keel, mid_R, far_R) so the margin waves smoothly!
    """
    dir_xy = Vector((math.cos(azim), math.sin(azim), 0.0))
    side_xy = Vector((-math.sin(azim), math.cos(azim), 0.0))
    elev = math.radians(elev_deg)
    step = length / N_SEG

    pts, tans = [], []
    cur = origin.copy()
    for s in range(N_SEG + 1):
        t = s / N_SEG
        pitch = elev - arch_drop * (t ** 1.45)
        tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy())
        tans.append(tan)
        cur = cur + tan * step

    rings = []
    for s in range(N_SEG + 1):
        t = s / N_SEG
        p, tan = pts[s], tans[s]
        right = tan.cross(Vector((0, 0, 1)))
        right = side_xy if right.length < 1e-4 else right.normalized()
        normal = right.cross(tan).normalized()

        # Broadly obovate strap profile
        if t < 0.10:
            w = max_w * (0.18 + 0.35 * (t / 0.10))
        elif t < 0.78:
            w = max_w * (0.53 + 0.47 * math.sin(math.pi * ((t - 0.10) / 0.68) * 0.75))
        else:
            u = (t - 0.78) / 0.22
            w = max_w * 0.72 * max(0.02, 1.0 - (u ** 1.25))

        hw = w * 0.5
        # Prominent V-keel + undulating wavy margins!
        keel_lift = hw * 0.24
        wave_l = 0.014 * math.sin(t * 22.0 + wave_phase) * math.sin(t * math.pi)
        wave_r = 0.014 * math.sin(t * 22.0 + wave_phase + 1.4) * math.sin(t * math.pi)

        p_fl = p - right * hw + normal * (keel_lift + wave_l)
        p_ml = p - right * (hw * 0.48) + normal * (keel_lift * 0.45 + wave_l * 0.3)
        p_c = p
        p_mr = p + right * (hw * 0.48) + normal * (keel_lift * 0.45 + wave_r * 0.3)
        p_fr = p + right * hw + normal * (keel_lift + wave_r)

        verts = [bm_f.verts.new(pt) for pt in (p_fl, p_ml, p_c, p_mr, p_fr)]
        for v in verts:
            v[col_f] = (f_rand, t, 0.0, 1.0)
        rings.append((verts, t))

    u_coords = [0.0, 0.25, 0.5, 0.75, 1.0]
    for s in range(N_SEG):
        r0, t0 = rings[s]
        r1, t1 = rings[s + 1]
        for k in range(4):
            f = bm_f.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u_coords[k], t0), (u_coords[k + 1], t0), (u_coords[k + 1], t1), (u_coords[k], t1)]):
                loop[uv_f].uv = uv


n_fronds = 30
for i in range(n_fronds):
    tier = i / max(1, n_fronds - 1)  # 0 = outer spreading, 1 = inner upright shuttlecock
    azim = i * 2.39996 + rng.uniform(-0.14, 0.14)
    elev_deg = 32.0 + 44.0 * tier + rng.uniform(-4.0, 4.0)
    length = rng.uniform(0.62, 0.92) * (1.05 - 0.30 * tier)
    max_w = rng.uniform(0.10, 0.145) * (1.05 - 0.22 * tier)
    arch_drop = rng.uniform(0.45, 0.85) * (1.15 - 0.55 * tier)
    orig = Vector((math.cos(azim) * 0.06 * (1.0 - tier), math.sin(azim) * 0.06 * (1.0 - tier), 0.06))
    add_fern_frond(orig, azim, elev_deg, length, max_w, arch_drop, rng.uniform(0, 6.28), rng.random())

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

# ---------------------------------------------------------------------------
# 3. GROUND, DARK-MIDRIB FERN FROND SHADER & CAMERA
# ---------------------------------------------------------------------------
kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

mat_core = kit.build_organic_mat("Mat_Fern_Core", (0.04, 0.025, 0.015), (0.09, 0.055, 0.03), rough=0.92, sss=0.0, noise_scale=35.0, bump_str=0.55)
obj_c.data.materials.append(mat_core)

# Custom Asplenium shader: vibrant glossy lime-emerald + dark purplish-black central midrib (U ~ 0.5)
mat_frond = bpy.data.materials.new("Mat_Fern_Frond")
mat_frond.use_nodes = True
nt = mat_frond.node_tree
nodes, links = nt.nodes, nt.links
bsdf = kit.get_principled(nt)

tc = nodes.new("ShaderNodeTexCoord")
sep_uv = nodes.new("ShaderNodeSeparateXYZ")
links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

attr = nodes.new("ShaderNodeAttribute")
attr.attribute_name = "LeafData"
sep_a = nodes.new("ShaderNodeSeparateColor")
links.new(attr.outputs["Color"], sep_a.inputs["Color"])

mix_g = nodes.new("ShaderNodeMix")
mix_g.data_type = 'RGBA'
mix_g.inputs["A"].default_value = (0.065, 0.240, 0.024, 1.0)
mix_g.inputs["B"].default_value = (0.145, 0.360, 0.038, 1.0)
links.new(sep_a.outputs["Red"], mix_g.inputs["Factor"])

# Dark purplish-black midrib mask around U = 0.5
ramp_mid = nodes.new("ShaderNodeValToRGB")
ramp_mid.color_ramp.elements[0].position = 0.455
ramp_mid.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
e_mid = ramp_mid.color_ramp.elements.new(0.50)
e_mid.color = (1.0, 1.0, 1.0, 1.0)
ramp_mid.color_ramp.elements[2].position = 0.545
ramp_mid.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
links.new(sep_uv.outputs["X"], ramp_mid.inputs["Fac"])

mix_mid = nodes.new("ShaderNodeMix")
mix_mid.data_type = 'RGBA'
mix_mid.inputs["B"].default_value = (0.028, 0.015, 0.012, 1.0)  # Dark purplish-black keel
links.new(ramp_mid.outputs["Color"], mix_mid.inputs["Factor"])
links.new(mix_g.outputs["Result"], mix_mid.inputs["A"])
links.new(mix_mid.outputs["Result"], bsdf.inputs["Base Color"])

kit.set_sock(bsdf, "Roughness", 0.24)
kit.set_sock(bsdf, "Coat Weight", 0.32)
kit.set_sock(bsdf, "Coat Roughness", 0.16)
kit.set_sock(bsdf, "Subsurface Weight", 0.24)
kit.set_sock(bsdf, "Subsurface Scale", 0.008)

wave = nodes.new("ShaderNodeTexWave")
wave.wave_type = 'BANDS'
wave.bands_direction = 'DIAGONAL'
wave.inputs["Scale"].default_value = 32.0
links.new(tc.outputs["UV"], wave.inputs["Vector"])
bmp = nodes.new("ShaderNodeBump")
bmp.inputs["Strength"].default_value = 0.12
bmp.inputs["Distance"].default_value = 0.001
links.new(wave.outputs["Fac"], bmp.inputs["Height"])
links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

obj_f.data.materials.append(mat_frond)

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.75, 0.92), target_loc=(0.0, 0.0, 0.28), focus_dist=1.80)

blend_path = os.path.join(REPO_ROOT, "blends", "birds_nest_fern.blend")
render_path = os.path.join(REPO_ROOT, "renders", "birds_nest_fern_preview.png")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
scene.render.filepath = render_path
bpy.ops.render.render(write_still=True)
print(f"Saved {blend_path} and rendered {render_path} ({n_fronds} fronds).")
