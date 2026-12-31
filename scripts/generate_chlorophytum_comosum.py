"""
Generate Chlorophytum comosum (Ribbon Plant / Spider Plant) in Blender 5.x,
save blends/chlorophytum_comosum.blend, and render renders/chlorophytum_comosum_preview.png.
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

rng = random.Random(1303)
scene = kit.setup_scene(collections=("Chloro_Leaves", "Chloro_Runners", "Garden_Ground", "Studio_Rig"), samples=96)

mesh_l = bpy.data.meshes.new("Chloro_Leaves_Mesh")
obj_l = bpy.data.objects.new("Chloro_Leaves", mesh_l)
bpy.data.collections["Chloro_Leaves"].objects.link(obj_l)
bm = bmesh.new()
uv_l = bm.loops.layers.uv.new("UVMap")
col_l = bm.verts.layers.float_color.new("LeafData")

mesh_r = bpy.data.meshes.new("Chloro_Runners_Mesh")
obj_r = bpy.data.objects.new("Chloro_Runners", mesh_r)
bpy.data.collections["Chloro_Runners"].objects.link(obj_r)
for mn in ("Mat_Chloro_Stolon", "Mat_Chloro_Flower"):
    obj_r.data.materials.append(bpy.data.materials.new(mn))
bm_r = bmesh.new()


def add_ribbon(orig, azim, elev_deg, length, width, arch_drop, l_rand):
    dxy = Vector((math.cos(azim), math.sin(azim), 0))
    sxy = Vector((-math.sin(azim), math.cos(azim), 0))
    elev = math.radians(elev_deg)
    n_seg = 12
    pts, tans = [], []
    cur = orig.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        pitch = elev - arch_drop * (t ** 1.35)
        tan = (dxy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
        pts.append(cur.copy()); tans.append(tan)
        cur = cur + tan * (length / n_seg)
    rings = []
    for s in range(n_seg + 1):
        t = s / n_seg
        p, tan = pts[s], tans[s]
        rt = tan.cross(Vector((0, 0, 1)))
        rt = sxy if rt.length < 1e-4 else rt.normalized()
        nrm = rt.cross(tan).normalized()
        w = width * (1.0 if t < 0.65 else max(0.05, 1.0 - ((t - 0.65) / 0.35) ** 1.3))
        hw = w * 0.5
        vl = bm.verts.new(p - rt * hw + nrm * hw * 0.16)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + rt * hw + nrm * hw * 0.16)
        for v in (vl, vc, vr):
            v[col_l] = (l_rand, t, 0.0, 1.0)
        rings.append((vl, vc, vr, t))
    for s in range(n_seg):
        l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
        for a, b, c, d_v, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
            f = bm.faces.new((a, b, c, d_v)); f.smooth = True
            for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_l].uv = uv


# Main lush variegated rosette (42 ribbon leaves)
for i in range(42):
    tier = i / 41.0
    az = i * 2.39996 + rng.uniform(-0.15, 0.15)
    add_ribbon(Vector((0, 0, 0.03)), az, 35.0 + 48.0 * tier, rng.uniform(0.22, 0.38) * (1.1 - 0.35 * tier),
               rng.uniform(0.014, 0.022), rng.uniform(0.85, 1.45) * (1.15 - 0.5 * tier), rng.random())

# 7 arching stolons (runners) with baby spiderettes & tiny white star flowers
for s_i in range(7):
    az = 2 * math.pi * s_i / 7 + rng.uniform(-0.2, 0.2)
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = []
    for k in range(10):
        u = k / 9.0
        r = 0.04 + 0.42 * u
        z = 0.05 + 0.22 * math.sin(u * math.pi * 0.92)
        pts.append(Vector((dxy.x * r, dxy.y * r, z)))
    for k in range(9):
        p0, p1 = pts[k], pts[k + 1]
        tan = (p1 - p0).normalized()
        rt = tan.cross(Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        v0 = [bm_r.verts.new(p0 + (rt * math.cos(2 * math.pi * j / 5) + fw * math.sin(2 * math.pi * j / 5)) * 0.0022) for j in range(5)]
        v1 = [bm_r.verts.new(p1 + (rt * math.cos(2 * math.pi * j / 5) + fw * math.sin(2 * math.pi * j / 5)) * 0.0018) for j in range(5)]
        for j in range(5):
            j2 = (j + 1) % 5
            f = bm_r.faces.new((v0[j], v0[j2], v1[j2], v1[j])); f.smooth = True; f.material_index = 0

    # Baby spiderette rosette at runner tip!
    tip = pts[-1]
    for b_k in range(10):
        baz = b_k * 2.4 + rng.uniform(-0.2, 0.2)
        add_ribbon(tip, baz, 45.0 + 30.0 * (b_k / 9.0), rng.uniform(0.08, 0.14), 0.010, 0.9, rng.random())
    # Tiny white star flower on runner
    fp = pts[6] + Vector((0, 0, 0.012))
    for fk in range(5):
        fa = 2 * math.pi * fk / 5
        vl = bm_r.verts.new(fp - Vector((-math.sin(fa), math.cos(fa), 0)) * 0.0015)
        vr = bm_r.verts.new(fp + Vector((-math.sin(fa), math.cos(fa), 0)) * 0.0015)
        vt = bm_r.verts.new(fp + Vector((math.cos(fa), math.sin(fa), 0.2)) * 0.008)
        f = bm_r.faces.new((vl, vr, vt)); f.smooth = True; f.material_index = 1

for b_obj, m_obj in [(bm, mesh_l), (bm_r, mesh_r)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

# Variegated green-edge + creamy-white center ribbon leaf shader!
mat_l = bpy.data.materials.new("Mat_Chloro_Variegated")
mat_l.use_nodes = True
nt = mat_l.node_tree
bsdf = kit.get_principled(nt)
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.22
ramp.color_ramp.elements[0].color = (0.045, 0.22, 0.025, 1.0)
e1 = ramp.color_ramp.elements.new(0.28)
e1.color = (0.88, 0.92, 0.78, 1.0)  # Creamy-white center stripe!
e2 = ramp.color_ramp.elements.new(0.72)
e2.color = (0.88, 0.92, 0.78, 1.0)
ramp.color_ramp.elements[3].position = 0.78
ramp.color_ramp.elements[3].color = (0.045, 0.22, 0.025, 1.0)
nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
kit.set_sock(bsdf, "Roughness", 0.34)
kit.set_sock(bsdf, "Subsurface Weight", 0.22)
obj_l.data.materials.append(mat_l)

kit.build_organic_mat("Mat_Chloro_Stolon", (0.28, 0.42, 0.06), (0.42, 0.55, 0.12), rough=0.40)
kit.build_organic_mat("Mat_Chloro_Flower", (0.94, 0.94, 0.92), (1.0, 1.0, 0.98), rough=0.30, sss=0.30)

kit.setup_lighting_and_camera(cam_loc=(0.16, -1.45, 0.68), target_loc=(0.0, 0.0, 0.18), focus_dist=1.45)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "chlorophytum_comosum.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "chlorophytum_comosum_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Chlorophytum comosum.")
