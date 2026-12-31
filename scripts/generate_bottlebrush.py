"""
Generate realistic Dwarf Bottlebrush (Callistemon 'Little John') bushes in 3 sizes
(small, medium, big) plus default bottlebrush.blend:
  - Dense mounding bush clothed in blue-green foliage right down to the ground
  - Rich deep-crimson cylindrical bottlebrush flowers nestled across the bush

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_bottlebrush.py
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
    "bottlebrush_small": {
        "h": 0.45, "rx": 0.42, "rosettes": 110, "brushes": 22,
        "cam_loc": (0.16, -1.25, 0.52), "target_loc": (0.0, 0.0, 0.20), "focus": 1.25,
    },
    "bottlebrush_medium": {
        "h": 0.72, "rx": 0.62, "rosettes": 190, "brushes": 36,
        "cam_loc": (0.18, -1.65, 0.72), "target_loc": (0.0, 0.0, 0.30), "focus": 1.65,
    },
    "bottlebrush_big": {
        "h": 1.05, "rx": 0.88, "rosettes": 290, "brushes": 54,
        "cam_loc": (0.22, -2.25, 0.95), "target_loc": (0.0, 0.0, 0.44), "focus": 2.20,
    },
}


def build_bottlebrush(slug: str, cfg: dict, also_save_default: bool = False):
    rng = random.Random(902 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("Bottlebrush_Wood", "Bottlebrush_Leaves", "Bottlebrush_Brushes", "Garden_Ground", "Studio_Rig"), samples=96)

    mesh_w = bpy.data.meshes.new("Bottlebrush_Wood_Mesh")
    obj_w = bpy.data.objects.new("Bottlebrush_Wood", mesh_w)
    bpy.data.collections["Bottlebrush_Wood"].objects.link(obj_w)
    bm_w = bmesh.new()

    mesh_l = bpy.data.meshes.new("Bottlebrush_Leaves_Mesh")
    obj_l = bpy.data.objects.new("Bottlebrush_Leaves", mesh_l)
    bpy.data.collections["Bottlebrush_Leaves"].objects.link(obj_l)
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    col_l = bm_l.verts.layers.float_color.new("LeafData")

    mesh_f = bpy.data.meshes.new("Bottlebrush_Brushes_Mesh")
    obj_f = bpy.data.objects.new("Bottlebrush_Brushes", mesh_f)
    bpy.data.collections["Bottlebrush_Brushes"].objects.link(obj_f)
    for mn in ("Mat_Bottle_Crimson", "Mat_Bottle_GoldTip"):
        obj_f.data.materials.append(bpy.data.materials.new(mn))
    bm_f = bmesh.new()

    def add_tube(bm_t, pts, r0, r1, n_r=5, mat_idx=0):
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
                f.material_index = mat_idx

    def tag_verts(verts, mat_idx):
        seen = set()
        for v in verts:
            for f in v.link_faces:
                if f not in seen:
                    seen.add(f); f.smooth = True; f.material_index = mat_idx

    H, RX = cfg["h"], cfg["rx"]

    # Dense mounding bush of leafy shoot rosettes clothed down to ground
    for r_i in range(cfg["rosettes"]):
        u_h = rng.random() ** 0.75
        z = 0.03 + (H - 0.03) * u_h
        r_env = RX * math.sqrt(max(0.05, 1.0 - (u_h ** 1.6)))
        r = r_env * (rng.random() ** 0.42)
        az = rng.uniform(0, 6.28)
        shoot_base = Vector((r * math.cos(az), r * math.sin(az), z))
        s_dir = Vector((math.cos(az) * 0.75, math.sin(az) * 0.75, rng.uniform(0.25, 0.95))).normalized()
        rt = s_dir.cross(Vector((1, 0, 0)) if abs(s_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(s_dir).normalized()

        # Short woody twig inside shoot
        if r_i % 2 == 0:
            add_tube(bm_w, [shoot_base - s_dir * 0.06, shoot_base + s_dir * 0.06], 0.004, 0.002, 4)

        # 26 whorled blue-green lanceolate leaves along the shoot
        for k in range(26):
            p = shoot_base + s_dir * rng.uniform(-0.04, 0.07)
            ang = k * 2.4 + rng.uniform(-0.2, 0.2)
            ld = ((rt * math.cos(ang) + fw * math.sin(ang)) * 0.80 + s_dir * 0.50).normalized()
            side = ld.cross(Vector((0, 0, 1)))
            side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
            ln, wd = rng.uniform(0.038, 0.058), rng.uniform(0.007, 0.011)
            v0 = bm_l.verts.new(p)
            v1l = bm_l.verts.new(p + ld * ln * 0.45 - side * wd * 0.5)
            v1r = bm_l.verts.new(p + ld * ln * 0.45 + side * wd * 0.5)
            v2 = bm_l.verts.new(p + ld * ln)
            lr = rng.random()
            for v in (v0, v1l, v1r, v2):
                v[col_l] = (lr, 0.5, 0.0, 1.0)
            f = bm_l.faces.new((v0, v1r, v2, v1l)); f.smooth = True
            for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                loop[uv_l].uv = uv

    # Deep-crimson cylindrical bottlebrush blooms nestled over outer shell
    for _ in range(cfg["brushes"]):
        u_h = rng.uniform(0.22, 0.96)
        z = 0.03 + (H - 0.03) * u_h
        r_env = RX * math.sqrt(max(0.05, 1.0 - (u_h ** 1.6)))
        r = r_env * rng.uniform(0.84, 1.02)
        az = rng.uniform(0, 6.28)
        b_start = Vector((r * math.cos(az), r * math.sin(az), z))
        t_dir = Vector((math.cos(az) * 0.72, math.sin(az) * 0.72, rng.uniform(0.2, 0.85))).normalized()
        rt = t_dir.cross(Vector((1, 0, 0)) if abs(t_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(t_dir).normalized()
        b_len = rng.uniform(0.055, 0.085)
        for ring_i in range(12):
            u = ring_i / 11.0
            cp = b_start + t_dir * (b_len * u)
            taper = math.sin(math.pi * (0.12 + 0.80 * u))
            for st_k in range(12):
                sa = 2 * math.pi * st_k / 12 + ring_i * 0.4
                sdir = ((rt * math.cos(sa) + fw * math.sin(sa)) * 0.92 + t_dir * 0.25).normalized()
                tip = cp + sdir * (0.020 * taper * rng.uniform(0.85, 1.15))
                add_tube(bm_f, [cp, tip], 0.0008, 0.0004, 4, mat_idx=0)
                ret = bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=0.0011)
                for v in ret["verts"]:
                    v.co += tip
                tag_verts(ret["verts"], 1)

    for b_obj, m_obj in [(bm_w, mesh_w), (bm_l, mesh_l), (bm_f, mesh_f)]:
        bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
        b_obj.to_mesh(m_obj)
        b_obj.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
    obj_w.data.materials.append(kit.build_organic_mat("Mat_Bottle_Bark", (0.14, 0.11, 0.08), (0.24, 0.19, 0.15), rough=0.82))
    obj_l.data.materials.append(kit.build_leaf_shader("Mat_Bottle_Leaf", (0.04, 0.16, 0.07), (0.10, 0.26, 0.10)))
    kit.build_organic_mat("Mat_Bottle_Crimson", (0.50, 0.012, 0.018), (0.78, 0.03, 0.03), rough=0.38, sss=0.24)
    kit.build_organic_mat("Mat_Bottle_GoldTip", (0.90, 0.65, 0.03), (0.98, 0.82, 0.10), rough=0.40, sss=0.2)

    kit.setup_lighting_and_camera(cam_loc=cfg["cam_loc"], target_loc=cfg["target_loc"], focus_dist=cfg["focus"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    if also_save_default:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "bottlebrush.blend"))
        scene.render.filepath = os.path.join(REPO_ROOT, "renders", "bottlebrush_preview.png")
        bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_bottlebrush(slug, cfg, also_save_default=(slug == "bottlebrush_medium"))
