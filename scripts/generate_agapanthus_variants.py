"""
Generate 5 Agapanthus hybrid color variants in Blender 5.x:
  - light_purple
  - dark_purple
  - pink
  - pink_white (bicolor throat/midrib -> white tips)
  - purple_white (bicolor throat/midrib -> white tips)

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_agapanthus_variants.py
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

VARIANTS = {
    "light_purple": {
        "label": "Light Purple",
        "col_base": (0.42, 0.34, 0.80),
        "col_tip": (0.64, 0.56, 0.94),
        "bicolor": False,
    },
    "dark_purple": {
        "label": "Dark Purple",
        "col_base": (0.06, 0.02, 0.20),
        "col_tip": (0.16, 0.06, 0.42),
        "bicolor": False,
    },
    "pink": {
        "label": "Pink",
        "col_base": (0.76, 0.22, 0.42),
        "col_tip": (0.94, 0.54, 0.70),
        "bicolor": False,
    },
    "pink_white": {
        "label": "Pink & White Bicolor",
        "col_base": (0.80, 0.18, 0.40),
        "col_tip": (0.98, 0.96, 0.97),
        "bicolor": True,
    },
    "purple_white": {
        "label": "Purple & White Bicolor",
        "col_base": (0.20, 0.06, 0.48),
        "col_tip": (0.97, 0.96, 0.99),
        "bicolor": True,
    },
}


def build_variant(slug: str, cfg: dict):
    rng = random.Random(606)
    scene = kit.setup_scene(
        collections=("Agapanthus_Foliage", "Agapanthus_Umbels", "Garden_Ground", "Studio_Rig"),
        samples=96,
    )

    # 1. WIDE ARCHING STRAP-LIKE ROSETTE LEAVES
    mesh_l = bpy.data.meshes.new("Agapanthus_Leaves_Mesh")
    obj_l = bpy.data.objects.new("Agapanthus_Leaves", mesh_l)
    bpy.data.collections["Agapanthus_Foliage"].objects.link(obj_l)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    col_l = bm.verts.layers.float_color.new("LeafData")

    crowns = [Vector((0, 0, 0))]
    for i in range(6):
        ang = 2 * math.pi * i / 6 + rng.uniform(-0.2, 0.2)
        crowns.append(Vector((0.08 * math.cos(ang), 0.08 * math.sin(ang), 0)))

    def add_strap(origin, azim, elev_deg, length, width, arch_drop, l_rand):
        dir_xy = Vector((math.cos(azim), math.sin(azim), 0))
        side_xy = Vector((-math.sin(azim), math.cos(azim), 0))
        elev = math.radians(elev_deg)
        n_seg = 14
        pts, tans = [], []
        cur = origin.copy()
        for s in range(n_seg + 1):
            t = s / n_seg
            pitch = elev - arch_drop * (t ** 1.45)
            tan = (dir_xy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
            pts.append(cur.copy())
            tans.append(tan)
            cur = cur + tan * (length / n_seg)
        rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            p, tan = pts[s], tans[s]
            right = tan.cross(Vector((0, 0, 1)))
            right = side_xy if right.length < 1e-4 else right.normalized()
            normal = right.cross(tan).normalized()
            w = width * (1.0 - 0.1 * t if t < 0.75 else max(0.10, 1.0 - ((t - 0.75) / 0.25) ** 1.3))
            hw = w * 0.5
            vl = bm.verts.new(p - right * hw + normal * hw * 0.18)
            vc = bm.verts.new(p)
            vr = bm.verts.new(p + right * hw + normal * hw * 0.18)
            for v in (vl, vc, vr):
                v[col_l] = (l_rand, t, 0.0, 1.0)
            rings.append((vl, vc, vr, t))
        for s in range(n_seg):
            l0, c0, r0, t0 = rings[s]
            l1, c1, r1, t1 = rings[s + 1]
            for a, b, c, d, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
                f = bm.faces.new((a, b, c, d))
                f.smooth = True
                for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                    loop[uv_l].uv = uv

    for c_pos in crowns:
        for k in range(14):
            lt = k / 13.0
            az = k * 2.39996 + rng.uniform(-0.15, 0.15)
            add_strap(c_pos, az, 65.0 - 38.0 * lt, rng.uniform(0.32, 0.48), rng.uniform(0.024, 0.036), rng.uniform(0.65, 1.15), rng.random())

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_l)
    bm.free()

    # 2. TALL SCAPES WITH SPHERICAL UMBELS & UV-MAPPED FUNNEL FLORETS
    mesh_u = bpy.data.meshes.new("Agapanthus_Umbels_Mesh")
    obj_u = bpy.data.objects.new("Agapanthus_Umbels", mesh_u)
    bpy.data.collections["Agapanthus_Umbels"].objects.link(obj_u)
    for mn in ("Mat_Agap_Scape", "Mat_Agap_Petal"):
        obj_u.data.materials.append(bpy.data.materials.new(mn))
    bm_u = bmesh.new()
    uv_u = bm_u.loops.layers.uv.new("UVMap")

    def add_tube(pts, r0, r1, n_r=7, mat_idx=0):
        rings = []
        for i, p in enumerate(pts):
            u = i / max(1, len(pts) - 1)
            tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
            right = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
            fwd = right.cross(tan).normalized()
            rad = r0 * (1 - u) + r1 * u
            rings.append([bm_u.verts.new(p + (right * math.cos(2 * math.pi * k / n_r) + fwd * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(n_r):
                k2 = (k + 1) % n_r
                f = bm_u.faces.new((a[k], a[k2], b[k2], b[k]))
                f.smooth = True
                f.material_index = mat_idx

    def add_funnel_floret(pos, out_dir):
        d = out_dir.normalized()
        right = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fwd = right.cross(d).normalized()
        p_mid = pos + d * 0.017
        p_end = pos + d * 0.030
        n_l = 6
        r0 = [bm_u.verts.new(pos + (right * math.cos(2 * math.pi * k / n_l) + fwd * math.sin(2 * math.pi * k / n_l)) * 0.0024) for k in range(n_l)]
        r1 = [bm_u.verts.new(p_mid + (right * math.cos(2 * math.pi * k / n_l) + fwd * math.sin(2 * math.pi * k / n_l)) * 0.0060) for k in range(n_l)]
        for k in range(n_l):
            k2 = (k + 1) % n_l
            f = bm_u.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            f.smooth = True
            f.material_index = 1
            for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 0.55), (0.0, 0.55)]):
                loop[uv_u].uv = uv
            ang = 2 * math.pi * (k + 0.5) / n_l
            rad_d = (right * math.cos(ang) + fwd * math.sin(ang)).normalized()
            vt = bm_u.verts.new(p_end + rad_d * 0.013)
            f2 = bm_u.faces.new((r1[k], r1[k2], vt))
            f2.smooth = True
            f2.material_index = 1
            for loop, uv in zip(f2.loops, [(0.0, 0.55), (1.0, 0.55), (0.5, 1.0)]):
                loop[uv_u].uv = uv

    for s_i in range(5):
        az = 2 * math.pi * s_i / 5 + rng.uniform(-0.25, 0.25)
        orig = Vector((0.06 * math.cos(az), 0.06 * math.sin(az), 0))
        h = rng.uniform(0.72, 0.92)
        top = orig + Vector((0.08 * math.cos(az), 0.08 * math.sin(az), h))
        pts = [orig.lerp(top, i / 8.0) for i in range(9)]
        add_tube(pts, 0.0075, 0.0052, 8, 0)

        n_fl = 32
        ga = math.pi * (3.0 - math.sqrt(5.0))
        for k in range(n_fl):
            y = 1.0 - (k / float(n_fl - 1)) * 1.45
            r_s = math.sqrt(max(0.0, 1.0 - y * y))
            theta = ga * k
            fdir = Vector((math.cos(theta) * r_s, math.sin(theta) * r_s, y)).normalized()
            ped_end = top + fdir * rng.uniform(0.045, 0.065)
            add_tube([top, ped_end], 0.0014, 0.0010, 4, 0)
            add_funnel_floret(ped_end, fdir)

    bmesh.ops.recalc_face_normals(bm_u, faces=bm_u.faces)
    bm_u.to_mesh(mesh_u)
    bm_u.free()

    # 3. GROUND & SHADERS
    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
    obj_l.data.materials.append(kit.build_leaf_shader("Mat_Agap_Leaf", (0.03, 0.14, 0.02), (0.07, 0.23, 0.03)))
    kit.build_organic_mat("Mat_Agap_Scape", (0.06, 0.18, 0.025), (0.10, 0.24, 0.035), rough=0.38)

    # UV-driven petal shader (solid gradient or crisp bicolor throat -> white tips)
    mat_pet = bpy.data.materials["Mat_Agap_Petal"]
    mat_pet.use_nodes = True
    nt_p = mat_pet.node_tree
    bsdf_p = kit.get_principled(nt_p)
    tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
    sep_p = nt_p.nodes.new("ShaderNodeSeparateXYZ")
    nt_p.links.new(tc_p.outputs["UV"], sep_p.inputs["Vector"])

    ramp_p = nt_p.nodes.new("ShaderNodeValToRGB")
    if cfg["bicolor"]:
        ramp_p.color_ramp.elements[0].position = 0.28
        ramp_p.color_ramp.elements[0].color = (*cfg["col_base"], 1.0)
        ramp_p.color_ramp.elements[1].position = 0.62
        ramp_p.color_ramp.elements[1].color = (*cfg["col_tip"], 1.0)
    else:
        ramp_p.color_ramp.elements[0].position = 0.10
        ramp_p.color_ramp.elements[0].color = (*cfg["col_base"], 1.0)
        ramp_p.color_ramp.elements[1].position = 0.85
        ramp_p.color_ramp.elements[1].color = (*cfg["col_tip"], 1.0)

    nt_p.links.new(sep_p.outputs["Y"], ramp_p.inputs["Fac"])
    nt_p.links.new(ramp_p.outputs["Color"], bsdf_p.inputs["Base Color"])
    kit.set_sock(bsdf_p, "Roughness", 0.30)
    kit.set_sock(bsdf_p, "Subsurface Weight", 0.32)
    kit.set_sock(bsdf_p, "Subsurface Scale", 0.008)

    kit.setup_lighting_and_camera(cam_loc=(0.18, -2.05, 0.92), target_loc=(0.0, 0.0, 0.45), focus_dist=2.00)

    blend_path = os.path.join(REPO_ROOT, "blends", f"agapanthus_{slug}.blend")
    render_path = os.path.join(REPO_ROOT, "renders", f"agapanthus_{slug}_preview.png")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = render_path
    bpy.ops.render.render(write_still=True)
    print(f"Done Agapanthus variant: {slug} -> {blend_path}")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_variant(slug, cfg)
