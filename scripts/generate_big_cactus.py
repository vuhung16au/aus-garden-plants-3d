"""
Generate Big Architectural Columnar Cactus (Cereus repandus) in Blender 5.x,
save blends/big_cactus.blend, and render renders/big_cactus_preview.png.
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

rng = random.Random(1004)
scene = kit.setup_scene(collections=("Cactus_Body", "Cactus_Spines", "Garden_Ground", "Studio_Rig"), samples=96)

mesh_b = bpy.data.meshes.new("Cactus_Body_Mesh")
obj_b = bpy.data.objects.new("Cactus_Body", mesh_b)
bpy.data.collections["Cactus_Body"].objects.link(obj_b)
bm_b = bmesh.new()

mesh_s = bpy.data.meshes.new("Cactus_Spines_Mesh")
obj_s = bpy.data.objects.new("Cactus_Spines", mesh_s)
bpy.data.collections["Cactus_Spines"].objects.link(obj_s)
bm_s = bmesh.new()


def add_ribbed_column(pts, r_base, r_top, n_ribs=7, fixed_rt=None):
    n_ring = n_ribs * 4  # crest, slope, valley, slope
    rings = []
    for i, p in enumerate(pts):
        u = i / max(1, len(pts) - 1)
        tan = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else (p - pts[i - 1]).normalized()
        if fixed_rt is not None:
            rt = (fixed_rt - tan * fixed_rt.dot(tan)).normalized()
        else:
            rt = tan.cross(Vector((1, 0, 0)) if abs(tan.z) > 0.9 else Vector((0, 0, 1))).normalized()
        fw = rt.cross(tan).normalized()
        # Rounded dome taper at very top
        dome = math.sin(math.pi * min(0.5, (1.0 - u) * 5.0)) if u > 0.9 else 1.0
        base_r = (r_base * (1 - u) + r_top * u) * dome
        ring = []
        for k in range(n_ring):
            ang = 2 * math.pi * k / n_ring
            # Ribbed star cross-section!
            rib_wave = 1.0 + 0.16 * math.cos(n_ribs * ang)
            rad = base_r * rib_wave
            pos = p + (rt * math.cos(ang) + fw * math.sin(ang)) * rad
            ring.append(bm_b.verts.new(pos))
            # Spine clusters on rib crests (k % 4 == 0)
            if (k % 4 == 0) and (i % 2 == 1) and u > 0.06 and u < 0.96:
                crest_dir = (rt * math.cos(ang) + fw * math.sin(ang)).normalized()
                for sp in range(5):
                    sd = (crest_dir + Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.4)))).normalized()
                    st = crest_dir.cross(Vector((0, 0, 1)))
                    st = Vector((1, 0, 0)) if st.length < 1e-4 else st.normalized()
                    v0 = bm_s.verts.new(pos - st * 0.0007)
                    v1 = bm_s.verts.new(pos + st * 0.0007)
                    v2 = bm_s.verts.new(pos + sd * rng.uniform(0.016, 0.028))
                    bm_s.faces.new((v0, v1, v2))
        rings.append(ring)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            f = bm_b.faces.new((a[k], a[k2], b[k2], b[k]))
            f.smooth = True
    # Cap top
    v_top = bm_b.verts.new(pts[-1] + Vector((0, 0, r_top * 0.25)))
    for k in range(n_ring):
        k2 = (k + 1) % n_ring
        f = bm_b.faces.new((rings[-1][k], rings[-1][k2], v_top))
        f.smooth = True


# Main central column + 3 curved side arms
main_pts = [Vector((0.02 * math.sin(i * 0.2), 0, -0.02 + 1.85 * i / 20.0)) for i in range(21)]
add_ribbed_column(main_pts, 0.095, 0.075, n_ribs=7)

arm_specs = [
    (0.45, 0.0, 0.85, 0.068),
    (0.68, 2.2, 0.72, 0.062),
    (0.82, 4.3, 0.62, 0.058),
]
for z_frac, az, a_len, a_rad in arm_specs:
    z0 = 1.85 * z_frac
    dxy = Vector((math.cos(az), math.sin(az), 0))
    pts = []
    for k in range(13):
        u = k / 12.0
        # Sweep horizontally out then curve straight up!
        horiz = 0.24 * math.sin(min(math.pi * 0.5, u * math.pi * 0.9))
        vert = a_len * (u ** 1.35)
        pts.append(Vector((dxy.x * (0.06 + horiz), dxy.y * (0.06 + horiz), z0 + vert)))
    add_ribbed_column(pts, a_rad, a_rad * 0.85, n_ribs=6, fixed_rt=Vector((-math.sin(az), math.cos(az), 0.0)))

for b_obj, m_obj in [(bm_b, mesh_b), (bm_s, mesh_s)]:
    bmesh.ops.recalc_face_normals(b_obj, faces=b_obj.faces)
    b_obj.to_mesh(m_obj)
    b_obj.free()

kit.build_garden_ground(rng, chip_count=1600, pebble_count=12)
obj_b.data.materials.append(kit.build_organic_mat("Mat_Cactus_Skin", (0.06, 0.16, 0.05), (0.14, 0.26, 0.10), rough=0.45, sss=0.14, noise_scale=28.0, bump_str=0.15))
obj_s.data.materials.append(kit.build_organic_mat("Mat_Cactus_Spine", (0.76, 0.68, 0.44), (0.92, 0.86, 0.68), rough=0.55))

kit.setup_lighting_and_camera(cam_loc=(0.22, -3.55, 1.35), target_loc=(0.0, 0.0, 0.95), focus_dist=3.50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", "big_cactus.blend"))
scene.render.filepath = os.path.join(REPO_ROOT, "renders", "big_cactus_preview.png")
bpy.ops.render.render(write_still=True)
print("Done Big Cactus.")
