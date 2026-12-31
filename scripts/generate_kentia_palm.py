"""
Generate realistic Kentia Palm (Howea forsteriana) in 3 sizes (small, medium, big)
plus default kentia_palm.blend:
  - small:  Multi-stemmed young clump (~1.2m), lush broad drooping leaflets
  - medium: Multi-stemmed patio/garden clump (~1.9m)
  - big:    Mature single-trunked garden palm (~3.4m) with weathered tan-grey ringed trunk

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_kentia_palm.py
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
    "kentia_palm_small": {
        "stems": 5, "trunk_h": (0.18, 0.35), "r_base": 0.022, "fronds_per_stem": 4,
        "frond_len": (0.75, 1.05), "leaflet_len": 0.28, "leaflet_wid": 0.036, "pairs": 16,
        "weathered_trunk": False,
        "cam_loc": (0.20, -1.95, 0.85), "target_loc": (0.0, 0.0, 0.55), "focus": 1.90,
    },
    "kentia_palm_medium": {
        "stems": 4, "trunk_h": (0.45, 0.78), "r_base": 0.032, "fronds_per_stem": 5,
        "frond_len": (1.15, 1.55), "leaflet_len": 0.38, "leaflet_wid": 0.042, "pairs": 20,
        "weathered_trunk": False,
        "cam_loc": (0.25, -3.10, 1.25), "target_loc": (0.0, 0.0, 0.90), "focus": 3.05,
    },
    "kentia_palm_big": {
        "stems": 1, "trunk_h": (1.85, 1.85), "r_base": 0.095, "fronds_per_stem": 18,
        "frond_len": (1.65, 2.25), "leaflet_len": 0.52, "leaflet_wid": 0.048, "pairs": 26,
        "weathered_trunk": True,
        "cam_loc": (0.35, -5.20, 2.15), "target_loc": (0.0, 0.0, 1.65), "focus": 5.15,
    },
}


def build_kentia(slug: str, cfg: dict, also_save_default: bool = False):
    rng = random.Random(303 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("Kentia_Trunk", "Kentia_Fronds", "Garden_Ground", "Studio_Rig"), samples=96)

    mesh_t = bpy.data.meshes.new("Kentia_Trunk_Mesh")
    obj_t = bpy.data.objects.new("Kentia_Trunk", mesh_t)
    bpy.data.collections["Kentia_Trunk"].objects.link(obj_t)
    bm_t = bmesh.new()
    uv_t = bm_t.loops.layers.uv.new("UVMap")

    mesh_f = bpy.data.meshes.new("Kentia_Fronds_Mesh")
    obj_f = bpy.data.objects.new("Kentia_Fronds", mesh_f)
    bpy.data.collections["Kentia_Fronds"].objects.link(obj_f)
    bm_f = bmesh.new()
    uv_f = bm_f.loops.layers.uv.new("UVMap")
    col_f = bm_f.verts.layers.float_color.new("LeafData")

    def add_rachis(pts, r0=0.012, r1=0.0025):
        n_r = 6
        r_list = []
        for i, p in enumerate(pts):
            u = i / max(1, len(pts) - 1)
            tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
            rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
            fw = rt.cross(tan).normalized()
            rad = r0 * (1.0 - u) + r1 * u
            r_list.append([bm_f.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
        for i in range(len(r_list) - 1):
            a, b = r_list[i], r_list[i + 1]
            for k in range(n_r):
                k2 = (k + 1) % n_r
                f = bm_f.faces.new((a[k], a[k2], b[k2], b[k]))
                f.smooth = True

    def add_leaflet(origin, dir_v, length, width, l_rand):
        d = dir_v.normalized()
        up_ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        rt = d.cross(up_ref).normalized()
        nrm = rt.cross(d).normalized()
        if nrm.z < 0:
            nrm = -nrm; rt = -rt
        n_seg = 6
        rings = []
        cur = origin.copy()
        for s in range(n_seg + 1):
            t = s / n_seg
            tan = (d + Vector((0, 0, -1.05 * (t ** 1.45)))).normalized()
            w = width * math.sin(math.pi * (0.12 + 0.85 * t))
            hw = w * 0.5
            fold = -hw * 0.30
            vl = bm_f.verts.new(cur - rt * hw + nrm * fold)
            vc = bm_f.verts.new(cur)
            vr = bm_f.verts.new(cur + rt * hw + nrm * fold)
            for v in (vl, vc, vr):
                v[col_f] = (l_rand, t, 0.0, 1.0)
            rings.append((vl, vc, vr, t))
            cur = cur + tan * (length / n_seg)
        for s in range(n_seg):
            l0, c0, r0, t0 = rings[s]; l1, c1, r1, t1 = rings[s + 1]
            for a, b, c, d_v, u0, u1 in [(l0, c0, c1, l1, 0, 0.5), (c0, r0, r1, c1, 0.5, 1)]:
                f = bm_f.faces.new((a, b, c, d_v)); f.smooth = True
                for loop, uv in zip(f.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                    loop[uv_f].uv = uv

    for st_i in range(cfg["stems"]):
        st_az = 2 * math.pi * st_i / max(1, cfg["stems"]) + rng.uniform(-0.2, 0.2)
        st_r = 0.0 if cfg["stems"] == 1 else rng.uniform(0.03, 0.08)
        ox, oy = st_r * math.cos(st_az), st_r * math.sin(st_az)
        th = rng.uniform(*cfg["trunk_h"])
        n_rings = 38
        n_seg = 14
        rings = []
        crown_c = Vector((ox, oy, th))
        for i in range(n_rings + 1):
            t = i / n_rings
            z = -0.02 + (th + 0.02) * t
            lean_x = ox + (0.04 * math.sin(t * 2.0) if cfg["stems"] == 1 else 0.08 * math.cos(st_az) * t)
            lean_y = oy + (-0.02 * math.sin(t * 1.8) if cfg["stems"] == 1 else 0.08 * math.sin(st_az) * t)
            base_r = cfg["r_base"] * (1.38 if t < 0.08 else (1.0 - 0.28 * t))
            ring_b = 0.0028 * max(0.0, math.sin(t * 28.0 * math.pi)) if cfg["weathered_trunk"] else 0.0
            rad = base_r + ring_b
            rings.append(([bm_t.verts.new(Vector((lean_x + math.cos(2 * math.pi * k / n_seg) * rad,
                                                   lean_y + math.sin(2 * math.pi * k / n_seg) * rad, z))) for k in range(n_seg)], t))
            if i == n_rings:
                crown_c = Vector((lean_x, lean_y, z))
        for i in range(n_rings):
            r0, t0 = rings[i]; r1, t1 = rings[i + 1]
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                f = bm_t.faces.new((r0[k], r0[k2], r1[k2], r1[k])); f.smooth = True
                for loop, uv in zip(f.loops, [(k / n_seg, t0), ((k + 1) / n_seg, t0), ((k + 1) / n_seg, t1), (k / n_seg, t1)]):
                    loop[uv_t].uv = uv

        # Fronds radiating from crown_c
        nf = cfg["fronds_per_stem"]
        for f_i in range(nf):
            tier = f_i / max(1, nf - 1)
            az = st_az + f_i * 2.39996 + rng.uniform(-0.2, 0.2)
            elev = math.radians(38.0 + 42.0 * tier + rng.uniform(-4, 4))
            flen = rng.uniform(*cfg["frond_len"])
            arch = rng.uniform(0.75, 1.25) * (1.15 - 0.5 * tier)
            dxy = Vector((math.cos(az), math.sin(az), 0))
            sxy = Vector((-math.sin(az), math.cos(az), 0))
            n_rpts = 18
            pts = []
            cur = crown_c + Vector((0, 0, -0.02 * (1 - tier)))
            for s in range(n_rpts + 1):
                t = s / n_rpts
                pitch = elev - arch * (t ** 1.3)
                tan = (dxy * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))).normalized()
                pts.append(cur.copy())
                cur = cur + tan * (flen / n_rpts)
            add_rachis(pts, r0=cfg["r_base"] * 0.22, r1=0.0022)

            np = cfg["pairs"]
            for p_i in range(np):
                up = 0.24 + 0.74 * (p_i / max(1, np - 1))
                idx_f = up * n_rpts
                i0 = min(n_rpts - 1, int(idx_f))
                pos_p = pts[i0].lerp(pts[i0 + 1], idx_f - i0)
                tan_p = (pts[i0 + 1] - pts[i0]).normalized()
                rt_p = tan_p.cross(Vector((0, 0, 1))).normalized() if abs(tan_p.z) < 0.95 else sxy
                ll = cfg["leaflet_len"] * math.sin(math.pi * (0.18 + 0.78 * (p_i / np)))
                for ss in (-1.0, 1.0):
                    ld = (rt_p * ss * 0.85 + tan_p * 0.45 + Vector((0, 0, 0.14))).normalized()
                    add_leaflet(pos_p, ld, ll, cfg["leaflet_wid"], rng.random())

    for b_obj, m_obj in [(bm_t, mesh_t), (bm_f, mesh_f)]:
        bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
        b_obj.to_mesh(m_obj)
        b_obj.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

    if cfg["weathered_trunk"]:
        # Realistic weathered tan-grey-olive ringed trunk (NOT candy-striped!)
        mat_t = bpy.data.materials.new("Mat_Kentia_Trunk")
        mat_t.use_nodes = True
        nt = mat_t.node_tree
        bsdf = kit.get_principled(nt)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'Y'
        wv.inputs["Scale"].default_value = 18.0
        wv.inputs["Distortion"].default_value = 2.8
        wv.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.14, 0.13, 0.09, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (0.28, 0.24, 0.18, 1.0)
        nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        kit.set_sock(bsdf, "Roughness", 0.76)
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.40
        nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        obj_t.data.materials.append(mat_t)
    else:
        obj_t.data.materials.append(kit.build_organic_mat("Mat_Kentia_Stem", (0.04, 0.14, 0.02), (0.09, 0.22, 0.04), rough=0.45))

    obj_f.data.materials.append(kit.build_leaf_shader("Mat_Kentia_Frond", (0.020, 0.105, 0.015), (0.055, 0.195, 0.022), sheath_col=(0.04, 0.14, 0.02)))

    kit.setup_lighting_and_camera(cam_loc=cfg["cam_loc"], target_loc=cfg["target_loc"], focus_dist=cfg["focus"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    if also_save_default:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "kentia_palm.blend"))
        scene.render.filepath = os.path.join(REPO_ROOT, "renders", "kentia_palm_preview.png")
        bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_kentia(slug, cfg, also_save_default=(slug == "kentia_palm_big"))
