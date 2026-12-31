"""
Generate Nandina domestica (Sacred Bamboo / Heavenly Bamboo) in Blender 5.x,
save blends/nandina_domestica.blend, and render renders/nandina_domestica_preview.png.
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

rng = random.Random(608)
scene = kit.setup_scene(collections=("Nandina_Canes", "Nandina_Foliage", "Nandina_Berries", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. UPRIGHT BAMBOO-LIKE CANES + COMPOUND PINNATE FOLIAGE
mesh_c = bpy.data.meshes.new("Nandina_Canes_Mesh")
obj_c = bpy.data.objects.new("Nandina_Canes", mesh_c)
bpy.data.collections["Nandina_Canes"].objects.link(obj_c)
bm_c = bmesh.new()

mesh_l = bpy.data.meshes.new("Nandina_Leaves_Mesh")
obj_l = bpy.data.objects.new("Nandina_Leaves", mesh_l)
bpy.data.collections["Nandina_Foliage"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_b = bpy.data.meshes.new("Nandina_Berries_Mesh")
obj_b = bpy.data.objects.new("Nandina_Berries", mesh_b)
bpy.data.collections["Nandina_Berries"].objects.link(obj_b)
bm_b = bmesh.new()


def add_tube(bm_target, pts, r0, r1, n_r=6):
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        right = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fwd = right.cross(tan).normalized()
        rad = r0 * (1 - u) + r1 * u
        rings.append([bm_target.verts.new(p + (right * math.cos(2 * math.pi * k / n_r) + fwd * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_target.faces.new((a[k], a[k2], b[k2], b[k])); f.smooth = True


def add_leaflet(origin, dir_v, length, width, red_factor):
    d = dir_v.normalized()
    right = d.cross(Vector((0, 0, 1)))
    right = Vector((1, 0, 0)) if right.length < 1e-4 else right.normalized()
    up = right.cross(d).normalized()
    p1 = origin + d * (length * 0.45) + up * (length * 0.04)
    p2 = origin + d * length - up * (length * 0.08)
    v0 = bm_l.verts.new(origin)
    v1l = bm_l.verts.new(p1 - right * (width * 0.5))
    v1r = bm_l.verts.new(p1 + right * (width * 0.5))
    v2 = bm_l.verts.new(p2)
    for v in (v0, v1l, v1r, v2):
        v[col_l] = (red_factor, 0.5, 0.0, 1.0)
    f = bm_l.faces.new((v0, v1r, v2, v1l)); f.smooth = True
    for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
        loop[uv_l].uv = uv


for c_i in range(14):
    az = 2 * math.pi * c_i / 14 + rng.uniform(-0.25, 0.25)
    r0 = rng.uniform(0.01, 0.11)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), -0.01))
    h = rng.uniform(0.55, 0.92)
    lean = rng.uniform(0.06, 0.22)
    pts = [orig + Vector((lean * math.cos(az) * (i / 8.0) ** 1.3, lean * math.sin(az) * (i / 8.0) ** 1.3, h * i / 8.0)) for i in range(9)]
    add_tube(bm_c, pts, 0.008, 0.0035, 7)

    # Bi-pinnate compound fronds from upper 55% of each cane
    for f_i in range(rng.randint(5, 8)):
        fu = 0.45 + 0.52 * (f_i / 7.0)
        i0 = min(7, int(fu * 8))
        fo = pts[i0].lerp(pts[i0 + 1], fu * 8 - i0)
        fa = az + f_i * 2.4 + rng.uniform(-0.3, 0.3)
        fdir = Vector((math.cos(fa) * 0.85, math.sin(fa) * 0.85, rng.uniform(0.15, 0.45))).normalized()
        flen = rng.uniform(0.18, 0.28)
        red_f = rng.uniform(0.6, 1.0) if fu > 0.78 else rng.uniform(0.0, 0.55)
        f_pts = [fo + fdir * (flen * k / 4.0) + Vector((0, 0, -0.03 * (k / 4.0) ** 2)) for k in range(5)]
        add_tube(bm_c, f_pts, 0.0018, 0.0008, 4)

        # Pinnae pairs along rachis
        for p_k in range(1, 5):
            po = f_pts[p_k]
            rt = fdir.cross(Vector((0, 0, 1))).normalized()
            for s_s in (-1.0, 1.0):
                pdir = (rt * s_s * 0.78 + fdir * 0.55).normalized()
                for lf in range(3):
                    lo = po + pdir * (0.025 * lf)
                    add_leaflet(lo, (pdir + rt * rng.uniform(-0.3, 0.3)).normalized(), rng.uniform(0.045, 0.068), rng.uniform(0.014, 0.020), red_f)
            add_leaflet(f_pts[-1], fdir, 0.060, 0.018, red_f)

    # Terminal scarlet berry panicle on tallest canes
    if h > 0.75 and rng.random() < 0.65:
        top = pts[-1]
        for b_k in range(24):
            bp = top + Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0.02, 0.14)))
            add_tube(bm_c, [top, bp], 0.001, 0.0006, 4)
            ret = bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=rng.uniform(0.004, 0.0055))
            for v in ret["verts"]:
                v.co += bp

for b_obj, mesh_obj in [(bm_c, mesh_c), (bm_l, mesh_l), (bm_b, mesh_b)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    for f in b_obj.faces:
        f.smooth = True
    b_obj.to_mesh(mesh_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_c.data.materials.append(kit.build_organic_mat("Mat_Nandina_Cane", (0.18, 0.14, 0.09), (0.30, 0.22, 0.14), rough=0.65))
# Green -> crimson-burgundy foliage
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Nandina_Leaf", (0.045, 0.165, 0.022), (0.48, 0.045, 0.035), sheath_col=(0.25, 0.04, 0.03)))
obj_b.data.materials.append(kit.build_organic_mat("Mat_Nandina_Berry", (0.65, 0.02, 0.015), (0.88, 0.05, 0.025), rough=0.16, coat=0.65, sss=0.2))

kit.setup_lighting_and_camera(cam_loc=(0.18, -1.85, 0.85), target_loc=(0.0, 0.0, 0.42), focus_dist=1.80)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "nandina_domestica.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "nandina_domestica_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Nandina domestica.")
