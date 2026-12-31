"""
Generate 3 popular NSW Bird of Paradise (Strelitzia) variants in Blender 5.x:
  1. strelitzia_nicolai      - Giant White Bird of Paradise (dark spathe, white/blue crest, tall trunks)
  2. strelitzia_juncea       - Rush-leafed Bird of Paradise (leafless cylindrical rush stems, orange/blue)
  3. strelitzia_mandela_gold - Mandela's Gold (paddle leaves, golden-yellow/royal-blue flowers)

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_strelitzia_variants.py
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
    "strelitzia_nicolai": {
        "has_blades": True,
        "stem_count": 14,
        "height_min": 1.35, "height_max": 2.15,
        "leaf_len": (0.65, 0.95), "leaf_wid": (0.22, 0.32),
        "spathe_col_a": (0.04, 0.02, 0.05), "spathe_col_b": (0.14, 0.06, 0.14),
        "crest_col_a": (0.92, 0.92, 0.90), "crest_col_b": (0.99, 0.99, 0.97),
        "blue_col_a": (0.35, 0.45, 0.78), "blue_col_b": (0.55, 0.65, 0.92),
        "cam_loc": (0.25, -3.50, 1.55), "target_loc": (0.0, 0.0, 1.05), "focus": 3.45,
    },
    "strelitzia_juncea": {
        "has_blades": False,
        "stem_count": 26,
        "height_min": 0.65, "height_max": 1.10,
        "leaf_len": (0.0, 0.0), "leaf_wid": (0.0, 0.0),
        "spathe_col_a": (0.08, 0.20, 0.05), "spathe_col_b": (0.42, 0.08, 0.08),
        "crest_col_a": (0.95, 0.28, 0.01), "crest_col_b": (1.0, 0.48, 0.02),
        "blue_col_a": (0.03, 0.06, 0.65), "blue_col_b": (0.08, 0.15, 0.88),
        "cam_loc": (0.18, -2.05, 0.95), "target_loc": (0.0, 0.0, 0.48), "focus": 2.00,
    },
    "strelitzia_mandela_gold": {
        "has_blades": True,
        "stem_count": 18,
        "height_min": 0.48, "height_max": 0.80,
        "leaf_len": (0.32, 0.48), "leaf_wid": (0.10, 0.15),
        "spathe_col_a": (0.08, 0.20, 0.05), "spathe_col_b": (0.35, 0.12, 0.06),
        "crest_col_a": (0.95, 0.68, 0.01), "crest_col_b": (1.0, 0.85, 0.05),
        "blue_col_a": (0.03, 0.06, 0.65), "blue_col_b": (0.08, 0.15, 0.88),
        "cam_loc": (0.20, -2.25, 1.05), "target_loc": (0.0, 0.0, 0.52), "focus": 2.20,
    },
}


def build_strelitzia(slug: str, cfg: dict):
    rng = random.Random(1100 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("Strelitzia_Petioles", "Strelitzia_Leaves", "Strelitzia_Blooms", "Garden_Ground", "Studio_Rig"), samples=96)

    mesh_p = bpy.data.meshes.new("Strelitzia_Petioles_Mesh")
    obj_p = bpy.data.objects.new("Strelitzia_Petioles", mesh_p)
    bpy.data.collections["Strelitzia_Petioles"].objects.link(obj_p)
    bm_p = bmesh.new()

    mesh_l = bpy.data.meshes.new("Strelitzia_Leaves_Mesh")
    obj_l = bpy.data.objects.new("Strelitzia_Leaves", mesh_l)
    bpy.data.collections["Strelitzia_Leaves"].objects.link(obj_l)
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    col_l = bm_l.verts.layers.float_color.new("LeafData")

    mesh_b = bpy.data.meshes.new("Strelitzia_Blooms_Mesh")
    obj_b = bpy.data.objects.new("Strelitzia_Blooms", mesh_b)
    bpy.data.collections["Strelitzia_Blooms"].objects.link(obj_b)
    for mn in ("Mat_Strelitzia_Spathe", "Mat_Strelitzia_Crest", "Mat_Strelitzia_Blue"):
        obj_b.data.materials.append(bpy.data.materials.new(mn))
    bm_b = bmesh.new()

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
                f = bm_t.faces.new((a[k], a[k2], b[k2], b[k]))
                f.smooth = True

    def add_paddle(attach_pos, out_dir, length, width, l_rand):
        d = (out_dir * 0.75 + Vector((0, 0, 0.55))).normalized()
        rt = d.cross(Vector((0, 0, 1)))
        rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
        nrm = rt.cross(d).normalized()
        n_seg = 10
        rings = []
        cur = attach_pos.copy()
        for s in range(n_seg + 1):
            t = s / n_seg
            tan = (d + Vector((0, 0, -0.55 * (t ** 1.4)))).normalized()
            w = width * math.sin(math.pi * (0.12 + 0.85 * t))
            hw = w * 0.5
            vl = bm_l.verts.new(cur - rt * hw + nrm * hw * 0.14)
            vc = bm_l.verts.new(cur)
            vr = bm_l.verts.new(cur + rt * hw + nrm * hw * 0.14)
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

    def add_bloom(pos, out_dir, scale=1.0):
        d = Vector((out_dir.x, out_dir.y, 0.08)).normalized()
        rt = d.cross(Vector((0, 0, 1))).normalized()
        up = Vector((0, 0, 1))
        sp_len = 0.16 * scale
        p0, p1, p2 = pos, pos + d * (sp_len * 0.4), pos + d * sp_len + up * (0.015 * scale)
        v0 = bm_b.verts.new(p0)
        v1l = bm_b.verts.new(p1 - rt * 0.016 * scale - up * 0.012 * scale)
        v1r = bm_b.verts.new(p1 + rt * 0.016 * scale - up * 0.012 * scale)
        v1tl = bm_b.verts.new(p1 - rt * 0.008 * scale + up * 0.016 * scale)
        v1tr = bm_b.verts.new(p1 + rt * 0.008 * scale + up * 0.016 * scale)
        v2 = bm_b.verts.new(p2)
        for tri in [(v0, v1l, v1tl), (v0, v1tr, v1r), (v1l, v2, v1tl), (v1tr, v2, v1r), (v0, v1r, v1l), (v1l, v1r, v2)]:
            f = bm_b.faces.new(tri); f.smooth = True; f.material_index = 0
        for k in range(4):
            u = 0.25 + 0.18 * k
            base = pos + d * (sp_len * u) + up * (0.012 * scale)
            crest_d = (up * 0.85 + d * (0.25 + 0.12 * k)).normalized()
            tip = base + crest_d * rng.uniform(0.065, 0.095) * scale
            f = bm_b.faces.new((bm_b.verts.new(base - rt * 0.005 * scale), bm_b.verts.new(base + rt * 0.005 * scale), bm_b.verts.new(tip)))
            f.smooth = True; f.material_index = 1
        b_base = pos + d * (sp_len * 0.42) + up * (0.014 * scale)
        b_tip = b_base + (up * 0.55 + d * 0.82).normalized() * (0.068 * scale)
        fb = bm_b.faces.new((bm_b.verts.new(b_base - rt * 0.006 * scale), bm_b.verts.new(b_base + rt * 0.006 * scale), bm_b.verts.new(b_tip)))
        fb.smooth = True; fb.material_index = 2

    for i in range(cfg["stem_count"]):
        az = i * 2.39996 + rng.uniform(-0.18, 0.18)
        tier = i / max(1, cfg["stem_count"] - 1)
        orig = Vector((0.06 * math.cos(az), 0.06 * math.sin(az), -0.01))
        h = rng.uniform(cfg["height_min"], cfg["height_max"]) * (0.8 + 0.3 * tier)
        sp = rng.uniform(0.16, 0.38) * (1.1 - 0.5 * tier)
        dxy = Vector((math.cos(az), math.sin(az), 0))
        pts = [orig + dxy * (sp * (k / 6.0) ** 1.3) + Vector((0, 0, h * (k / 6.0) ** 0.85)) for k in range(7)]
        r0 = 0.020 if slug == "strelitzia_nicolai" else (0.0065 if not cfg["has_blades"] else 0.012)
        r1 = 0.010 if slug == "strelitzia_nicolai" else (0.0020 if not cfg["has_blades"] else 0.007)
        add_tube(bm_p, pts, r0, r1, 7)
        if cfg["has_blades"]:
            add_paddle(pts[-1], dxy, rng.uniform(*cfg["leaf_len"]), rng.uniform(*cfg["leaf_wid"]), rng.random())

    for s_i in range(6):
        az = 2 * math.pi * s_i / 6 + rng.uniform(-0.25, 0.25)
        orig = Vector((0.04 * math.cos(az), 0.04 * math.sin(az), 0))
        h = rng.uniform(cfg["height_min"] * 0.85, cfg["height_max"] * 1.05)
        dxy = Vector((math.cos(az), math.sin(az), 0))
        pts = [orig + dxy * (0.16 * (k / 8.0) ** 1.2) + Vector((0, 0, h * k / 8.0)) for k in range(9)]
        add_tube(bm_p, pts, 0.010, 0.006, 7)
        add_bloom(pts[-1], dxy, scale=(1.35 if slug == "strelitzia_nicolai" else 1.0))

    for b_obj, m_obj in [(bm_p, mesh_p), (bm_l, mesh_l), (bm_b, mesh_b)]:
        bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
        b_obj.to_mesh(m_obj)
        b_obj.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
    obj_p.data.materials.append(kit.build_organic_mat("Mat_Strelitzia_Petiole", (0.04, 0.16, 0.06), (0.08, 0.24, 0.10), rough=0.38))
    obj_l.data.materials.append(kit.build_leaf_shader("Mat_Strelitzia_Leaf", (0.03, 0.14, 0.07), (0.07, 0.22, 0.11), vein_scale=22.0))
    kit.build_organic_mat("Mat_Strelitzia_Spathe", cfg["spathe_col_a"], cfg["spathe_col_b"], rough=0.38)
    kit.build_organic_mat("Mat_Strelitzia_Crest", cfg["crest_col_a"], cfg["crest_col_b"], rough=0.30, sss=0.30)
    kit.build_organic_mat("Mat_Strelitzia_Blue", cfg["blue_col_a"], cfg["blue_col_b"], rough=0.28, sss=0.25)

    kit.setup_lighting_and_camera(cam_loc=cfg["cam_loc"], target_loc=cfg["target_loc"], focus_dist=cfg["focus"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_strelitzia(slug, cfg)
