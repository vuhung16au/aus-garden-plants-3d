"""
Generate Carpobrotus glaucescens (Pigface) in Blender 5.x,
save blends/carpobrotus_glaucescens.blend, and render renders/carpobrotus_glaucescens_preview.png.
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

rng = random.Random(607)
scene = kit.setup_scene(collections=("Pigface_Stems", "Pigface_Leaves", "Pigface_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. PROSTRATE TRAILING STEMS & 3-ANGLED SUCCULENT LEAVES
mesh_l = bpy.data.meshes.new("Pigface_Leaves_Mesh")
obj_l = bpy.data.objects.new("Pigface_Leaves", mesh_l)
bpy.data.collections["Pigface_Leaves"].objects.link(obj_l)
for mn in ("Mat_Pigface_Stem", "Mat_Pigface_Leaf"):
    obj_l.data.materials.append(bpy.data.materials.new(mn))

bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")


def add_succulent_leaf(base_pos, dir_v, length, radius, l_rand):
    """3-angled (triangular cross-section) fleshy Carpobrotus leaf."""
    d = dir_v.normalized()
    right = d.cross(Vector((0, 0, 1)))
    right = Vector((1, 0, 0)) if right.length < 1e-4 else right.normalized()
    up = right.cross(d).normalized()
    n_seg = 6
    rings = []
    cur = base_pos.copy()
    for s in range(n_seg):
        t = s / float(n_seg)
        tan = (d + Vector((0, 0, 0.28 * (1 - t)))).normalized()
        r = radius * math.sin(math.pi * (0.25 + 0.72 * t))
        # Triangular cross-section: top-left, top-right, bottom-keel
        v0 = bm.verts.new(cur - right * r + up * (r * 0.55))
        v1 = bm.verts.new(cur + right * r + up * (r * 0.55))
        v2 = bm.verts.new(cur - up * (r * 0.95))
        for v in (v0, v1, v2):
            v[col_l] = (l_rand, t, 1.0 if t > 0.78 else 0.0, 1.0)
        rings.append((v0, v1, v2, t))
        cur = cur + tan * (length / n_seg)
    v_tip = bm.verts.new(cur)
    v_tip[col_l] = (l_rand, 1.0, 1.0, 1.0)
    for s in range(n_seg - 1):
        a0, a1, a2, t0 = rings[s]; b0, b1, b2, t1 = rings[s + 1]
        for q in [(a0, a1, b1, b0), (a1, a2, b2, b1), (a2, a0, b0, b2)]:
            f = bm.faces.new(q); f.smooth = True; f.material_index = 1
    la0, la1, la2, _ = rings[-1]
    for tri in [(la0, la1, v_tip), (la1, la2, v_tip), (la2, la0, v_tip)]:
        f = bm.faces.new(tri); f.smooth = True; f.material_index = 1


flower_sites = []
for r_i in range(18):
    az = 2 * math.pi * r_i / 18 + rng.uniform(-0.2, 0.2)
    slen = rng.uniform(0.32, 0.58)
    n_nodes = rng.randint(7, 11)
    pts = []
    for k in range(n_nodes):
        u = k / float(n_nodes - 1)
        r = 0.05 + slen * u
        a = az + 0.25 * math.sin(u * 4.0 + r_i)
        z = 0.045 * math.exp(-(r * r) / 0.38) + 0.025 + 0.02 * math.sin(u * math.pi)
        pts.append(Vector((r * math.cos(a), r * math.sin(a), z)))

    # Stem segments
    for k in range(n_nodes - 1):
        p0, p1 = pts[k], pts[k + 1]
        d = (p1 - p0).normalized()
        rt = d.cross(Vector((0, 0, 1))).normalized()
        up = rt.cross(d).normalized()
        v0 = [bm.verts.new(p0 + (rt * math.cos(2 * math.pi * j / 5) + up * math.sin(2 * math.pi * j / 5)) * 0.0055) for j in range(5)]
        v1 = [bm.verts.new(p1 + (rt * math.cos(2 * math.pi * j / 5) + up * math.sin(2 * math.pi * j / 5)) * 0.0045) for j in range(5)]
        for j in range(5):
            j2 = (j + 1) % 5
            f = bm.faces.new((v0[j], v0[j2], v1[j2], v1[j])); f.smooth = True; f.material_index = 0

    # Opposite pairs of 3-angled succulent leaves along stem
    for k in range(1, n_nodes):
        p = pts[k]
        tan = (pts[k] - pts[k - 1]).normalized()
        rt = tan.cross(Vector((0, 0, 1))).normalized()
        for s_sign in (-1.0, 1.0):
            ld = (rt * s_sign * 0.65 + tan * 0.45 + Vector((0, 0, 0.55))).normalized()
            add_succulent_leaf(p, ld, rng.uniform(0.055, 0.085), rng.uniform(0.007, 0.010), rng.random())
    if rng.random() < 0.72:
        flower_sites.append(pts[-1] + Vector((0, 0, 0.03)))
    if n_nodes > 6 and rng.random() < 0.45:
        flower_sites.append(pts[n_nodes // 2] + Vector((0, 0, 0.04)))

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh_l)
bm.free()

# 2. BRIGHT MAGENTA-PINK DAISY-LIKE PIGFACE FLOWERS
mesh_f = bpy.data.meshes.new("Pigface_Flowers_Mesh")
obj_f = bpy.data.objects.new("Pigface_Flowers", mesh_f)
bpy.data.collections["Pigface_Flowers"].objects.link(obj_f)
for mn in ("Mat_Pigface_Petal", "Mat_Pigface_Center"):
    obj_f.data.materials.append(bpy.data.materials.new(mn))
bm_f = bmesh.new()


def tag_verts(verts, mat_idx):
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f); f.smooth = True; f.material_index = mat_idx


for fpos in flower_sites:
    sc = rng.uniform(0.85, 1.2)
    # 2 rings of narrow magenta-pink ray petals (~36 petals total)
    for ring_i, (n_p, elev_z) in enumerate([(22, 0.003), (18, 0.008)]):
        for k in range(n_p):
            ang = 2 * math.pi * k / n_p + ring_i * 0.15
            rad = Vector((math.cos(ang), math.sin(ang), 0))
            side = Vector((-math.sin(ang), math.cos(ang), 0))
            plen = (0.026 if ring_i == 0 else 0.020) * sc
            vl0, vr0 = bm_f.verts.new(fpos - side * 0.0012 * sc), bm_f.verts.new(fpos + side * 0.0012 * sc)
            vl1 = bm_f.verts.new(fpos + rad * (plen * 0.6) + Vector((0, 0, elev_z)) - side * 0.0018 * sc)
            vr1 = bm_f.verts.new(fpos + rad * (plen * 0.6) + Vector((0, 0, elev_z)) + side * 0.0018 * sc)
            vt = bm_f.verts.new(fpos + rad * plen + Vector((0, 0, elev_z * 1.4)))
            f1 = bm_f.faces.new((vl0, vr0, vr1, vl1)); f1.smooth = True; f1.material_index = 0
            f2 = bm_f.faces.new((vl1, vr1, vt)); f2.smooth = True; f2.material_index = 0
    # Golden-yellow stamen center
    ret = bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=0.008 * sc)
    for v in ret["verts"]:
        v.co.z *= 0.45
        v.co += fpos + Vector((0, 0, 0.004 * sc))
    tag_verts(ret["verts"], 1)

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
bm_f.to_mesh(mesh_f)
bm_f.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
kit.build_organic_mat("Mat_Pigface_Stem", (0.18, 0.22, 0.08), (0.32, 0.14, 0.10), rough=0.50)
obj_l.data.materials[1] = kit.build_leaf_shader("Mat_Pigface_Leaf", (0.04, 0.18, 0.07), (0.09, 0.28, 0.12), dry_col=(0.45, 0.08, 0.12))
kit.build_organic_mat("Mat_Pigface_Petal", (0.68, 0.04, 0.36), (0.92, 0.12, 0.56), rough=0.30, sss=0.28)
kit.build_organic_mat("Mat_Pigface_Center", (0.88, 0.65, 0.03), (0.98, 0.82, 0.10), rough=0.42, sss=0.18)

kit.setup_lighting_and_camera(cam_loc=(0.15, -1.45, 0.72), target_loc=(0.0, 0.0, 0.06), focus_dist=1.55)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "carpobrotus_glaucescens.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "carpobrotus_glaucescens_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Carpobrotus glaucescens.")
