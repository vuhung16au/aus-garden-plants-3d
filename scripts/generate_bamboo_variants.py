"""
Generate 5 screening Bamboo varieties popular in Sydney/NSW in Blender 5.x:
  1. bamboo_gracilis   - Slender Weaver's (Bambusa textilis 'Gracilis')
  2. bamboo_goldstripe - Goldstripe / Alphonse Karr (Bambusa multiplex 'Alphonse Karr')
  3. bamboo_black      - Timor Black (Bambusa lako)
  4. bamboo_ghost      - Ghost / Blue Bamboo (Dendrocalamus minor 'Amoenus')
  5. bamboo_gold       - Golden Bamboo (Phyllostachys aurea / Bambusa vulgaris)

Run:
    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/generate_bamboo_variants.py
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
    "bamboo_gracilis": {
        "culms": 13, "h_min": 2.3, "h_max": 3.0, "r_base": 0.020, "branch_start": 0.38,
        "culm_a": (0.12, 0.24, 0.03), "culm_b": (0.24, 0.34, 0.06), "striped": False,
        "leaf_a": (0.04, 0.17, 0.02), "leaf_b": (0.11, 0.30, 0.035), "leaf_scale": 1.0,
    },
    "bamboo_goldstripe": {
        "culms": 14, "h_min": 1.8, "h_max": 2.5, "r_base": 0.018, "branch_start": 0.22,
        "culm_a": (0.72, 0.52, 0.05), "culm_b": (0.14, 0.32, 0.03), "striped": True,
        "leaf_a": (0.04, 0.16, 0.02), "leaf_b": (0.10, 0.28, 0.03), "leaf_scale": 0.90,
    },
    "bamboo_black": {
        "culms": 10, "h_min": 2.4, "h_max": 3.2, "r_base": 0.028, "branch_start": 0.42,
        "culm_a": (0.025, 0.018, 0.015), "culm_b": (0.09, 0.055, 0.035), "striped": False,
        "leaf_a": (0.03, 0.15, 0.02), "leaf_b": (0.08, 0.26, 0.03), "leaf_scale": 1.20,
    },
    "bamboo_ghost": {
        "culms": 10, "h_min": 2.3, "h_max": 3.1, "r_base": 0.028, "branch_start": 0.40,
        "culm_a": (0.28, 0.38, 0.34), "culm_b": (0.48, 0.58, 0.52), "striped": False,
        "leaf_a": (0.04, 0.18, 0.03), "leaf_b": (0.10, 0.29, 0.05), "leaf_scale": 1.35,
    },
    "bamboo_gold": {
        "culms": 12, "h_min": 2.1, "h_max": 2.8, "r_base": 0.024, "branch_start": 0.30,
        "culm_a": (0.58, 0.44, 0.04), "culm_b": (0.82, 0.65, 0.08), "striped": False,
        "leaf_a": (0.05, 0.18, 0.02), "leaf_b": (0.13, 0.32, 0.035), "leaf_scale": 1.05,
    },
}


def build_bamboo(slug: str, cfg: dict):
    rng = random.Random(1200 + sum(ord(c) for c in slug))
    scene = kit.setup_scene(collections=("Bamboo_Culms", "Bamboo_Leaves", "Garden_Ground", "Studio_Rig"), samples=96)

    mesh_c = bpy.data.meshes.new("Bamboo_Culms_Mesh")
    obj_c = bpy.data.objects.new("Bamboo_Culms", mesh_c)
    bpy.data.collections["Bamboo_Culms"].objects.link(obj_c)
    bm_c = bmesh.new()
    uv_c = bm_c.loops.layers.uv.new("UVMap")

    leaf_sites = []

    def add_culm(orig, lean_dir, height, r_base, n_nodes=14):
        n_r = 10
        rings = []
        for i in range(n_nodes + 1):
            t = i / float(n_nodes)
            p = orig + lean_dir * (0.28 * (t ** 1.6)) + Vector((0, 0, height * t))
            rad = r_base * (1.0 - 0.55 * t)
            if 0 < i < n_nodes:
                for off_z, r_mul in [(-0.004, 1.0), (0.0, 1.14), (0.004, 1.0)]:
                    pz = p + Vector((0, 0, off_z))
                    rings.append(([bm_c.verts.new(pz + Vector((math.cos(2 * math.pi * k / n_r), math.sin(2 * math.pi * k / n_r), 0)) * (rad * r_mul)) for k in range(n_r)], t))
            else:
                rings.append(([bm_c.verts.new(p + Vector((math.cos(2 * math.pi * k / n_r), math.sin(2 * math.pi * k / n_r), 0)) * rad) for k in range(n_r)], t))

            if t > cfg["branch_start"]:
                for _ in range(rng.randint(2, 4)):
                    ba = rng.uniform(0, 6.28)
                    blen = rng.uniform(0.22, 0.42) * (1.15 - 0.4 * t)
                    bd = Vector((math.cos(ba) * 0.72, math.sin(ba) * 0.72, rng.uniform(0.35, 0.72))).normalized()
                    bpts = [p + bd * (blen * s / 3.0) + Vector((0, 0, -0.04 * (s / 3.0) ** 2)) for s in range(4)]
                    b_rings = []
                    for s, bp in enumerate(bpts):
                        br = 0.0022 * (1.0 - 0.5 * s / 3.0)
                        rt = bd.cross(Vector((0, 0, 1))).normalized()
                        up = rt.cross(bd).normalized()
                        b_rings.append([bm_c.verts.new(bp + (rt * math.cos(2 * math.pi * k / 4) + up * math.sin(2 * math.pi * k / 4)) * br) for k in range(4)])
                    for s in range(3):
                        for k in range(4):
                            k2 = (k + 1) % 4
                            f = bm_c.faces.new((b_rings[s][k], b_rings[s][k2], b_rings[s + 1][k2], b_rings[s + 1][k]))
                            f.smooth = True
                    leaf_sites.append((bpts[2], bd))
                    leaf_sites.append((bpts[3], bd))

        for i in range(len(rings) - 1):
            a, t0 = rings[i]
            b, t1 = rings[i + 1]
            for k in range(n_r):
                k2 = (k + 1) % n_r
                f = bm_c.faces.new((a[k], a[k2], b[k2], b[k]))
                f.smooth = True
                for loop, uv in zip(f.loops, [(k / n_r, t0), ((k + 1) / n_r, t0), ((k + 1) / n_r, t1), (k / n_r, t1)]):
                    loop[uv_c].uv = uv

    for c_i in range(cfg["culms"]):
        az = 2 * math.pi * c_i / cfg["culms"] + rng.uniform(-0.2, 0.2)
        r0 = rng.uniform(0.02, 0.15)
        orig = Vector((r0 * math.cos(az), r0 * math.sin(az), -0.01))
        add_culm(orig, Vector((math.cos(az), math.sin(az), 0.0)), rng.uniform(cfg["h_min"], cfg["h_max"]), cfg["r_base"] * rng.uniform(0.85, 1.15))

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    bm_c.to_mesh(mesh_c)
    bm_c.free()

    mesh_l = bpy.data.meshes.new("Bamboo_Leaves_Mesh")
    obj_l = bpy.data.objects.new("Bamboo_Leaves", mesh_l)
    bpy.data.collections["Bamboo_Leaves"].objects.link(obj_l)
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    col_l = bm_l.verts.layers.float_color.new("LeafData")

    sc = cfg["leaf_scale"]
    for pos, bdir in leaf_sites:
        for _ in range(6):
            la = rng.uniform(0, 6.28)
            ld = (bdir * 0.45 + Vector((math.cos(la) * 0.75, math.sin(la) * 0.75, rng.uniform(-0.35, 0.25)))).normalized()
            side = ld.cross(Vector((0, 0, 1)))
            side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
            ln, wd = rng.uniform(0.08, 0.13) * sc, rng.uniform(0.012, 0.018) * sc
            v0 = bm_l.verts.new(pos)
            v1l = bm_l.verts.new(pos + ld * (ln * 0.42) - side * (wd * 0.5))
            v1r = bm_l.verts.new(pos + ld * (ln * 0.42) + side * (wd * 0.5))
            v2 = bm_l.verts.new(pos + ld * ln - Vector((0, 0, 0.015)))
            lr = rng.random()
            for v in (v0, v1l, v1r, v2):
                v[col_l] = (lr, 0.5, 0.0, 1.0)
            f = bm_l.faces.new((v0, v1r, v2, v1l))
            f.smooth = True
            for loop, uv in zip(f.loops, [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]):
                loop[uv_l].uv = uv

    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
    bm_l.to_mesh(mesh_l)
    bm_l.free()

    kit.build_garden_ground(rng, chip_count=2000, pebble_count=8)

    if cfg["striped"]:
        mat_c = bpy.data.materials.new(f"Mat_{slug}_Culm")
        mat_c.use_nodes = True
        nt = mat_c.node_tree
        bsdf = kit.get_principled(nt)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'X'
        wv.inputs["Scale"].default_value = 9.0
        nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.65
        ramp.color_ramp.elements[0].color = (*cfg["culm_a"], 1.0)
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = (*cfg["culm_b"], 1.0)
        nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        kit.set_sock(bsdf, "Roughness", 0.34)
        obj_c.data.materials.append(mat_c)
    else:
        obj_c.data.materials.append(kit.build_organic_mat(f"Mat_{slug}_Culm", cfg["culm_a"], cfg["culm_b"], rough=0.35))

    obj_l.data.materials.append(kit.build_leaf_shader(f"Mat_{slug}_Leaf", cfg["leaf_a"], cfg["leaf_b"]))

    kit.setup_lighting_and_camera(cam_loc=(0.25, -4.55, 1.80), target_loc=(0.0, 0.0, 1.40), focus_dist=4.50)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO_ROOT, "blends", f"{slug}.blend"))
    scene.render.filepath = os.path.join(REPO_ROOT, "renders", f"{slug}_preview.png")
    bpy.ops.render.render(write_still=True)
    print(f"Done {slug}.")


if __name__ == "__main__":
    for slug, cfg in VARIANTS.items():
        build_bamboo(slug, cfg)
