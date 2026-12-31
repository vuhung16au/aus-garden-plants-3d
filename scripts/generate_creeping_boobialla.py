"""
Generate Creeping Boobialla (Myoporum parvifolium) in Blender 5.x,
save blends/creeping_boobialla.blend, and render renders/creeping_boobialla_preview.png.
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

rng = random.Random(905)
scene = kit.setup_scene(collections=("Boobialla_Stems", "Boobialla_Leaves", "Boobialla_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. PROSTRATE DENSE GROUNDCOVER RUNNERS + FINE BRIGHT-GREEN LEAVES + MASSES OF WHITE STAR FLOWERS
mesh_s = bpy.data.meshes.new("Boobialla_Stems_Mesh")
obj_s = bpy.data.objects.new("Boobialla_Stems", mesh_s)
bpy.data.collections["Boobialla_Stems"].objects.link(obj_s)
bm_s = bmesh.new()

mesh_l = bpy.data.meshes.new("Boobialla_Leaves_Mesh")
obj_l = bpy.data.objects.new("Boobialla_Leaves", mesh_l)
bpy.data.collections["Boobialla_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_f = bpy.data.meshes.new("Boobialla_Flowers_Mesh")
obj_f = bpy.data.objects.new("Boobialla_Flowers", mesh_f)
bpy.data.collections["Boobialla_Flowers"].objects.link(obj_f)
for mn in ("Mat_Boobialla_WhitePetal", "Mat_Boobialla_Center"):
    obj_f.data.materials.append(bpy.data.materials.new(mn))
bm_f = bmesh.new()


def tag_verts(verts, mat_idx):
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f); f.smooth = True; f.material_index = mat_idx


def add_star_flower(fpos):
    for k in range(5):
        ang = 2 * math.pi * k / 5 + rng.uniform(-0.1, 0.1)
        rad = Vector((math.cos(ang), math.sin(ang), 0))
        side = Vector((-math.sin(ang), math.cos(ang), 0))
        vl = bm_f.verts.new(fpos - side * 0.0018)
        vr = bm_f.verts.new(fpos + side * 0.0018)
        vt = bm_f.verts.new(fpos + rad * 0.0085 + Vector((0, 0, 0.0015)))
        f = bm_f.faces.new((vl, vr, vt))
        f.smooth = True
        f.material_index = 0
    ret = bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=0.0020)
    for v in ret["verts"]:
        v.co += fpos + Vector((0, 0, 0.0012))
    tag_verts(ret["verts"], 1)


for r_i in range(28):
    az = 2 * math.pi * r_i / 28 + rng.uniform(-0.2, 0.2)
    slen = rng.uniform(0.32, 0.62)
    n_pts = 12
    pts = []
    for k in range(n_pts):
        u = k / float(n_pts - 1)
        r = 0.03 + slen * u
        a = az + 0.22 * math.sin(u * 4.5 + r_i)
        z = 0.045 * math.exp(-(r * r) / 0.38) + 0.018 + 0.022 * math.sin(u * math.pi)
        pts.append(Vector((r * math.cos(a), r * math.sin(a), z)))

    for k in range(n_pts - 1):
        p0, p1 = pts[k], pts[k + 1]
        d = (p1 - p0).normalized()
        rt = d.cross(Vector((0, 0, 1))).normalized()
        up = rt.cross(d).normalized()
        v0 = [bm_s.verts.new(p0 + (rt * math.cos(2 * math.pi * j / 5) + up * math.sin(2 * math.pi * j / 5)) * 0.0028) for j in range(5)]
        v1 = [bm_s.verts.new(p1 + (rt * math.cos(2 * math.pi * j / 5) + up * math.sin(2 * math.pi * j / 5)) * 0.0020) for j in range(5)]
        for j in range(5):
            j2 = (j + 1) % 5
            f = bm_s.faces.new((v0[j], v0[j2], v1[j2], v1[j])); f.smooth = True

        # Dense cluster of narrow bright-green leaves along every segment
        for lf in range(5):
            lp = p0.lerp(p1, lf / 5.0)
            la = az + rng.uniform(-2.2, 2.2)
            ld = Vector((math.cos(la) * 0.75, math.sin(la) * 0.75, rng.uniform(0.35, 0.85))).normalized()
            side = ld.cross(Vector((0, 0, 1)))
            side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
            ln, wd = rng.uniform(0.022, 0.036), 0.0045
            v_0 = bm_l.verts.new(lp)
            v_1l = bm_l.verts.new(lp + ld * ln * 0.5 - side * wd * 0.5)
            v_1r = bm_l.verts.new(lp + ld * ln * 0.5 + side * wd * 0.5)
            v_2 = bm_l.verts.new(lp + ld * ln)
            lr = rng.random()
            for v in (v_0, v_1l, v_1r, v_2):
                v[col_l] = (lr, 0.5, 0.0, 1.0)
            fl = bm_l.faces.new((v_0, v_1r, v_2, v_1l)); fl.smooth = True
            for loop, uv in zip(fl.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                loop[uv_l].uv = uv

        # Masses of tiny white star flowers!
        if rng.random() < 0.75:
            add_star_flower(p0.lerp(p1, rng.random()) + Vector((rng.uniform(-0.015, 0.015), rng.uniform(-0.015, 0.015), 0.022)))

for b_obj, m_obj in [(bm_s, mesh_s), (bm_l, mesh_l), (bm_f, mesh_f)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_s.data.materials.append(kit.build_organic_mat("Mat_Boobialla_Stem", (0.12, 0.16, 0.06), (0.24, 0.14, 0.10), rough=0.60))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Boobialla_Leaf", (0.04, 0.18, 0.02), (0.11, 0.30, 0.035)))
kit.build_organic_mat("Mat_Boobialla_WhitePetal", (0.94, 0.94, 0.92), (1.0, 1.0, 0.98), rough=0.30, sss=0.35)
kit.build_organic_mat("Mat_Boobialla_Center", (0.85, 0.72, 0.15), (0.95, 0.85, 0.30), rough=0.45)

kit.setup_lighting_and_camera(cam_loc=(0.15, -1.35, 0.65), target_loc=(0.0, 0.0, 0.05), focus_dist=1.45)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "creeping_boobialla.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "creeping_boobialla_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Creeping Boobialla.")
