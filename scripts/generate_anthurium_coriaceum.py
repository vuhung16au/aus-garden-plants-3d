"""
Generate Anthurium coriaceum (Paddle Leaf Anthurium) in Blender 5.x,
save blends/anthurium_coriaceum.blend, and render renders/anthurium_coriaceum_preview.png.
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

rng = random.Random(1302)
scene = kit.setup_scene(collections=("Anthurium_Petioles", "Anthurium_Blades", "Anthurium_Spadix", "Garden_Ground", "Studio_Rig"), samples=96)

mesh_p = bpy.data.meshes.new("Anthurium_Petioles_Mesh")
obj_p = bpy.data.objects.new("Anthurium_Petioles", mesh_p)
bpy.data.collections["Anthurium_Petioles"].objects.link(obj_p)
bm_p = bmesh.new()

mesh_l = bpy.data.meshes.new("Anthurium_Blades_Mesh")
obj_l = bpy.data.objects.new("Anthurium_Blades", mesh_l)
bpy.data.collections["Anthurium_Blades"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_sp = bpy.data.meshes.new("Anthurium_Spadix_Mesh")
obj_sp = bpy.data.objects.new("Anthurium_Spadix", mesh_sp)
bpy.data.collections["Anthurium_Spadix"].objects.link(obj_sp)
bm_sp = bmesh.new()


def add_tube(bm_t, pts, r0, r1, n_r=7):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_t.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_t.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True


def add_coriaceous_paddle(attach_pos, out_dir, length, width, l_rand):
    """Thick, leathery, upright-to-arching lanceolate paddle leaf."""
    d = (out_dir * 0.60 + Vector((0, 0, 0.72))).normalized()
    rt = d.cross(Vector((0, 0, 1)))
    rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
    nrm = rt.cross(d).normalized()
    n_seg = 14
    rings = []
    cur = attach_pos.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        tan = (d + Vector((0, 0, -0.58 * (t ** 1.35)))).normalized()
        # Oblanceolate paddle shape (widest at t ~ 0.60)
        w = width * math.sin(math.pi * (0.08 + 0.88 * (t ** 0.85)))
        hw = w * 0.5
        cup = hw * 0.14
        vl = bm_l.verts.new(cur - rt * hw + nrm * cup)
        vc = bm_l.verts.new(cur)
        vr = bm_l.verts.new(cur + rt * hw + nrm * cup)
        for v in (vl, vc, vr):
            v[col_l] = (l_rand, t, 0.0, 1.0)
        rings.append((vl, vc, vr, t))
        cur = cur + tan * (length / n_seg)
    for s in range(n_seg):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d_v, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
            f = bm_l.faces.new((a, b, c, d_v)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_l].uv = uv


for i in range(18):
    az = i * 2.39996 + rng.uniform(-0.15, 0.15)
    tier = i / 17.0
    orig = Vector((0.03 * math.cos(az), 0.03 * math.sin(az), 0.0))
    plen = rng.uniform(0.22, 0.38) * (0.85 + 0.25 * tier)
    sp = rng.uniform(0.10, 0.24) * (1.1 - 0.5 * tier)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (sp * (k / 5.0) ** 1.2) + Vector((0, 0, plen * k / 5.0)) for k in range(6)]
    add_tube(bm_p, pts, 0.009, 0.006, 7)
    add_coriaceous_paddle(pts[-1], dxy, rng.uniform(0.38, 0.56), rng.uniform(0.10, 0.145), rng.random())

# 3 slender upright spadix flower stalks
for s_i in range(3):
    az = 2 * math.pi * s_i / 3 + 0.4
    orig = Vector((0.02 * math.cos(az), 0.02 * math.sin(az), 0))
    h = rng.uniform(0.55, 0.72)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (0.10 * k / 6.0) + Vector((0, 0, h * k / 6.0)) for k in range(7)]
    add_tube(bm_p, pts, 0.0045, 0.003, 6)
    # Cylindrical spadix at top
    top = pts[-1]
    sp_pts = [top + (dxy * 0.2 + Vector((0, 0, 1))).normalized() * (0.11 * k / 5.0) for k in range(6)]
    add_tube(bm_sp, sp_pts, 0.006, 0.004, 7)

for b_obj, m_obj in [(bm_p, mesh_p), (bm_l, mesh_l), (bm_sp, mesh_sp)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_p.data.materials.append(kit.build_organic_mat("Mat_Anthurium_Petiole", (0.04, 0.14, 0.02), (0.08, 0.20, 0.03), rough=0.34))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Anthurium_Leaf", (0.018, 0.095, 0.015), (0.042, 0.165, 0.022), vein_scale=18.0))
obj_sp.data.materials.append(kit.build_organic_mat("Mat_Anthurium_Spadix", (0.18, 0.12, 0.16), (0.32, 0.24, 0.18), rough=0.45))

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.75, 0.88), target_loc=(0.0, 0.0, 0.42), focus_dist=1.72)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "anthurium_coriaceum.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "anthurium_coriaceum_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Anthurium coriaceum.")
