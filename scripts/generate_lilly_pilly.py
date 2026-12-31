"""
Generate realistic bushy Lilly Pilly (Syzygium australe) in 3 sizes (small, medium, big)
plus default lilly_pilly.blend:
  - Clothed in lush glossy green foliage all the way to the ground
  - Copper/bronze-pink new shoot flush at outer/top tips + magenta berries

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_lilly_pilly.py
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
    "lilly_pilly_small": {
        "h": 0.75, "rx": 0.42, "leaf_count": 5500, "leaf_len": (0.045, 0.068), "berries": 25,
        "cam_loc": (0.18, -1.65, 0.65), "target_loc": (0.0, 0.0, 0.35), "focus": 1.65,
    },
    "lilly_pilly_medium": {
        "h": 1.35, "rx": 0.65, "leaf_count": 9500, "leaf_len": (0.052, 0.078), "berries": 45,
        "cam_loc": (0.22, -2.55, 0.98), "target_loc": (0.0, 0.0, 0.62), "focus": 2.50,
    },
    "lilly_pilly_big": {
        "h": 2.20, "rx": 0.92, "leaf_count": 14000, "leaf_len": (0.058, 0.088), "berries": 70,
        "cam_loc": (0.28, -3.85, 1.45), "target_loc": (0.0, 0.0, 1.00), "focus": 3.80,
    },
}


def build_lilly_pilly(slug: str, cfg: dict, also_save_default: bool = False):
    rng = random.Random(901 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("LillyPilly_Wood", "LillyPilly_Leaves", "LillyPilly_Berries", "Garden_Ground", "Studio_Rig"), samples=96)

    # Inner structural stems (hidden inside the lush bush)
    mesh_w = bpy.data.meshes.new("LillyPilly_Wood_Mesh")
    obj_w = bpy.data.objects.new("LillyPilly_Wood", mesh_w)
    bpy.data.collections["LillyPilly_Wood"].objects.link(obj_w)
    bm_w = bmesh.new()
    for s_i in range(6):
        az = 2 * math.pi * s_i / 6 + rng.uniform(-0.2, 0.2)
        p0 = Vector((0.03 * math.cos(az), 0.03 * math.sin(az), -0.01))
        p1 = Vector((cfg["rx"] * 0.4 * math.cos(az), cfg["rx"] * 0.4 * math.sin(az), cfg["h"] * 0.65))
        rt = Vector((-math.sin(az), math.cos(az), 0))
        fw = Vector((math.cos(az), math.sin(az), 0))
        v0 = [bm_w.verts.new(p0 + (rt * math.cos(2 * math.pi * k / 6) + fw * math.sin(2 * math.pi * k / 6)) * 0.020) for k in range(6)]
        v1 = [bm_w.verts.new(p1 + (rt * math.cos(2 * math.pi * k / 6) + fw * math.sin(2 * math.pi * k / 6)) * 0.008) for k in range(6)]
        for k in range(6):
            k2 = (k + 1) % 6
            f = bm_w.faces.new((v0[k], v0[k2], v1[k2], v1[k])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    bm_w.to_mesh(mesh_w)
    bm_w.free()

    # Lush bush of glossy elliptic leaves + copper-bronze new growth flush at top/outer shell
    mesh_l = bpy.data.meshes.new("LillyPilly_Leaves_Mesh")
    obj_l = bpy.data.objects.new("LillyPilly_Leaves", mesh_l)
    bpy.data.collections["LillyPilly_Leaves"].objects.link(obj_l)
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    col_l = bm_l.verts.layers.float_color.new("LeafData")

    mesh_b = bpy.data.meshes.new("LillyPilly_Berries_Mesh")
    obj_b = bpy.data.objects.new("LillyPilly_Berries", mesh_b)
    bpy.data.collections["LillyPilly_Berries"].objects.link(obj_b)
    bm_b = bmesh.new()

    H, RX = cfg["h"], cfg["rx"]
    for _ in range(cfg["leaf_count"]):
        # Conical-rounded bush volume clothed right down to z=0.03
        u_h = rng.random() ** 0.85
        z = 0.03 + (H - 0.03) * u_h
        # Bush profile: full at bottom/mid, tapering gracefully at top
        r_env = RX * math.sin(math.pi * (0.15 + 0.82 * u_h)) ** 0.65
        r = r_env * (rng.random() ** 0.38)
        az = rng.uniform(0, 6.28)
        pos = Vector((r * math.cos(az), r * math.sin(az), z))
        # Outward & slightly upward shoot direction
        ld = Vector((math.cos(az) * 0.75 + rng.uniform(-0.3, 0.3),
                     math.sin(az) * 0.75 + rng.uniform(-0.3, 0.3),
                     rng.uniform(0.15, 0.95))).normalized()
        rt = ld.cross(Vector((0, 0, 1)))
        rt = Vector((1, 0, 0)) if rt.length < 1e-4 else rt.normalized()
        up = rt.cross(ld).normalized()
        ln = rng.uniform(*cfg["leaf_len"])
        wd = ln * 0.45
        is_flush = (u_h > 0.72 or (r > r_env * 0.82)) and (rng.random() < 0.32)
        bronze = rng.uniform(0.70, 1.0) if is_flush else rng.uniform(0.0, 0.32)

        v0 = bm_l.verts.new(pos)
        v1l = bm_l.verts.new(pos + ld * (ln * 0.45) + up * (ln * 0.05) - rt * (wd * 0.5))
        v1r = bm_l.verts.new(pos + ld * (ln * 0.45) + up * (ln * 0.05) + rt * (wd * 0.5))
        v2 = bm_l.verts.new(pos + ld * ln)
        for v in (v0, v1l, v1r, v2):
            v[col_l] = (bronze, 0.5, 0.0, 1.0)
        f = bm_l.faces.new((v0, v1r, v2, v1l)); f.smooth = True
        for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
            loop[uv_l].uv = uv

    for _ in range(cfg["berries"]):
        u_h = rng.uniform(0.35, 0.92)
        z = 0.03 + (H - 0.03) * u_h
        r_env = RX * math.sin(math.pi * (0.15 + 0.82 * u_h)) ** 0.65
        r = r_env * rng.uniform(0.82, 0.98)
        az = rng.uniform(0, 6.28)
        bp = Vector((r * math.cos(az), r * math.sin(az), z))
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=rng.uniform(0.007, 0.010))
        for v in ret["verts"]:
            v.co.z *= 1.15; v.co += bp

    for b_obj, m_obj in [(bm_l, mesh_l), (bm_b, mesh_b)]:
        bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
        for f in b_obj.faces:
            f.smooth = True
        b_obj.to_mesh(m_obj)
        b_obj.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
    obj_w.data.materials.append(kit.build_organic_mat("Mat_LillyPilly_Bark", (0.12, 0.09, 0.07), (0.20, 0.16, 0.12), rough=0.78))
    obj_l.data.materials.append(kit.build_leaf_shader("Mat_LillyPilly_Leaf", (0.020, 0.120, 0.016), (0.56, 0.14, 0.06), sheath_col=(0.03, 0.14, 0.02)))
    obj_b.data.materials.append(kit.build_organic_mat("Mat_LillyPilly_Berry", (0.58, 0.03, 0.25), (0.82, 0.08, 0.42), rough=0.16, coat=0.65, sss=0.2))

    kit.setup_lighting_and_camera(cam_loc=cfg["cam_loc"], target_loc=cfg["target_loc"], focus_dist=cfg["focus"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    if also_save_default:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "lilly_pilly.blend"))
        scene.render.filepath = os.path.join(REPO_ROOT, "renders", "lilly_pilly_preview.png")
        bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_lilly_pilly(slug, cfg, also_save_default=(slug == "lilly_pilly_medium"))
