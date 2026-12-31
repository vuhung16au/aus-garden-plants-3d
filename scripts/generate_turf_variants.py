"""
Generate 3 Grass Turf Blender models in Blender 5.x:
  1. turf_roll          - Partially unrolled instant lawn turf roll (sod roll)
  2. turf_slab_layered  - Cut turf sod slab with soil, root/thatch mat, and dense mowed grass
  3. turf_putting_green - Manicured fine turf with directional mowed stripes

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_turf_variants.py
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KIT_DIR = os.path.join(REPO_ROOT, ".agents", "skills", "aus-plant-blender", "scripts")
if KIT_DIR not in sys.path:
    sys.path.insert(0, KIT_DIR)
import blender_plant_kit as kit


def add_blade_oriented(bm, uv_l, col_l, base_pos, up_dir, lean_dir, length, width, arch_drop, l_rand):
    up = up_dir.normalized()
    # Tangential lean direction orthogonal to up
    tan_xy = (lean_dir - up * lean_dir.dot(up))
    if tan_xy.length < 1e-4:
        tan_xy = up.cross(Vector((1, 0, 0)))
    tan_xy.normalize()
    side_xy = up.cross(tan_xy).normalized()

    n_seg = 4
    pts, tans = [], []
    cur = base_pos.copy()
    for s in range(n_seg + 1):
        t = s / n_seg
        # Blend from upright (up) toward lean (tan_xy)
        ang = arch_drop * (t ** 1.3)
        tan = (up * math.cos(ang) + tan_xy * math.sin(ang)).normalized()
        pts.append(cur.copy())
        tans.append(tan)
        cur = cur + tan * (length / n_seg)

    rings = []
    for s in range(n_seg + 1):
        t = s / n_seg
        p, tan = pts[s], tans[s]
        right = side_xy
        normal = right.cross(tan).normalized()
        w = width * max(0.08, 1.0 - (t ** 1.3) * 0.90)
        hw = w * 0.5
        vl = bm.verts.new(p - right * hw + normal * hw * 0.22)
        vc = bm.verts.new(p)
        vr = bm.verts.new(p + right * hw + normal * hw * 0.22)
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


def build_turf_roll():
    rng = random.Random(801)
    scene = kit.setup_scene(collections=("Turf_Soil_Roll", "Turf_Blades", "Garden_Ground", "Studio_Rig"), samples=96)

    # 1. UNROLLED + SPIRAL ROLLED SOIL STRIP
    mesh_s = bpy.data.meshes.new("Turf_Soil_Roll_Mesh")
    obj_s = bpy.data.objects.new("Turf_Soil_Roll", mesh_s)
    bpy.data.collections["Turf_Soil_Roll"].objects.link(obj_s)
    bm_s = bmesh.new()

    width_y = 0.42
    thick = 0.022
    # Path in XZ: flat strip from x = -0.32 to 0.08, then spiral roll!
    path_pts = []
    for i in range(12):
        path_pts.append(Vector((-0.34 + 0.42 * (i / 11.0), 0.0, 0.0)))
    # Spiral roll starting at (0.08, 0, 0)
    cx, cz = 0.08, 0.115
    for k in range(36):
        ang = -math.pi * 0.5 + k * (2.0 * math.pi * 1.55 / 35.0)
        r = 0.115 - 0.042 * (k / 35.0)
        path_pts.append(Vector((cx + r * math.cos(ang), 0.0, cz + r * math.sin(ang))))

    # Extrude strip with thickness along Y
    normals = []
    for i, p in enumerate(path_pts):
        tan = (path_pts[i + 1] - p).normalized() if i < len(path_pts) - 1 else (p - path_pts[i - 1]).normalized()
        nrm = Vector((-tan.z, 0.0, tan.x)).normalized()
        normals.append(nrm)

    rings = []
    for p, nrm in zip(path_pts, normals):
        p_bot = p
        p_top = p + nrm * thick
        v0 = bm_s.verts.new(Vector((p_bot.x, -width_y * 0.5, p_bot.z)))
        v1 = bm_s.verts.new(Vector((p_bot.x, width_y * 0.5, p_bot.z)))
        v2 = bm_s.verts.new(Vector((p_top.x, width_y * 0.5, p_top.z)))
        v3 = bm_s.verts.new(Vector((p_top.x, -width_y * 0.5, p_top.z)))
        rings.append((v0, v1, v2, v3))

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_s.faces.new((a[k], a[k2], b[k2], b[k]))
    bm_s.faces.new(rings[0][::-1])
    bm_s.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    obj_s.data.materials.append(
        kit.build_organic_mat("Mat_TurfRoll_Soil", (0.024, 0.016, 0.010), (0.058, 0.040, 0.025), rough=0.92, sss=0.0, noise_scale=55.0, bump_str=0.65)
    )

    # 2. GRASS BLADES GROWING OUT OF THE TOP SURFACE OF THE ROLL
    mesh_b = bpy.data.meshes.new("Turf_Roll_Blades_Mesh")
    obj_b = bpy.data.objects.new("Turf_Roll_Blades", mesh_b)
    bpy.data.collections["Turf_Blades"].objects.link(obj_b)
    bm_b = bmesh.new()
    uv_l = bm_b.loops.layers.uv.new("UVMap")
    col_l = bm_b.verts.layers.float_color.new("LeafData")

    # Populate blades along flat section + outer loop of spiral
    for _ in range(3600):
        idx = rng.randint(0, min(len(path_pts) - 2, 32))
        frac = rng.random()
        p = path_pts[idx].lerp(path_pts[idx + 1], frac)
        nrm = normals[idx].lerp(normals[idx + 1], frac).normalized()
        y_pos = rng.uniform(-width_y * 0.48, width_y * 0.48)
        base_p = Vector((p.x, y_pos, p.z)) + nrm * (thick - 0.002)
        lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.5))).normalized()
        add_blade_oriented(bm_b, uv_l, col_l, base_p, nrm, lean, rng.uniform(0.038, 0.062), rng.uniform(0.0035, 0.0055), rng.uniform(0.30, 0.65), rng.random())

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    obj_b.data.materials.append(kit.build_leaf_shader("Mat_TurfRoll_Leaf", (0.025, 0.135, 0.018), (0.075, 0.245, 0.028)))

    kit.build_garden_ground(rng, chip_count=1200, pebble_count=5)
    kit.setup_lighting_and_camera(cam_loc=(0.12, -0.78, 0.42), target_loc=(-0.05, 0.0, 0.08), focus_dist=0.82)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "turf_roll.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", "turf_roll_preview.png")
    bpy.ops.render.render(write_still=True)
    print("Done turf_roll.")


def build_turf_slab_layered():
    rng = random.Random(802)
    scene = kit.setup_scene(collections=("Turf_Soil_Slab", "Turf_Blades", "Garden_Ground", "Studio_Rig"), samples=96)

    half = 0.28
    soil_h = 0.045
    mesh_s = bpy.data.meshes.new("Turf_Soil_Slab_Mesh")
    obj_s = bpy.data.objects.new("Turf_Soil_Slab", mesh_s)
    bpy.data.collections["Turf_Soil_Slab"].objects.link(obj_s)
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0)
    for v in bm_s.verts:
        v.co.x *= half * 2.0
        v.co.y *= half * 2.0
        v.co.z = (v.co.z + 0.5) * soil_h
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    obj_s.data.materials.append(
        kit.build_organic_mat("Mat_TurfSlab_Soil", (0.020, 0.014, 0.009), (0.052, 0.036, 0.022), rough=0.92, sss=0.0, noise_scale=70.0, bump_str=0.70)
    )

    mesh_b = bpy.data.meshes.new("Turf_Slab_Blades_Mesh")
    obj_b = bpy.data.objects.new("Turf_Slab_Blades", mesh_b)
    bpy.data.collections["Turf_Blades"].objects.link(obj_b)
    bm_b = bmesh.new()
    uv_l = bm_b.loops.layers.uv.new("UVMap")
    col_l = bm_b.verts.layers.float_color.new("LeafData")

    for _ in range(3200):
        bx = rng.uniform(-half + 0.01, half - 0.01)
        by = rng.uniform(-half + 0.01, half - 0.01)
        lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.0)).normalized()
        add_blade_oriented(
            bm_b, uv_l, col_l, Vector((bx, by, soil_h - 0.003)),
            Vector((0, 0, 1)), lean, rng.uniform(0.045, 0.072), rng.uniform(0.0032, 0.0048), rng.uniform(0.25, 0.55), rng.random()
        )

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    obj_b.data.materials.append(kit.build_leaf_shader("Mat_TurfSlab_Leaf", (0.028, 0.145, 0.020), (0.080, 0.260, 0.032)))

    kit.build_garden_ground(rng, chip_count=1200, pebble_count=5)
    kit.setup_lighting_and_camera(cam_loc=(0.18, -0.65, 0.34), target_loc=(0.0, 0.0, 0.06), focus_dist=0.68)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "turf_slab_layered.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", "turf_slab_layered_preview.png")
    bpy.ops.render.render(write_still=True)
    print("Done turf_slab_layered.")


def build_turf_putting_green():
    rng = random.Random(803)
    scene = kit.setup_scene(collections=("Turf_Soil_Pad", "Turf_Blades", "Garden_Ground", "Studio_Rig"), samples=96)

    half = 0.25
    pad_h = 0.022
    mesh_s = bpy.data.meshes.new("Turf_Putting_Pad_Mesh")
    obj_s = bpy.data.objects.new("Turf_Putting_Pad", mesh_s)
    bpy.data.collections["Turf_Soil_Pad"].objects.link(obj_s)
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0)
    for v in bm_s.verts:
        v.co.x *= half * 2.0
        v.co.y *= half * 2.0
        v.co.z = (v.co.z + 0.5) * pad_h
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    obj_s.data.materials.append(
        kit.build_organic_mat("Mat_TurfPut_Thatch", (0.014, 0.055, 0.008), (0.028, 0.095, 0.015), rough=0.88, sss=0.0, noise_scale=80.0, bump_str=0.55)
    )

    mesh_b = bpy.data.meshes.new("Turf_Putting_Blades_Mesh")
    obj_b = bpy.data.objects.new("Turf_Putting_Blades", mesh_b)
    bpy.data.collections["Turf_Blades"].objects.link(obj_b)
    bm_b = bmesh.new()
    uv_l = bm_b.loops.layers.uv.new("UVMap")
    col_l = bm_b.verts.layers.float_color.new("LeafData")

    # 9500 ultra-dense short manicured blades with alternating mowed stripe lean (+Y vs -Y)
    stripe_w = 0.10
    for _ in range(9500):
        bx = rng.uniform(-half + 0.006, half - 0.006)
        by = rng.uniform(-half + 0.006, half - 0.006)
        stripe_idx = int((bx + half) / stripe_w)
        lean_y = 1.0 if (stripe_idx % 2 == 0) else -1.0
        lean = Vector((rng.uniform(-0.12, 0.12), lean_y, 0.0)).normalized()
        add_blade_oriented(
            bm_b, uv_l, col_l, Vector((bx, by, pad_h - 0.002)),
            Vector((0, 0, 1)), lean, rng.uniform(0.020, 0.028), rng.uniform(0.0024, 0.0036), rng.uniform(0.45, 0.68), rng.random()
        )

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    obj_b.data.materials.append(kit.build_leaf_shader("Mat_TurfPut_Leaf", (0.025, 0.145, 0.020), (0.065, 0.240, 0.030)))

    kit.build_garden_ground(rng, chip_count=800, pebble_count=4)
    # Remove any bark chips that landed inside the putting green pad footprint
    chips_obj = bpy.data.objects.get("Bark_Mulch_Chips")
    if chips_obj:
        bm_c = bmesh.new()
        bm_c.from_mesh(chips_obj.data)
        to_del = [v for v in bm_c.verts if abs(v.co.x) < half + 0.03 and abs(v.co.y) < half + 0.03]
        if to_del:
            bmesh.ops.delete(bm_c, geom=to_del, context='VERTS')
        bm_c.to_mesh(chips_obj.data)
        bm_c.free()

    kit.setup_lighting_and_camera(cam_loc=(0.04, -0.58, 0.36), target_loc=(0.0, 0.0, 0.02), focus_dist=0.68)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "turf_putting_green.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", "turf_putting_green_preview.png")
    bpy.ops.render.render(write_still=True)
    print("Done turf_putting_green.")


if __name__ == "__main__":
    build_turf_roll()
    build_turf_slab_layered()
    build_turf_putting_green()
