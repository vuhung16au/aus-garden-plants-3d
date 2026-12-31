"""
Generate 6 Australian lawn grass species in Blender 5.x:
  - buffalo_grass (Stenotaphrum secundatum)
  - couch_bermuda (Cynodon dactylon)
  - kikuyu_grass (Cenchrus clandestinus)
  - zoysia_grass (Zoysia spp.)
  - bahia_grass (Paspalum notatum)
  - tall_fescue (Festuca arundinacea)

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_lawns.py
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

LAWNS = {
    "buffalo_grass": {
        "blade_count": 900,
        "w_min": 0.0075, "w_max": 0.0105,
        "h_min": 0.065, "h_max": 0.105,
        "elev_min": 40, "elev_max": 75,
        "arch": 0.55,
        "boat_tip": True,
        "stolons": 14, "stolon_r": 0.0032,
        "seed_type": None,
        "bunching": False,
        "col_deep": (0.020, 0.105, 0.028),
        "col_fresh": (0.048, 0.185, 0.042),
    },
    "couch_bermuda": {
        "blade_count": 2200,
        "w_min": 0.0016, "w_max": 0.0026,
        "h_min": 0.040, "h_max": 0.068,
        "elev_min": 48, "elev_max": 82,
        "arch": 0.45,
        "boat_tip": False,
        "stolons": 16, "stolon_r": 0.0016,
        "seed_type": "digitate",
        "bunching": False,
        "col_deep": (0.028, 0.125, 0.018),
        "col_fresh": (0.065, 0.215, 0.026),
    },
    "kikuyu_grass": {
        "blade_count": 1350,
        "w_min": 0.0040, "w_max": 0.0065,
        "h_min": 0.075, "h_max": 0.125,
        "elev_min": 42, "elev_max": 78,
        "arch": 0.65,
        "boat_tip": False,
        "stolons": 16, "stolon_r": 0.0034,
        "seed_type": None,
        "bunching": False,
        "col_deep": (0.045, 0.165, 0.016),
        "col_fresh": (0.115, 0.305, 0.025),
    },
    "zoysia_grass": {
        "blade_count": 2000,
        "w_min": 0.0025, "w_max": 0.0038,
        "h_min": 0.048, "h_max": 0.082,
        "elev_min": 60, "elev_max": 86,
        "arch": 0.32,
        "boat_tip": False,
        "stolons": 8, "stolon_r": 0.0018,
        "seed_type": None,
        "bunching": False,
        "col_deep": (0.020, 0.115, 0.018),
        "col_fresh": (0.050, 0.195, 0.028),
    },
    "bahia_grass": {
        "blade_count": 1100,
        "w_min": 0.0042, "w_max": 0.0068,
        "h_min": 0.085, "h_max": 0.145,
        "elev_min": 45, "elev_max": 78,
        "arch": 0.60,
        "boat_tip": False,
        "stolons": 8, "stolon_r": 0.0028,
        "seed_type": "y_fork",
        "bunching": False,
        "col_deep": (0.035, 0.135, 0.016),
        "col_fresh": (0.085, 0.235, 0.024),
    },
    "tall_fescue": {
        "blade_count": 1300,
        "w_min": 0.0048, "w_max": 0.0078,
        "h_min": 0.105, "h_max": 0.175,
        "elev_min": 58, "elev_max": 85,
        "arch": 0.68,
        "boat_tip": False,
        "stolons": 0, "stolon_r": 0.0,
        "seed_type": None,
        "bunching": True,
        "col_deep": (0.018, 0.105, 0.015),
        "col_fresh": (0.048, 0.185, 0.022),
    },
}


def build_lawn(slug: str, cfg: dict):
    rng = random.Random(700 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(
        collections=("Turf_Soil_Pad", "Turf_Blades", "Turf_Stolons_Seeds", "Garden_Ground", "Studio_Rig"),
        samples=96,
    )

    pad_half = 0.26
    pad_h = 0.025

    # 1. TOPSOIL TURF SLAB PAD
    mesh_pad = bpy.data.meshes.new("Turf_Soil_Pad_Mesh")
    obj_pad = bpy.data.objects.new("Turf_Soil_Pad", mesh_pad)
    bpy.data.collections["Turf_Soil_Pad"].objects.link(obj_pad)
    bm_pad = bmesh.new()
    bmesh.ops.create_cube(bm_pad, size=1.0)
    for v in bm_pad.verts:
        v.co.x *= pad_half * 2.0
        v.co.y *= pad_half * 2.0
        v.co.z = (v.co.z + 0.5) * pad_h
    bm_pad.to_mesh(mesh_pad)
    bm_pad.free()
    obj_pad.data.materials.append(
        kit.build_organic_mat("Mat_Turf_Topsoil", (0.022, 0.015, 0.010), (0.055, 0.038, 0.024), rough=0.92, sss=0.0, noise_scale=65.0, bump_str=0.65)
    )

    # 2. GRASS BLADES
    mesh_b = bpy.data.meshes.new("Turf_Blades_Mesh")
    obj_b = bpy.data.objects.new("Turf_Blades", mesh_b)
    bpy.data.collections["Turf_Blades"].objects.link(obj_b)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    col_l = bm.verts.layers.float_color.new("LeafData")

    def add_blade(orig, azim, elev_deg, length, width, arch_drop, boat_tip, l_rand):
        dir_xy = Vector((math.cos(azim), math.sin(azim), 0))
        side_xy = Vector((-math.sin(azim), math.cos(azim), 0))
        elev = math.radians(elev_deg)
        n_seg = 5
        pts, tans = [], []
        cur = orig.copy()
        for s in range(n_seg + 1):
            t = s / n_seg
            pitch = elev - arch_drop * (t ** 1.35)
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
            if boat_tip:
                w = width * (1.0 if t < 0.78 else max(0.35, 1.0 - ((t - 0.78) / 0.22) * 0.65))
            else:
                w = width * max(0.05, 1.0 - (t ** 1.3) * 0.92)
            hw = w * 0.5
            fold = hw * 0.28
            vl = bm.verts.new(p - right * hw + normal * fold)
            vc = bm.verts.new(p)
            vr = bm.verts.new(p + right * hw + normal * fold)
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

    # Bunching centers for Tall Fescue vs uniform turf mat
    clumps = [(rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20)) for _ in range(18)] if cfg["bunching"] else None

    for _ in range(cfg["blade_count"]):
        if clumps:
            cx, cy = rng.choice(clumps)
            bx = max(-0.24, min(0.24, cx + rng.gauss(0, 0.028)))
            by = max(-0.24, min(0.24, cy + rng.gauss(0, 0.028)))
        else:
            bx = rng.uniform(-0.245, 0.245)
            by = rng.uniform(-0.245, 0.245)
        add_blade(
            Vector((bx, by, pad_h - 0.002)),
            rng.uniform(0, 6.28),
            rng.uniform(cfg["elev_min"], cfg["elev_max"]),
            rng.uniform(cfg["h_min"], cfg["h_max"]),
            rng.uniform(cfg["w_min"], cfg["w_max"]),
            cfg["arch"] * rng.uniform(0.7, 1.3),
            cfg["boat_tip"],
            rng.random(),
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_b)
    bm.free()

    # 3. STOLONS & SEED HEADS
    mesh_s = bpy.data.meshes.new("Turf_Stolons_Seeds_Mesh")
    obj_s = bpy.data.objects.new("Turf_Stolons_Seeds", mesh_s)
    bpy.data.collections["Turf_Stolons_Seeds"].objects.link(obj_s)
    for mn in ("Mat_Turf_Stolon", "Mat_Turf_SeedHead"):
        obj_s.data.materials.append(bpy.data.materials.new(mn))
    bm_s = bmesh.new()

    def add_tube(pts, r0, r1, mat_idx=0):
        n_r = 5
        rings = []
        for i, p in enumerate(pts):
            u = i / max(1, len(pts) - 1)
            tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
            rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
            fw = rt.cross(tan).normalized()
            rad = r0 * (1 - u) + r1 * u
            rings.append([bm_s.verts.new(p + (rt * math.cos(2 * math.pi * k / n_r) + fw * math.sin(2 * math.pi * k / n_r)) * rad) for k in range(n_r)])
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(n_r):
                k2 = (k + 1) % n_r
                f = bm_s.faces.new((a[k], a[k2], b[k2], b[k]))
                f.smooth = True
                f.material_index = mat_idx

    for _ in range(cfg["stolons"]):
        x0, y0 = rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20)
        az = rng.uniform(0, 6.28)
        slen = rng.uniform(0.14, 0.26)
        pts = []
        for k in range(7):
            u = k / 6.0
            px = max(-0.25, min(0.25, x0 + math.cos(az) * slen * u + 0.015 * math.sin(u * 5)))
            py = max(-0.25, min(0.25, y0 + math.sin(az) * slen * u + 0.015 * math.cos(u * 5)))
            pts.append(Vector((px, py, pad_h + 0.002 + 0.003 * math.sin(u * math.pi))))
        add_tube(pts, cfg["stolon_r"], cfg["stolon_r"] * 0.7, 0)

    if cfg["seed_type"] == "digitate":
        for _ in range(7):
            sx, sy = rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)
            sh = rng.uniform(0.08, 0.13)
            top = Vector((sx, sy, pad_h + sh))
            add_tube([Vector((sx, sy, pad_h)), top], 0.0009, 0.0006, 0)
            for k in range(4):
                fa = 2 * math.pi * k / 4 + rng.uniform(-0.2, 0.2)
                tip = top + Vector((math.cos(fa) * 0.024, math.sin(fa) * 0.024, 0.014))
                add_tube([top, tip], 0.0010, 0.0004, 1)
    elif cfg["seed_type"] == "y_fork":
        for _ in range(7):
            sx, sy = rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)
            sh = rng.uniform(0.18, 0.28)
            top = Vector((sx, sy, pad_h + sh))
            add_tube([Vector((sx, sy, pad_h)), top], 0.0015, 0.0010, 0)
            yaw = rng.uniform(0, 6.28)
            for s_s in (-1.0, 1.0):
                fa = yaw + s_s * 0.45
                tip = top + Vector((math.cos(fa) * 0.032, math.sin(fa) * 0.032, 0.038))
                add_tube([top, tip], 0.0018, 0.0010, 1)

    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    bm_s.to_mesh(mesh_s)
    bm_s.free()

    # 4. GROUND, SHADERS & MACRO CAMERA
    kit.build_garden_ground(rng, chip_count=1200, pebble_count=5)
    obj_b.data.materials.append(kit.build_leaf_shader(f"Mat_{slug}_Blade", cfg["col_deep"], cfg["col_fresh"]))
    kit.build_organic_mat("Mat_Turf_Stolon", (0.16, 0.22, 0.06), (0.28, 0.24, 0.12), rough=0.45)
    kit.build_organic_mat("Mat_Turf_SeedHead", (0.36, 0.34, 0.16), (0.24, 0.20, 0.12), rough=0.52)

    kit.setup_lighting_and_camera(cam_loc=(0.08, -0.58, 0.32), target_loc=(0.0, 0.0, 0.05), focus_dist=0.62)

    blend_path = os.path.join(REPO_ROOT, "blends", f"{slug}.blend")
    render_path = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = render_path
    bpy.ops.render.render(write_still=True)
    print(f"Done lawn: {slug} -> {blend_path}")


if __name__ == "__main__":
    for slug, cfg in LAWNS.items():
        build_lawn(slug, cfg)
