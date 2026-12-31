"""
Generate Alocasia / Elephant's Ears (Alocasia macrorrhizos) in Blender 5.x,
save blends/alocasia.blend, and render renders/alocasia_preview.png.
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

rng = random.Random(1003)
scene = kit.setup_scene(collections=("Alocasia_Petioles", "Alocasia_Blades", "Garden_Ground", "Studio_Rig"), samples=96)

mesh_p = bpy.data.meshes.new("Alocasia_Petioles_Mesh")
obj_p = bpy.data.objects.new("Alocasia_Petioles", mesh_p)
bpy.data.collections["Alocasia_Petioles"].objects.link(obj_p)
bm_p = bmesh.new()

mesh_l = bpy.data.meshes.new("Alocasia_Blades_Mesh")
obj_l = bpy.data.objects.new("Alocasia_Blades", mesh_l)
bpy.data.collections["Alocasia_Blades"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")


def add_petiole(pts, r0, r1):
    n_r = 8
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_p.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_p.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True


def add_elephant_ear_blade(attach_pos, out_dir, length, width, l_rand):
    """Large sagittate / cordate (arrow/heart-shaped) Elephant's Ear leaf."""
    d = Vector((out_dir.x, out_dir.y, -0.32)).normalized()
    rt = d.cross(Vector((0, 0, 1))).normalized()
    nrm = rt.cross(d).normalized()
    if nrm.z < 0:
        nrm = -nrm; rt = -rt

    # Smooth 28-point sagittate / cordate silhouette with subtle undulating margin
    v_c = bm_l.verts.new(attach_pos + nrm * 0.008)
    v_c[col_l] = (l_rand, 0.5, 0.0, 1.0)

    n_per = 28
    p_verts = []
    for i in range(n_per):
        th = 2.0 * math.pi * i / n_per
        # Parametric cordate/sagittate leaf curve (sin/cos heart + elongated tip)
        x_lat = math.sin(th) * (1.0 - 0.25 * math.cos(th))
        if math.cos(th) >= 0:
            y_fwd = 0.85 * (math.cos(th) ** 0.75)
        else:
            # Deeply notched basal lobes
            y_fwd = 0.28 * math.cos(th) * (1.0 - 0.65 * (math.cos(th) ** 2))
        wave_z = 0.012 * math.sin(th * 7.0)
        arch_z = -0.045 * max(0.0, y_fwd) + 0.03 * max(0.0, -y_fwd)
        pt = attach_pos + d * (length * y_fwd) + rt * (width * 0.52 * x_lat) + nrm * (arch_z + wave_z)
        uv = (0.5 + 0.5 * x_lat, max(0.0, min(1.0, (y_fwd + 0.3) / 1.15)))
        vv = bm_l.verts.new(pt)
        vv[col_l] = (l_rand, uv[1], 0.0, 1.0)
        p_verts.append((vv, uv))

    for i in range(len(p_verts)):
        j = (i + 1) % len(p_verts)
        f = bm_l.faces.new((v_c, p_verts[i][0], p_verts[j][0]))
        f.smooth = True
        for loop, uv in zip(f.loops, [(0.5, 0.35), p_verts[i][1], p_verts[j][1]]):
            loop[uv_l].uv = uv


for i in range(11):
    az = i * 2.39996 + rng.uniform(-0.18, 0.18)
    tier = i / 10.0
    orig = Vector((0.04 * math.cos(az), 0.04 * math.sin(az), -0.01))
    h = rng.uniform(0.55, 0.95) * (0.8 + 0.3 * tier)
    spread = rng.uniform(0.22, 0.42) * (1.1 - 0.4 * tier)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (spread * (k / 6.0) ** 1.25) + Vector((0, 0, h * (k / 6.0) ** 0.85)) for k in range(7)]
    add_petiole(pts, 0.022, 0.010)
    add_elephant_ear_blade(pts[-1], dxy, rng.uniform(0.36, 0.54), rng.uniform(0.28, 0.42), rng.random())

for b_obj, m_obj in [(bm_p, mesh_p), (bm_l, mesh_l)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_p.data.materials.append(kit.build_organic_mat("Mat_Alocasia_Petiole", (0.06, 0.18, 0.02), (0.12, 0.28, 0.04), rough=0.32))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Alocasia_Leaf", (0.025, 0.135, 0.020), (0.065, 0.240, 0.030), vein_scale=12.0))

kit.setup_lighting_and_camera(cam_loc=(0.20, -2.05, 0.95), target_loc=(0.0, 0.0, 0.48), focus_dist=2.00)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "alocasia.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "alocasia_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Alocasia.")
