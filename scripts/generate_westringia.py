"""
Generate realistic Coastal Rosemary (Westringia fruticosa) bushes in 3 sizes
(small, medium, big) plus default westringia.blend:
  - Ultra-dense, billowy cushion-like dome bush clothed to the ground
  - Thousands of silvery-sage-green whorled needle leaves + tiny white/mauve flowers

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_westringia.py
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
    "westringia_small": {
        "h": 0.45, "rx": 0.45, "stems": 28, "sprigs": 520, "flowers": 200,
        "cam_loc": (0.16, -1.25, 0.52), "target_loc": (0.0, 0.0, 0.20), "focus": 1.25,
    },
    "westringia_medium": {
        "h": 0.75, "rx": 0.72, "stems": 42, "sprigs": 950, "flowers": 360,
        "cam_loc": (0.18, -1.75, 0.74), "target_loc": (0.0, 0.0, 0.32), "focus": 1.75,
    },
    "westringia_big": {
        "h": 1.10, "rx": 1.05, "stems": 60, "sprigs": 1600, "flowers": 540,
        "cam_loc": (0.24, -2.50, 1.05), "target_loc": (0.0, 0.0, 0.48), "focus": 2.45,
    },
}


def add_tube(bm, pts, radii, segs=5):
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        t = (pts[min(idx + 1, len(pts) - 1)] - pts[max(idx - 1, 0)]).normalized()
        up = Vector((1, 0, 0)) if abs(t.z) > 0.9 else Vector((0, 0, 1))
        n = t.cross(up).normalized()
        b = t.cross(n).normalized()
        ring = [bm.verts.new(pt + (n * math.cos(2 * math.pi * j / segs) + b * math.sin(2 * math.pi * j / segs)) * rad) for j in range(segs)]
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True


def build_westringia(slug: str, cfg: dict, also_save_default: bool = False):
    rng = random.Random(904 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("Westringia_Wood", "Westringia_Leaves", "Westringia_Flowers", "Garden_Ground", "Studio_Rig"), samples=96)

    mesh_w = bpy.data.meshes.new("Westringia_Wood_Mesh")
    obj_w = bpy.data.objects.new("Westringia_Wood", mesh_w)
    bpy.data.collections["Westringia_Wood"].objects.link(obj_w)
    bm_w = bmesh.new()

    mesh_l = bpy.data.meshes.new("Westringia_Leaves_Mesh")
    obj_l = bpy.data.objects.new("Westringia_Leaves", mesh_l)
    bpy.data.collections["Westringia_Leaves"].objects.link(obj_l)
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    col_l = bm_l.verts.layers.float_color.new("LeafData")

    mesh_f = bpy.data.meshes.new("Westringia_Flowers_Mesh")
    obj_f = bpy.data.objects.new("Westringia_Flowers", mesh_f)
    bpy.data.collections["Westringia_Flowers"].objects.link(obj_f)
    bm_f = bmesh.new()

    H, RX = cfg["h"], cfg["rx"]

    # Woody branching stems radiating from root crown into the dome
    for st_i in range(cfg["stems"]):
        az = 2.0 * math.pi * st_i / cfg["stems"] + rng.uniform(-0.12, 0.12)
        u_h = rng.uniform(0.30, 0.94)
        r_tip = RX * math.sqrt(max(0.05, 1.0 - (u_h ** 1.65))) * rng.uniform(0.65, 0.95)
        z_tip = 0.03 + (H - 0.03) * u_h
        p0 = Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.0))
        p1 = Vector((r_tip * 0.45 * math.cos(az), r_tip * 0.45 * math.sin(az), z_tip * 0.45))
        p2 = Vector((r_tip * math.cos(az), r_tip * math.sin(az), z_tip))
        add_tube(bm_w, [p0, p1, p2], [0.009, 0.0055, 0.0022], segs=5)

    # Dense billowy dome of whorled silvery-sage needle sprigs
    for s_i in range(cfg["sprigs"]):
        u_h = rng.random() ** 0.72
        z = 0.02 + (H - 0.02) * u_h
        r_env = RX * math.sqrt(max(0.05, 1.0 - (u_h ** 1.65)))
        r = r_env * (rng.random() ** 0.35)
        az = rng.uniform(0, 6.28)
        base = Vector((r * math.cos(az), r * math.sin(az), z))
        s_dir = Vector((math.cos(az) * 0.75 + rng.uniform(-0.25, 0.25),
                        math.sin(az) * 0.75 + rng.uniform(-0.25, 0.25),
                        rng.uniform(0.25, 0.95))).normalized()
        rt = s_dir.cross(Vector((1, 0, 0)) if abs(s_dir.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(s_dir).normalized()

        # Thin twig core for each sprig
        add_tube(bm_w, [base - s_dir * 0.035, base + s_dir * 0.065], [0.0018, 0.0010], segs=4)

        # 8 whorls of 4 tiny rosemary-like needle leaves per sprig
        for w_i in range(8):
            wp = base + s_dir * (0.012 * w_i - 0.03)
            for k in range(4):
                ang = 2 * math.pi * k / 4 + w_i * 0.5
                ld = ((rt * math.cos(ang) + fw * math.sin(ang)) * 0.85 + s_dir * 0.45).normalized()
                side = ld.cross(Vector((0, 0, 1)))
                side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
                ln, wd = rng.uniform(0.020, 0.030), 0.0055
                v0 = bm_l.verts.new(wp)
                v1l = bm_l.verts.new(wp + ld * ln * 0.5 - side * wd * 0.5)
                v1r = bm_l.verts.new(wp + ld * ln * 0.5 + side * wd * 0.5)
                v2 = bm_l.verts.new(wp + ld * ln)
                lr = rng.random()
                for v in (v0, v1l, v1r, v2):
                    v[col_l] = (lr, 0.5, 0.0, 1.0)
                f = bm_l.faces.new((v0, v1r, v2, v1l)); f.smooth = True
                for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                    loop[uv_l].uv = uv

    # Tiny crisp white-to-mauve star flowers dotted across outer dome
    for _ in range(cfg["flowers"]):
        u_h = rng.uniform(0.15, 0.96)
        z = 0.03 + (H - 0.03) * u_h
        r_env = RX * math.sqrt(max(0.05, 1.0 - (u_h ** 1.65)))
        r = r_env * rng.uniform(0.88, 1.03)
        az = rng.uniform(0, 6.28)
        fp = Vector((r * math.cos(az), r * math.sin(az), z))
        for p_k in range(5):
            pa = 2 * math.pi * p_k / 5 + rng.uniform(-0.1, 0.1)
            rad = Vector((math.cos(pa), math.sin(pa), 0))
            side = Vector((-math.sin(pa), math.cos(pa), 0))
            f = bm_f.faces.new((bm_f.verts.new(fp - side * 0.0022), bm_f.verts.new(fp + side * 0.0022), bm_f.verts.new(fp + rad * 0.0085 + Vector((0, 0, 0.002)))))
            f.smooth = True

    for b_obj, m_obj in [(bm_w, mesh_w), (bm_l, mesh_l), (bm_f, mesh_f)]:
        bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
        b_obj.to_mesh(m_obj)
        b_obj.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)
    obj_w.data.materials.append(kit.build_organic_mat("Mat_Westringia_Bark", (0.18, 0.15, 0.12), (0.30, 0.26, 0.22), rough=0.80))
    obj_l.data.materials.append(kit.build_leaf_shader("Mat_Westringia_Leaf", (0.09, 0.19, 0.12), (0.22, 0.34, 0.25), sheath_col=(0.14, 0.22, 0.16)))
    obj_f.data.materials.append(kit.build_organic_mat("Mat_Westringia_Flower", (0.94, 0.92, 0.96), (0.86, 0.80, 0.95), rough=0.32, sss=0.32))

    kit.setup_lighting_and_camera(cam_loc=cfg["cam_loc"], target_loc=cfg["target_loc"], focus_dist=cfg["focus"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    if also_save_default:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "westringia.blend"))
        scene.render.filepath = os.path.join(REPO_ROOT, "renders", "westringia_preview.png")
        bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_westringia(slug, cfg, also_save_default=(slug == "westringia_medium"))
