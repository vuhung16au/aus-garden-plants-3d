"""
Generate Heliconia psittacorum x marginata 'Nickeriensis' in Blender 5.x,
save blends/heliconia_nickeriensis.blend, and render renders/heliconia_nickeriensis_preview.png.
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

rng = random.Random(1301)
scene = kit.setup_scene(collections=("Heliconia_Stems", "Heliconia_Leaves", "Heliconia_Bracts", "Garden_Ground", "Studio_Rig"), samples=96)

mesh_s = bpy.data.meshes.new("Heliconia_Stems_Mesh")
obj_s = bpy.data.objects.new("Heliconia_Stems", mesh_s)
bpy.data.collections["Heliconia_Stems"].objects.link(obj_s)
bm_s = bmesh.new()

mesh_l = bpy.data.meshes.new("Heliconia_Leaves_Mesh")
obj_l = bpy.data.objects.new("Heliconia_Leaves", mesh_l)
bpy.data.collections["Heliconia_Leaves"].objects.link(obj_l)
bm_l = bmesh.new()
uv_l = bm_l.loops.layers.uv.new("UVMap")
col_l = bm_l.verts.layers.float_color.new("LeafData")

mesh_b = bpy.data.meshes.new("Heliconia_Bracts_Mesh")
obj_b = bpy.data.objects.new("Heliconia_Bracts", mesh_b)
bpy.data.collections["Heliconia_Bracts"].objects.link(obj_b)
bm_b = bmesh.new()
uv_b = bm_b.loops.layers.uv.new("UVMap")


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


def add_heliconia_leaf(attach_pos, out_dir, length, width, l_rand):
    d = (out_dir * 0.72 + Vector((0, 0, 0.58))).normalized()
    rt = d.cross(Vector((0, 0, 1)))
    rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
    nrm = rt.cross(d).normalized()
    n_seg = 12
    rings = []
    cur = attach_pos.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        tan = (d + Vector((0, 0, -0.62 * (t ** 1.4)))).normalized()
        w = width * math.sin(math.pi * (0.10 + 0.88 * t))
        hw = w * 0.5
        vl = bm_l.verts.new(cur - rt * hw + nrm * hw * 0.16)
        vc = bm_l.verts.new(cur)
        vr = bm_l.verts.new(cur + rt * hw + nrm * hw * 0.16)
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


def add_boat_bract(base_pos, br_dir, length=0.14):
    d = br_dir.normalized()
    rt = d.cross(Vector((0, 0, 1)))
    rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
    up = rt.cross(d).normalized()
    p1 = base_pos + d * (length * 0.35)
    p2 = base_pos + d * length
    v0 = bm_b.verts.new(base_pos)
    v1l = bm_b.verts.new(p1 - rt * 0.014 - up * 0.010)
    v1r = bm_b.verts.new(p1 + rt * 0.014 - up * 0.010)
    v1tl = bm_b.verts.new(p1 - rt * 0.006 + up * 0.016)
    v1tr = bm_b.verts.new(p1 + rt * 0.006 + up * 0.016)
    v2 = bm_b.verts.new(p2)
    tris = [
        (v0, v1l, v1tl, (0.0, 0.0), (0.4, 0.3), (0.4, 0.4)),
        (v0, v1tr, v1r, (0.0, 0.0), (0.4, 0.4), (0.4, 0.3)),
        (v1l, v2, v1tl, (0.4, 0.3), (1.0, 1.0), (0.4, 0.4)),
        (v1tr, v2, v1r, (0.4, 0.4), (1.0, 1.0), (0.4, 0.3)),
        (v0, v1r, v1l, (0.0, 0.0), (0.4, 0.3), (0.4, 0.3)),
        (v1l, v1r, v2, (0.4, 0.3), (0.4, 0.3), (1.0, 1.0)),
    ]
    for a, b, c, uva, uvb, uvc in tris:
        f = bm_b.faces.new((a, b, c)); f.smooth = True
        for loop, uv in zip(f.loops, [uva, uvb, uvc]):
            loop[uv_b].uv = uv


# 14 upright clumping pseudostems with paddle leaves
for i in range(14):
    az = i * 2.39996 + rng.uniform(-0.2, 0.2)
    r0 = rng.uniform(0.02, 0.14)
    orig = Vector((r0 * math.cos(az), r0 * math.sin(az), -0.01))
    h = rng.uniform(0.55, 0.95)
    sp = rng.uniform(0.08, 0.22)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (sp * (k / 6.0) ** 1.2) + Vector((0, 0, h * k / 6.0)) for k in range(7)]
    add_tube(bm_s, pts, 0.011, 0.006, 7)
    add_heliconia_leaf(pts[-1], dxy, rng.uniform(0.36, 0.56), rng.uniform(0.09, 0.14), rng.random())

# 7 flowering stalks with zigzag fiery red-orange/yellow Nickeriensis bracts
for s_i in range(7):
    az = 2 * math.pi * s_i / 7 + rng.uniform(-0.2, 0.2)
    orig = Vector((0.05 * math.cos(az), 0.05 * math.sin(az), 0))
    h = rng.uniform(0.95, 1.32)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = [orig + dxy * (0.14 * (k / 8.0) ** 1.15) + Vector((0, 0, h * k / 8.0)) for k in range(9)]
    add_tube(bm_s, pts, 0.008, 0.0045, 7)
    # 4-5 alternating boat bracts along top 24cm
    top = pts[-1]
    rt = dxy.cross(Vector((0, 0, 1))).normalized()
    for b_k in range(5):
        bp = top - Vector((0, 0, 0.22 * (1.0 - b_k / 4.0)))
        side_s = 1.0 if b_k % 2 == 0 else -1.0
        bdir = (dxy * 0.5 + rt * side_s * 0.65 + Vector((0, 0, 0.55))).normalized()
        add_boat_bract(bp, bdir, length=0.14 * (1.0 - 0.12 * b_k))

for b_obj, m_obj in [(bm_s, mesh_s), (bm_l, mesh_l), (bm_b, mesh_b)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
obj_s.data.materials.append(kit.build_organic_mat("Mat_Heliconia_Stem", (0.05, 0.18, 0.02), (0.10, 0.28, 0.04), rough=0.38))
obj_l.data.materials.append(kit.build_leaf_shader("Mat_Heliconia_Leaf", (0.03, 0.15, 0.02), (0.07, 0.25, 0.03)))

# Fiery red-orange -> golden-yellow Nickeriensis bract gradient
mat_b = bpy.data.materials.new("Mat_Heliconia_Bract")
mat_b.use_nodes = True
nt = mat_b.node_tree
bsdf = kit.get_principled(nt)
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.25
ramp.color_ramp.elements[0].color = (0.88, 0.06, 0.01, 1.0)  # Fiery red-orange base
ramp.color_ramp.elements[1].position = 0.85
ramp.color_ramp.elements[1].color = (0.98, 0.72, 0.02, 1.0)  # Golden-yellow tip
nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
kit.set_sock(bsdf, "Roughness", 0.24)
kit.set_sock(bsdf, "Coat Weight", 0.35)
kit.set_sock(bsdf, "Subsurface Weight", 0.22)
obj_b.data.materials.append(mat_b)

kit.setup_lighting_and_camera(cam_loc=(0.22, -2.55, 1.25), target_loc=(0.0, 0.0, 0.65), focus_dist=2.50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "heliconia_nickeriensis.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "heliconia_nickeriensis_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Heliconia Nickeriensis.")
