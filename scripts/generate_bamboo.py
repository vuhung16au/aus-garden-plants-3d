"""
Generate Slender Weaver's Bamboo (Bambusa textilis 'Gracilis') in Blender 5.x,
save blends/bamboo.blend, and render renders/bamboo_preview.png.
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

rng = random.Random(1001)
scene = kit.setup_scene(collections=("Bamboo_Culms", "Bamboo_Leaves", "Garden_Ground", "Studio_Rig"), samples=96)

# 1. CLUMPING SEGMENTED BAMBOO CULMS WITH RAISED NODES & FINE LATERAL TWIGS
mesh_c = bpy.data.meshes.new("Bamboo_Culms_Mesh")
obj_c = bpy.data.objects.new("Bamboo_Culms", mesh_c)
bpy.data.collections["Bamboo_Culms"].objects.link(obj_c)
bm_c = bmesh.new()

leaf_sites = []


def add_culm(orig, lean_dir, height, r_base, n_nodes=14):
    n_r = 10
    rings = []
    pts = []
    for i in range(n_nodes + 1):
        t = i / float(n_nodes)
        p = orig + lean_dir * (0.28 * (t ** 1.6)) + Vector((0, 0, height * t))
        pts.append(p)
        rad = r_base * (1.0 - 0.55 * t)
        # Subtle raised node collar
        if 0 < i < n_nodes:
            for off_z, r_mul in [(-0.004, 1.0), (0.0, 1.14), (0.004, 1.0)]:
                pz = p + Vector((0, 0, off_z))
                rings.append([bm_c.verts.new(pz + Vector((math.cos(2 * math.pi * k / n_r), math.sin(2 * math.pi * k / n_r), 0)) * (rad * r_mul)) for k in range(n_r)])
        else:
            rings.append([bm_c.verts.new(p + Vector((math.cos(2 * math.pi * k / n_r), math.sin(2 * math.pi * k / n_r), 0)) * rad) for k in range(n_r)])

        # Fine lateral branch clusters from upper 55% of nodes
        if t > 0.42:
            n_br = rng.randint(2, 4)
            for b_i in range(n_br):
                ba = rng.uniform(0, 6.28)
                blen = rng.uniform(0.22, 0.42) * (1.15 - 0.4 * t)
                bd = Vector((math.cos(ba) * 0.72, math.sin(ba) * 0.72, rng.uniform(0.35, 0.72))).normalized()
                bpts = [p + bd * (blen * s / 3.0) + Vector((0, 0, -0.04 * (s / 3.0) ** 2)) for s in range(4)]
                b_rings = []
                for s, bp in enumerate(bpts):
                    br = 0.0022 * (1.0 - 0.5 * s / 3.0)
                    rt = bd.cross(Vector((0, 0, 1))).normalized()
                    up = rt.cross(bd).normalized()
                    b_rings.append([bm_c.verts.new(bp + (rt * math.cos(2 * math.pi * k / 4) + up * math.sin(2 * math.pi * k / 4)) * br) for k in range(4)])
                for s in range(3):
                    for k in range(4):
                        k2 = (k + 1) % 4
                        f = bm_c.faces.new((b_rings[s][k], b_rings[s][k2], b_rings[s + 1][k2], b_rings[s + 1][k]))
                        f.smooth = True
                leaf_sites.append((bpts[2], bd))
                leaf_sites.append((bpts[3], bd))

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_r):
            k2 = (k + 1) % n_r
            f = bm_c.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True


for c_i in range(11):
    az = 2 * math.pi * c_i / 11 + rng.uniform(-0.2, 0.2)
    r0 = rng.uniform(0.02, 0.14)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), -0.01))
    lean = Vector((math.cos(az), math.sin(az), 0.0))
    add_culm(orig, lean, rng.uniform(2.2, 2.9), rng.uniform(0.018, 0.026))

bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
bm_c.to_mesh(mesh_c)
bm_c.free()

# 2. FEATHERY LANCEOLATE BAMBOO LEAVES
mesh_l = bpy.data.meshes.new("Bamboo_Leaves_Mesh")
obj_l = bpy.data.objects.new("Bamboo_Leaves", mesh_l)
bpy.data.collections["Bamboo_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

for pos, bdir in leaf_sites:
    for k in range(6):
        la = rng.uniform(0, 6.28)
        ld = (bdir * 0.45 + Vector((math.cos(la) * 0.75, math.sin(la) * 0.75, rng.uniform(-0.35, 0.25)))).normalized()
        side = ld.cross(Vector((0, 0, 1)))
        side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
        ln, wd = rng.uniform(0.08, 0.13), rng.uniform(0.012, 0.018)
        v0 = bm_l.verts.new(pos)
        v1l = bm_l.verts.new(pos + ld * (ln * 0.42) - side * (wd * 0.5))
        v1r = bm_l.verts.new(pos + ld * (ln * 0.42) + side * (wd * 0.5))
        v2 = bm_l.verts.new(pos + ld * ln - Vector((0, 0, 0.015)))
        lr = rng.random()
        for v in (v0, v1l, v1r, v2):
            v[col_l] = (lr, 0.5, 0.0, 1.0)
        f = bm_l.faces.new((v0, v1r, v2, v1l))
        f.smooth = True
        for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
            loop[uv_l].uv = uv

bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(mesh_l)
bm_l.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_c.data.materials.append(kit.build_organic_mat("Mat_Bamboo_Culm", (0.14, 0.26, 0.04), (0.28, 0.36, 0.08), rough=0.36))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Bamboo_Leaf", (0.04, 0.17, 0.02), (0.11, 0.30, 0.035)))

kit.setup_lighting_and_camera(cam_loc=(0.25, -4.40, 1.75), target_loc=(0.0, 0.0, 1.35), focus_dist=4.35)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "bamboo.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "bamboo_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Bamboo.")
