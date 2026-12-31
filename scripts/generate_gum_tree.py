"""
Corymbia aparrerinja (Central Australian Ghost Gum) Photorealistic Generator for Blender.

Matches the botanical structure, chalky white bark, lacy pendulous olive foliage,
ironstone red-earth foreground, mulga scrub background, and golden-hour sky of
1920px-Corymbia_aparrerinja.jpg.

Compatible with Blender 4.x and 5.3+.
Can be run directly inside Blender's Scripting workspace, or headlessly:
    blender --background --python generate_gum_tree.py -- \
        --save-blend corymbia_aparrerinja.blend \
        --render preview.png \
        --samples 64
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


# ==============================================================================
# HELPERS & CLI
# ==============================================================================

HERO_COL_NAME = "Corymbia_aparrerinja_Hero"
ENV_COL_NAME = "Outback_Environment"
PROTO_COL_NAME = "Corymbia_Prototypes"


def parse_cli_args():
    if "--" not in sys.argv:
        return argparse.Namespace(save_blend=None, render=None, samples=64, res=1200)
    argv = sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser(description="Generate Corymbia aparrerinja Ghost Gum scene.")
    parser.add_argument("--save-blend", type=str, default=None)
    parser.add_argument("--render", type=str, default=None)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--res", type=int, default=1200)
    return parser.parse_args(argv)


def ensure_node_tree(mat):
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    return mat.node_tree


def set_input_safe(node, names, value):
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return sock
    return None


def get_enum_identifiers(rna_struct, prop_name):
    prop = rna_struct.bl_rna.properties.get(prop_name)
    if prop is None:
        return []
    return [item.identifier for item in prop.enum_items]


def find_layer_collection(layer_col, target_name):
    if layer_col.name == target_name:
        return layer_col
    for child in layer_col.children:
        found = find_layer_collection(child, target_name)
        if found is not None:
            return found
    return None


def reset_scene():
    # Remove any prior generated collections & starter objects
    for cname in (HERO_COL_NAME, ENV_COL_NAME, PROTO_COL_NAME, "NSW_Gum_Tree_Scene"):
        col = bpy.data.collections.get(cname)
        if col is not None:
            for obj in list(col.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(col)

    for obj_name in ("Cube", "Light", "Camera"):
        obj = bpy.data.objects.get(obj_name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)

    # Clear unused datablocks cleanly
    for block_store in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.cameras, bpy.data.lights):
        for blk in list(block_store):
            if blk.users == 0:
                block_store.remove(blk)

    hero_col = bpy.data.collections.new(HERO_COL_NAME)
    env_col = bpy.data.collections.new(ENV_COL_NAME)
    proto_col = bpy.data.collections.new(PROTO_COL_NAME)
    bpy.context.scene.collection.children.link(hero_col)
    bpy.context.scene.collection.children.link(env_col)
    bpy.context.scene.collection.children.link(proto_col)

    # Exclude prototype collection from active view layer so originals never render at origin
    lc = find_layer_collection(bpy.context.view_layer.layer_collection, PROTO_COL_NAME)
    if lc is not None:
        lc.exclude = True

    return hero_col, env_col, proto_col


# ==============================================================================
# GROUND HEIGHT FUNCTION (Shared across tree collar, rocks, grass & scrub)
# ==============================================================================

def ground_height(x, y):
    # Subtle slope upward to the right foreground & gentle Outback ridge in back
    dist = math.hypot(x, y)
    collar_flatten = min(max((dist - 0.85) / 2.6, 0.0), 1.0)
    right_rise = max(0.0, (x - 1.5)) * 0.055 * min(max(1.0 - abs(y) / 38.0, 0.2), 1.0)
    right_rise = min(right_rise, 1.35)
    roll = (
        0.16 * math.sin(x * 0.13 + 0.4) * math.cos(y * 0.11 - 0.2)
        + 0.08 * math.sin(x * 0.34 - y * 0.22)
    )
    ridge = 0.0
    if y > 16.0:
        t = min((y - 16.0) / 36.0, 1.0)
        ridge = t * t * (1.2 + 0.55 * math.sin(x * 0.08 + 1.0))
    return (right_rise + roll + ridge) * collar_flatten


# ==============================================================================
# 1. MATERIALS
# ==============================================================================

def create_white_bark_material():
    """Powdery chalk-white Corymbia aparrerinja (Ghost Gum) bark."""
    mat = bpy.data.materials.new(name="Corymbia_White_Bark")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)
    set_input_safe(bsdf, ["Roughness"], 0.90)
    set_input_safe(bsdf, ["Specular IOR Level", "Specular"], 0.14)
    set_input_safe(bsdf, ["Diffuse Roughness"], 0.65)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1040, 0)

    # Broad subtle mottling (powdery cream-ivory to soft cool-grey shedding patches)
    map_macro = nodes.new("ShaderNodeMapping")
    map_macro.location = (-840, 220)
    map_macro.inputs["Scale"].default_value = (1.1, 1.1, 0.55)
    links.new(tex_coord.outputs["Object"], map_macro.inputs["Vector"])

    noise_macro = nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-600, 240)
    noise_macro.inputs["Scale"].default_value = 2.6
    noise_macro.inputs["Detail"].default_value = 8.0
    noise_macro.inputs["Roughness"].default_value = 0.62
    noise_macro.inputs["Distortion"].default_value = 0.45
    links.new(map_macro.outputs["Vector"], noise_macro.inputs["Vector"])

    # Faint fine chalky grain + peeling edge specks
    noise_micro = nodes.new("ShaderNodeTexNoise")
    noise_micro.location = (-600, -180)
    noise_micro.inputs["Scale"].default_value = 28.0
    noise_micro.inputs["Detail"].default_value = 10.0
    noise_micro.inputs["Roughness"].default_value = 0.72
    links.new(tex_coord.outputs["Object"], noise_micro.inputs["Vector"])

    # Color ramp: chalky warm ivory with subtle buff-grey shedding marks (calibrated for golden sun)
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 240)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.22
    cr.elements[0].color = (0.58, 0.54, 0.48, 1.0)  # Weathered warm-grey patch
    cr.elements[1].position = 0.78
    cr.elements[1].color = (0.86, 0.83, 0.77, 1.0)  # Warm chalk-white powder
    mid = cr.elements.new(0.48)
    mid.color = (0.74, 0.71, 0.65, 1.0)             # Creamy ivory
    links.new(noise_macro.outputs["Fac"], ramp.inputs["Fac"])

    # Ambient occlusion darkening in branch fork crevices for realistic 3D relief
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-300, 480)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.65

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-60, 480)
    ao_ramp.color_ramp.elements[0].position = 0.12
    ao_ramp.color_ramp.elements[0].color = (0.52, 0.47, 0.42, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.90
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    ao_mix = nodes.new("ShaderNodeMix")
    ao_mix.location = (180, 280)
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.78
    links.new(ramp.outputs["Color"], ao_mix.inputs[6])
    links.new(ao_ramp.outputs["Color"], ao_mix.inputs[7])

    # Subtle red Outback dust splash at very base collar (0.0 -> 0.30 m only)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, 520)
    links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])

    dust_range = nodes.new("ShaderNodeMapRange")
    dust_range.location = (-580, 520)
    dust_range.clamp = True
    dust_range.inputs["From Min"].default_value = -0.05
    dust_range.inputs["From Max"].default_value = 0.35
    dust_range.inputs["To Min"].default_value = 0.48
    dust_range.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Z"], dust_range.inputs["Value"])

    dust_mix = nodes.new("ShaderNodeMix")
    dust_mix.location = (430, 260)
    dust_mix.data_type = "RGBA"
    dust_mix.inputs[7].default_value = (0.40, 0.21, 0.10, 1.0)
    links.new(dust_range.outputs["Result"], dust_mix.inputs[0])
    links.new(ao_mix.outputs[2], dust_mix.inputs[6])
    links.new(dust_mix.outputs[2], bsdf.inputs["Base Color"])

    # Fine chalky bark bump
    bump_math = nodes.new("ShaderNodeMath")
    bump_math.location = (-160, -160)
    bump_math.operation = "MULTIPLY_ADD"
    bump_math.inputs[1].default_value = 0.50
    links.new(noise_macro.outputs["Fac"], bump_math.inputs[0])
    links.new(noise_micro.outputs["Fac"], bump_math.inputs[2])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (380, -160)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.022
    links.new(bump_math.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_foliage_material(name="Corymbia_Foliage", dark_col=(0.045, 0.052, 0.015, 1.0),
                            mid_col=(0.105, 0.112, 0.030, 1.0), light_col=(0.205, 0.190, 0.048, 1.0),
                            translucent_fac=0.26):
    """Golden-hour olive-green eucalyptus foliage with realistic backlit translucency."""
    mat = bpy.data.materials.new(name=name)
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (360, 120)
    set_input_safe(bsdf, ["Roughness"], 0.52)
    set_input_safe(bsdf, ["Specular IOR Level", "Specular"], 0.28)
    set_input_safe(bsdf, ["Subsurface Weight"], 0.18)
    set_input_safe(bsdf, ["Subsurface Scale"], 0.02)

    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    translucent.location = (360, -180)

    mix_shader = nodes.new("ShaderNodeMixShader")
    mix_shader.location = (660, 20)
    mix_shader.inputs["Factor"].default_value = translucent_fac

    obj_info = nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-560, 180)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-560, -80)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-340, -80)
    noise.inputs["Scale"].default_value = 0.65
    noise.inputs["Detail"].default_value = 3.0
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Combine per-instance random & spatial noise
    var = nodes.new("ShaderNodeMath")
    var.location = (-120, 80)
    var.operation = "MULTIPLY_ADD"
    var.inputs[1].default_value = 0.55
    links.new(obj_info.outputs["Random"], var.inputs[0])
    links.new(noise.outputs["Fac"], var.inputs[2])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (80, 120)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.18
    cr.elements[0].color = dark_col
    cr.elements[1].position = 0.88
    cr.elements[1].color = light_col
    mid = cr.elements.new(0.52)
    mid.color = mid_col

    links.new(var.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Slightly warmer olive-gold translucency for golden-hour backlighting
    trans_tint = nodes.new("ShaderNodeMix")
    trans_tint.location = (100, -180)
    trans_tint.data_type = "RGBA"
    trans_tint.blend_type = "MULTIPLY"
    trans_tint.inputs[0].default_value = 0.55
    trans_tint.inputs[7].default_value = (1.15, 1.05, 0.55, 1.0)
    links.new(ramp.outputs["Color"], trans_tint.inputs[6])
    links.new(trans_tint.outputs[2], translucent.inputs["Color"])

    links.new(bsdf.outputs["BSDF"], mix_shader.inputs[1])
    links.new(translucent.outputs["BSDF"], mix_shader.inputs[2])
    links.new(mix_shader.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_twig_material():
    mat = bpy.data.materials.new(name="Corymbia_Twig")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_input_safe(bsdf, ["Base Color"], (0.28, 0.23, 0.15, 1.0))
    set_input_safe(bsdf, ["Roughness"], 0.90)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gumnut_material():
    mat = bpy.data.materials.new(name="Corymbia_Gumnut")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_input_safe(bsdf, ["Base Color"], (0.28, 0.21, 0.13, 1.0))
    set_input_safe(bsdf, ["Roughness"], 0.82)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_red_earth_material():
    """Central Australian red-ochre desert soil with fallen leaf litter & grit."""
    mat = bpy.data.materials.new(name="Outback_Red_Earth")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)
    set_input_safe(bsdf, ["Roughness"], 0.94)
    set_input_safe(bsdf, ["Specular IOR Level", "Specular"], 0.16)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-780, 0)

    noise_broad = nodes.new("ShaderNodeTexNoise")
    noise_broad.location = (-500, 180)
    noise_broad.inputs["Scale"].default_value = 0.28
    noise_broad.inputs["Detail"].default_value = 7.0
    noise_broad.inputs["Roughness"].default_value = 0.68
    links.new(tex_coord.outputs["Object"], noise_broad.inputs["Vector"])

    noise_litter = nodes.new("ShaderNodeTexNoise")
    noise_litter.location = (-500, -140)
    noise_litter.inputs["Scale"].default_value = 6.5
    noise_litter.inputs["Detail"].default_value = 10.0
    noise_litter.inputs["Roughness"].default_value = 0.82
    links.new(tex_coord.outputs["Object"], noise_litter.inputs["Vector"])

    noise_grit = nodes.new("ShaderNodeTexNoise")
    noise_grit.location = (-500, -380)
    noise_grit.inputs["Scale"].default_value = 34.0
    noise_grit.inputs["Detail"].default_value = 8.0
    links.new(tex_coord.outputs["Object"], noise_grit.inputs["Vector"])

    mix_col = nodes.new("ShaderNodeMath")
    mix_col.location = (-220, 140)
    mix_col.operation = "MULTIPLY_ADD"
    mix_col.inputs[1].default_value = 0.45
    links.new(noise_litter.outputs["Fac"], mix_col.inputs[0])
    links.new(noise_broad.outputs["Fac"], mix_col.inputs[2])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (60, 160)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.28
    cr.elements[0].color = (0.12, 0.052, 0.022, 1.0)   # Deep iron-oxide soil & mulch
    cr.elements[1].position = 0.88
    cr.elements[1].color = (0.36, 0.165, 0.062, 1.0)   # Warm red-ochre Outback earth
    e1 = cr.elements.new(0.56)
    e1.color = (0.23, 0.105, 0.038, 1.0)               # Rusty terracotta dirt
    links.new(mix_col.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump_sum = nodes.new("ShaderNodeMath")
    bump_sum.location = (-160, -220)
    bump_sum.operation = "MULTIPLY_ADD"
    bump_sum.inputs[1].default_value = 0.55
    links.new(noise_litter.outputs["Fac"], bump_sum.inputs[0])
    links.new(noise_grit.outputs["Fac"], bump_sum.inputs[2])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -200)
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.045
    links.new(bump_sum.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_ironstone_material():
    mat = bpy.data.materials.new(name="Outback_Ironstone")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)
    set_input_safe(bsdf, ["Roughness"], 0.88)
    set_input_safe(bsdf, ["Specular IOR Level", "Specular"], 0.22)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-600, 0)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-360, 80)
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-60, 120)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.25
    cr.elements[0].color = (0.11, 0.048, 0.028, 1.0)
    cr.elements[1].position = 0.80
    cr.elements[1].color = (0.34, 0.145, 0.072, 1.0)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (60, -140)
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.03
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_dry_grass_material():
    mat = bpy.data.materials.new(name="Outback_Dry_Grass")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_input_safe(bsdf, ["Roughness"], 0.72)
    set_input_safe(bsdf, ["Specular IOR Level", "Specular"], 0.20)

    obj_info = nodes.new("ShaderNodeObjectInfo")
    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.28, 0.20, 0.085, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.48, 0.36, 0.16, 1.0)
    links.new(obj_info.outputs["Random"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_mulga_bark_material():
    mat = bpy.data.materials.new(name="Outback_Mulga_Bark")
    tree = ensure_node_tree(mat)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_input_safe(bsdf, ["Base Color"], (0.14, 0.11, 0.08, 1.0))
    set_input_safe(bsdf, ["Roughness"], 0.92)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# 2. SMOOTH CATMULL-ROM BRANCH TUBE BUILDER (Parallel Transport Frames)
# ==============================================================================

def catmull_rom_chain(points, radii, samples_per_seg=5):
    """Interpolate smooth 3D centerline points and radii using Catmull-Rom splines."""
    n = len(points)
    if n < 2:
        return [Vector(points[0])], [radii[0]]
    pts = [Vector(p) for p in points]
    rads = list(radii)

    # Phantom endpoints
    p_ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    r_ext = [rads[0] + (rads[0] - rads[1])] + rads + [rads[-1] + (rads[-1] - rads[-2])]

    out_pts = []
    out_rads = []
    for i in range(n - 1):
        p0, p1, p2, p3 = p_ext[i], p_ext[i + 1], p_ext[i + 2], p_ext[i + 3]
        r0, r1, r2, r3 = r_ext[i], r_ext[i + 1], r_ext[i + 2], r_ext[i + 3]
        steps = samples_per_seg if i < n - 2 else samples_per_seg + 1
        for s in range(steps):
            if i < n - 2 and s == steps:
                continue
            t = s / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            rad = 0.5 * (
                (2.0 * r1)
                + (-r0 + r2) * t
                + (2.0 * r0 - 5.0 * r1 + 4.0 * r2 - r3) * t2
                + (-r0 + 3.0 * r1 - 3.0 * r2 + r3) * t3
            )
            out_pts.append(pos)
            out_rads.append(max(rad, 0.0035))
    return out_pts, out_rads


def add_tube_to_bmesh(bm, points, radii, radial_segs=8, samples_per_seg=4, mat_index=0, cap_tip=True):
    """Add a smooth twist-free tube along control points using parallel transport."""
    c_pts, c_rads = catmull_rom_chain(points, radii, samples_per_seg=samples_per_seg)
    if len(c_pts) < 2:
        return

    tangents = []
    for i in range(len(c_pts)):
        if i == 0:
            t = c_pts[1] - c_pts[0]
        elif i == len(c_pts) - 1:
            t = c_pts[-1] - c_pts[-2]
        else:
            t = c_pts[i + 1] - c_pts[i - 1]
        if t.length < 1e-6:
            t = Vector((0.0, 0.0, 1.0))
        tangents.append(t.normalized())

    # Initial frame
    up = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.92 else Vector((1.0, 0.0, 0.0))
    normal = tangents[0].cross(up).normalized()
    binormal = tangents[0].cross(normal).normalized()

    rings = []
    for i, (pos, rad, tang) in enumerate(zip(c_pts, c_rads, tangents)):
        if i > 0:
            rot_q = tangents[i - 1].rotation_difference(tang)
            normal = (rot_q @ normal).normalized()
            binormal = tang.cross(normal).normalized()

        ring = []
        for s in range(radial_segs):
            ang = (2.0 * math.pi * s) / radial_segs
            offset = (normal * math.cos(ang) + binormal * math.sin(ang)) * rad
            ring.append(bm.verts.new(pos + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_index
            f.smooth = True

    if cap_tip:
        tip = bm.faces.new(rings[-1])
        tip.material_index = mat_index
        tip.smooth = True


# ==============================================================================
# 3. CORYMBIA APPARERINJA 5-LEVEL CROOKED BRANCH ARCHITECTURE
# ==============================================================================

def make_crooked_path(start, end, rng, bend_amp=0.22, n_pts=4, upward_bias=0.0):
    """Create a sinuous, organically bent branch centerline between start and end."""
    delta = end - start
    length = delta.length
    if length < 1e-4:
        return [start, end]
    dir_v = delta.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(dir_v.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = dir_v.cross(ref).normalized()
    v = dir_v.cross(u).normalized()

    pts = [start.copy()]
    # Smooth alternating elbow wiggle characteristic of Ghost Gum limbs
    phase = rng.uniform(0.0, 2.0 * math.pi)
    for i in range(1, n_pts - 1):
        t = i / (n_pts - 1)
        envelope = math.sin(t * math.pi)
        w1 = math.sin(t * math.pi * rng.uniform(1.4, 2.2) + phase) * bend_amp * length * envelope
        w2 = rng.uniform(-0.55, 0.55) * bend_amp * length * envelope
        arch = upward_bias * length * envelope
        p = start.lerp(end, t) + u * w1 + v * w2 + Vector((0.0, 0.0, arch))
        pts.append(p)
    pts.append(end.copy())
    return pts


def build_ghost_gum(hero_col, bark_mat):
    """
    Build the iconic tall chalk-white Corymbia aparrerinja closely matching
    1920px-Corymbia_aparrerinja.jpg with Orders 0..4 crooked limbs & twigs.
    """
    rng = random.Random(2026)
    bm = bmesh.new()
    canopy_twigs = []  # (p_start, p_end, order, weight)

    def register_branch(points, radii, order, radial_segs=8, samples_per_seg=4):
        add_tube_to_bmesh(bm, points, radii, radial_segs=radial_segs, samples_per_seg=samples_per_seg, mat_index=0)
        if order >= 3:
            for i in range(len(points) - 1):
                w = 1.0 if order == 4 else 0.58
                canopy_twigs.append((Vector(points[i]), Vector(points[i + 1]), order, w))

    # --- ORDER 0 + 1C CONTINUOUS: Seamless stately trunk flowing straight into central-left stem ---
    trunk_pts = [
        Vector((0.00, 0.00, -0.35)),
        Vector((0.00, 0.00, 0.00)),
        Vector((-0.02, 0.01, 0.55)),
        Vector((-0.03, 0.02, 1.45)),
        Vector((0.02, -0.01, 2.55)),
        Vector((0.00, 0.00, 3.60)),
        Vector((-0.04, 0.00, 4.30)),
        Vector((-0.18, -0.04, 4.98)),
        Vector((-0.26, -0.02, 5.78)),
        Vector((-0.15, 0.05, 6.65)),
    ]
    trunk_rads = [0.46, 0.365, 0.305, 0.278, 0.258, 0.252, 0.260, 0.195, 0.168, 0.142]
    register_branch(trunk_pts, trunk_rads, order=0, radial_segs=24, samples_per_seg=6)

    # --- Recursive twig generator for Orders 2, 3, 4 ---
    def grow_subbranches(parent_pts, parent_rads, order, max_order, depth_spread=1.0,
                         child_count_range=(2, 3), length_range=(0.85, 1.45), bend_amp=0.22,
                         bias_dir=None, upward_pull=0.28):
        end_p = parent_pts[-1]
        prev_p = parent_pts[-2]
        base_dir = (end_p - prev_p).normalized()
        end_r = parent_rads[-1]

        n_children = rng.randint(*child_count_range)
        # Spread azimuths around parent direction
        base_az = rng.uniform(0.0, 2.0 * math.pi)
        for ci in range(n_children):
            # Overlap start slightly inside parent for seamless junction
            start = end_p - base_dir * (end_r * 0.55)
            spread_ang = math.radians(rng.uniform(24.0, 48.0)) * depth_spread
            az = base_az + (2.0 * math.pi * ci) / n_children + rng.uniform(-0.45, 0.45)

            ref = Vector((0.0, 0.0, 1.0)) if abs(base_dir.z) < 0.88 else Vector((1.0, 0.0, 0.0))
            u = base_dir.cross(ref).normalized()
            v = base_dir.cross(u).normalized()
            c_dir = (
                base_dir * math.cos(spread_ang)
                + (u * math.cos(az) + v * math.sin(az)) * math.sin(spread_ang)
            )
            c_dir.z += upward_pull
            if bias_dir is not None:
                c_dir = c_dir.lerp(bias_dir.normalized(), 0.25)
            c_dir.normalize()

            seg_len = rng.uniform(*length_range)
            # Keep crown within realistic height/span envelope
            target = start + c_dir * seg_len
            if target.z > 12.2:
                target.z = 12.2 - rng.uniform(0.0, 0.45)
            if abs(target.x) > 5.85:
                target.x = math.copysign(5.85 - rng.uniform(0.0, 0.45), target.x)

            r_start = max(end_r * rng.uniform(0.68, 0.82), 0.009)
            r_end = max(r_start * rng.uniform(0.48, 0.65), 0.0055 if order == max_order else 0.011)

            c_pts = make_crooked_path(start, target, rng, bend_amp=bend_amp, n_pts=4 if order <= 3 else 3, upward_bias=0.05)
            c_rads = [r_start + (r_end - r_start) * (i / (len(c_pts) - 1)) for i in range(len(c_pts))]

            r_segs = 9 if order == 2 else (6 if order == 3 else 4)
            s_per = 4 if order == 2 else 3
            register_branch(c_pts, c_rads, order=order, radial_segs=r_segs, samples_per_seg=s_per)

            if order < max_order:
                next_len = (length_range[0] * 0.68, length_range[1] * 0.72)
                next_children = (2, 3) if order == 2 else (2, 3)
                grow_subbranches(
                    c_pts, c_rads, order + 1, max_order,
                    depth_spread=depth_spread * 1.04,
                    child_count_range=next_children,
                    length_range=next_len,
                    bend_amp=bend_amp * 1.08,
                    bias_dir=bias_dir,
                    upward_pull=upward_pull * 0.85,
                )

    def spawn_handcrafted_limb(points, radii, order=1, radial_segs=12, leaf_subbranches=True,
                               sub_len=(1.05, 1.55), sub_bias=None, upward_pull=0.25, child_range=(2, 3),
                               mid_forks=()):
        pts = [Vector(p) for p in points]
        register_branch(pts, radii, order=order, radial_segs=radial_segs, samples_per_seg=5)
        if leaf_subbranches:
            grow_subbranches(
                pts, radii, order=order + 1, max_order=4,
                child_count_range=child_range, length_range=sub_len,
                bend_amp=0.21, bias_dir=sub_bias, upward_pull=upward_pull,
            )
        for idx, b_dir, b_len, b_r_scale, b_up in mid_forks:
            anchor = pts[idx]
            rad = radii[idx] * b_r_scale
            t_end = anchor + Vector(b_dir).normalized() * b_len
            m_pts = make_crooked_path(anchor - Vector((0, 0, 0.04)), t_end, rng, bend_amp=0.20, n_pts=4, upward_bias=0.05)
            m_rads = [rad, rad * 0.78, rad * 0.56, rad * 0.36]
            register_branch(m_pts, m_rads, order=order + 1, radial_segs=8, samples_per_seg=4)
            grow_subbranches(
                m_pts, m_rads, order=order + 2, max_order=4,
                child_count_range=(2, 3), length_range=(0.75, 1.18),
                bend_amp=0.20, bias_dir=Vector(b_dir), upward_pull=b_up,
            )

    # --- ORDER 1: Hand-sculpted iconic skeleton matching 1920px-Corymbia_aparrerinja.jpg ---

    # 1A. Main Right-Ascending Crooked Bough (tucked cleanly inside trunk centerline at z=3.95)
    spawn_handcrafted_limb(
        points=[
            (-0.02, 0.00, 3.92),
            (0.14, 0.02, 4.24),
            (0.92, 0.08, 4.92),
            (1.72, 0.22, 5.84),
            (2.44, 0.14, 6.26),
            (3.18, 0.02, 6.95),
            (3.98, -0.08, 7.62),
        ],
        radii=[0.185, 0.192, 0.156, 0.135, 0.112, 0.088, 0.058],
        order=1, radial_segs=13,
        sub_len=(1.05, 1.55), sub_bias=Vector((0.65, -0.1, 0.72)), upward_pull=0.22,
        child_range=(2, 3),
        mid_forks=[
            (3, (0.95, 0.15, 0.18), 1.75, 0.62, 0.18),
            (3, (0.28, -0.45, 0.85), 1.95, 0.66, 0.30),
            (4, (0.55, 0.80, 0.42), 1.75, 0.58, 0.24),
        ],
    )

    # 1B. Upper-Right Tall Plume (off 1A elbow, rising strongly right-upward)
    spawn_handcrafted_limb(
        points=[
            (2.22, 0.16, 6.12),
            (2.75, 0.10, 7.12),
            (3.38, -0.12, 8.05),
            (3.78, -0.18, 9.15),
            (4.12, -0.05, 10.12),
        ],
        radii=[0.102, 0.088, 0.070, 0.052, 0.036],
        order=2, radial_segs=10,
        sub_len=(0.90, 1.38), sub_bias=Vector((0.35, 0.0, 0.90)), upward_pull=0.30,
        mid_forks=[
            (1, (-0.35, 0.30, 0.88), 1.55, 0.64, 0.32),
            (2, (0.78, 0.22, 0.55), 1.45, 0.58, 0.25),
        ],
    )

    # 1D. SIGNATURE Lower-Left Sweeping Horizontal Limb (isolated lower-left foliage puff!)
    spawn_handcrafted_limb(
        points=[
            (-0.18, -0.04, 5.20),
            (-1.15, -0.18, 5.55),
            (-2.12, -0.22, 5.42),
            (-2.98, -0.10, 5.72),
            (-3.75, 0.05, 6.22),
        ],
        radii=[0.118, 0.098, 0.080, 0.062, 0.040],
        order=1, radial_segs=11,
        sub_len=(0.76, 1.15), sub_bias=Vector((-0.85, -0.1, 0.35)), upward_pull=0.18,
        child_range=(2, 3),
        mid_forks=[
            (3, (-0.55, 0.45, 0.55), 1.22, 0.56, 0.22),
        ],
    )

    # 1E. Broad Upper-Left Soaring Bough (feeds huge upper-left dome & far-left plume)
    spawn_handcrafted_limb(
        points=[
            (-0.22, -0.02, 5.58),
            (-1.05, 0.12, 6.45),
            (-1.95, 0.15, 7.38),
            (-2.95, -0.05, 8.22),
            (-3.98, -0.18, 8.92),
        ],
        radii=[0.138, 0.120, 0.096, 0.072, 0.048],
        order=1, radial_segs=12,
        sub_len=(0.98, 1.48), sub_bias=Vector((-0.72, 0.05, 0.65)), upward_pull=0.22,
        child_range=(2, 3),
        mid_forks=[
            (2, (-0.88, -0.28, 0.28), 1.98, 0.62, 0.15),
            (2, (-0.28, 0.25, 0.92), 2.25, 0.68, 0.32),
            (1, (-0.42, 0.78, 0.62), 1.92, 0.62, 0.28),
        ],
    )

    # 1F. High Top-Left Crown Peak Branch
    spawn_handcrafted_limb(
        points=[
            (-1.75, 0.14, 7.22),
            (-2.02, 0.18, 8.38),
            (-2.22, 0.05, 9.52),
            (-2.42, -0.12, 10.65),
        ],
        radii=[0.092, 0.078, 0.060, 0.040],
        order=2, radial_segs=10,
        sub_len=(0.90, 1.38), sub_bias=Vector((-0.18, 0.0, 0.96)), upward_pull=0.34,
        mid_forks=[
            (1, (0.48, -0.32, 0.80), 1.55, 0.58, 0.30),
            (2, (-0.65, 0.22, 0.72), 1.38, 0.58, 0.26),
        ],
    )

    # 1G. Central-Right Tall Ascending Leader (seamless continuation of main stem!)
    spawn_handcrafted_limb(
        points=[
            (-0.18, 0.04, 6.45),
            (0.22, 0.14, 7.62),
            (0.55, 0.08, 8.82),
            (0.92, -0.08, 9.95),
            (1.18, -0.12, 10.95),
        ],
        radii=[0.132, 0.108, 0.086, 0.062, 0.040],
        order=1, radial_segs=12,
        sub_len=(0.92, 1.38), sub_bias=Vector((0.20, 0.0, 0.95)), upward_pull=0.32,
        child_range=(2, 3),
        mid_forks=[
            (1, (0.82, -0.30, 0.48), 1.85, 0.64, 0.22),
            (1, (-0.52, -0.68, 0.58), 1.75, 0.60, 0.24),
            (2, (-0.55, 0.35, 0.78), 1.75, 0.62, 0.30),
            (2, (0.72, 0.28, 0.65), 1.65, 0.58, 0.28),
        ],
    )

    # 1H. Back-facing & Front-facing depth limbs tucked INSIDE main stem centerline
    spawn_handcrafted_limb(
        points=[
            (-0.16, 0.03, 6.20),
            (0.32, 0.88, 7.15),
            (0.88, 1.75, 7.98),
            (1.38, 2.45, 8.75),
        ],
        radii=[0.095, 0.082, 0.060, 0.038],
        order=2, radial_segs=9,
        sub_len=(0.88, 1.32), sub_bias=Vector((0.25, 0.65, 0.72)), upward_pull=0.25,
        mid_forks=[
            (1, (-0.65, 0.65, 0.52), 1.55, 0.58, 0.24),
        ],
    )
    spawn_handcrafted_limb(
        points=[
            (-0.19, 0.01, 5.95),
            (-0.22, -0.78, 6.92),
            (-0.55, -1.62, 7.78),
            (-0.78, -2.22, 8.52),
        ],
        radii=[0.088, 0.072, 0.052, 0.034],
        order=2, radial_segs=9,
        sub_len=(0.85, 1.28), sub_bias=Vector((-0.20, -0.60, 0.75)), upward_pull=0.25,
        mid_forks=[
            (1, (0.58, -0.65, 0.55), 1.45, 0.58, 0.24),
        ],
    )

    # Convert bmesh to mesh object
    mesh = bpy.data.meshes.new("Corymbia_Trunk_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    tree_obj = bpy.data.objects.new("Corymbia_aparrerinja", mesh)
    hero_col.objects.link(tree_obj)
    tree_obj.data.materials.append(bark_mat)

    return tree_obj, canopy_twigs


# ==============================================================================
# 4. FINE LACY EUCALYPTUS SPRIG PROTOTYPES & GEOMETRY NODES CANOPY
# ==============================================================================

def add_narrow_eucalyptus_leaf(bm, origin, direction, length, width, curve_amt, mat_index=0):
    """Add a slender curved lance-shaped Ghost Gum leaf with subtle V-creased midrib."""
    d = direction.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    side = d.cross(ref).normalized()
    up = side.cross(d).normalized()

    # Profile stations: (t_along, width_factor, droop_factor)
    stations = [
        (0.00, 0.00, 0.00),
        (0.22, 0.65, 0.08),
        (0.50, 1.00, 0.28),
        (0.78, 0.62, 0.62),
        (1.00, 0.00, 1.00),
    ]
    rings = []
    for t, w_fac, dr in stations:
        pos = origin + d * (length * t) + Vector((0.0, 0.0, -curve_amt * dr))
        hw = width * 0.5 * w_fac
        if hw < 1e-4:
            rings.append((bm.verts.new(pos),))
        else:
            v_l = bm.verts.new(pos - side * hw + up * (hw * 0.24))
            v_m = bm.verts.new(pos)
            v_r = bm.verts.new(pos + side * hw + up * (hw * 0.24))
            rings.append((v_l, v_m, v_r))

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        if len(a) == 1 and len(b) == 3:
            for tri in ((a[0], b[0], b[1]), (a[0], b[1], b[2])):
                f = bm.faces.new(tri)
                f.material_index = mat_index
                f.smooth = True
        elif len(a) == 3 and len(b) == 3:
            for quad in ((a[0], b[0], b[1], a[1]), (a[1], b[1], b[2], a[2])):
                f = bm.faces.new(quad)
                f.material_index = mat_index
                f.smooth = True
        elif len(a) == 3 and len(b) == 1:
            for tri in ((a[0], b[0], a[1]), (a[1], b[0], a[2])):
                f = bm.faces.new(tri)
                f.material_index = mat_index
                f.smooth = True


def add_tiny_gumnut(bm, origin, scale=1.0, mat_index=2):
    """Tiny woody cup-shaped eucalyptus capsule hanging down."""
    profile = [(0.0, 0.002), (-0.011, 0.003), (-0.018, 0.007), (-0.026, 0.0065), (-0.029, 0.0045)]
    segs = 6
    rings = []
    for dz, r in profile:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            p = origin + Vector((r * math.cos(ang), r * math.sin(ang), dz)) * scale
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_index
            f.smooth = True
    cap = bm.faces.new(rings[-1])
    cap.material_index = mat_index


def create_sprig_prototypes(proto_col, foliage_mat, twig_mat, gumnut_mat, count=4):
    """
    Create 4 distinct multi-leaf drooping Ghost Gum twig-sprig prototypes.
    Each sprig has a fine forked woody stem, 38-46 narrow lance leaves, and 4-8 gumnuts.
    """
    prototypes = []
    for idx in range(count):
        rng = random.Random(500 + idx * 37)
        bm = bmesh.new()

        # Forked fine woody shoots spanning ~0.55 - 0.72 m
        shoots = [
            [Vector((0.0, 0.0, 0.0)), Vector((0.05, 0.02, -0.14)), Vector((0.08, 0.04, -0.32))],
            [Vector((0.02, 0.01, -0.06)), Vector((-0.14, 0.09, -0.16)), Vector((-0.24, 0.14, -0.32))],
            [Vector((0.03, 0.01, -0.10)), Vector((0.18, -0.10, -0.20)), Vector((0.26, -0.18, -0.36))],
            [Vector((0.04, 0.02, -0.15)), Vector((-0.05, -0.16, -0.26)), Vector((-0.10, -0.24, -0.40))],
        ]
        for sh in shoots:
            add_tube_to_bmesh(bm, sh, [0.0045, 0.0032, 0.0018], radial_segs=4, samples_per_seg=2, mat_index=1)

        # Populate slender pendulous lance leaves densely along each forked shoot
        n_leaves = rng.randint(38, 46)
        for li in range(n_leaves):
            sh = shoots[li % len(shoots)]
            t = rng.uniform(0.18, 1.0)
            if t < 0.5:
                base = sh[0].lerp(sh[1], t * 2.0)
            else:
                base = sh[1].lerp(sh[2], (t - 0.5) * 2.0)
            base += Vector((rng.uniform(-0.07, 0.07), rng.uniform(-0.07, 0.07), rng.uniform(-0.05, 0.05)))

            az = rng.uniform(0.0, 2.0 * math.pi)
            pitch = math.radians(rng.uniform(-68.0, 14.0))  # Softly billowing & drooping naturally
            ldir = Vector((
                math.cos(az) * math.cos(pitch),
                math.sin(az) * math.cos(pitch),
                math.sin(pitch),
            ))
            add_narrow_eucalyptus_leaf(
                bm, base, ldir,
                length=rng.uniform(0.12, 0.185),
                width=rng.uniform(0.019, 0.029),
                curve_amt=rng.uniform(0.026, 0.058),
                mat_index=0,
            )

        # Small woody gumnut capsules tucked near shoots
        for gi in range(rng.randint(4, 7)):
            sh = shoots[gi % len(shoots)]
            base = sh[1].lerp(sh[2], rng.uniform(0.1, 0.85))
            add_tiny_gumnut(bm, base, scale=rng.uniform(0.9, 1.25), mat_index=2)

        mesh = bpy.data.meshes.new(f"GhostGum_Sprig_Mesh_{idx}")
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new(f"GhostGum_Sprig_{idx}", mesh)
        obj.data.materials.append(foliage_mat)
        obj.data.materials.append(twig_mat)
        obj.data.materials.append(gumnut_mat)
        proto_col.objects.link(obj)
        prototypes.append(obj)

    return prototypes


def make_geonodes_instancer(name, source_collection_name):
    """Build a reusable Geometry Nodes modifier tree reading rot, scale, inst_idx attributes."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links

    g_in = nodes.new("NodeGroupInput")
    g_in.location = (-520, 0)
    g_out = nodes.new("NodeGroupOutput")
    g_out.location = (460, 0)

    col_info = nodes.new("GeometryNodeCollectionInfo")
    col_info.location = (-220, -200)
    col_info.inputs["Collection"].default_value = bpy.data.collections[source_collection_name]
    col_info.inputs["Separate Children"].default_value = True
    col_info.inputs["Reset Children"].default_value = True

    attr_rot = nodes.new("GeometryNodeInputNamedAttribute")
    attr_rot.location = (-220, 120)
    attr_rot.data_type = "FLOAT_VECTOR"
    attr_rot.inputs["Name"].default_value = "rot"

    attr_scale = nodes.new("GeometryNodeInputNamedAttribute")
    attr_scale.location = (-220, 20)
    attr_scale.data_type = "FLOAT"
    attr_scale.inputs["Name"].default_value = "scale"

    attr_idx = nodes.new("GeometryNodeInputNamedAttribute")
    attr_idx.location = (-220, -80)
    attr_idx.data_type = "INT"
    attr_idx.inputs["Name"].default_value = "inst_idx"

    inst = nodes.new("GeometryNodeInstanceOnPoints")
    inst.location = (160, 40)
    inst.inputs["Pick Instance"].default_value = True

    links.new(g_in.outputs["Geometry"], inst.inputs["Points"])
    links.new(col_info.outputs["Instances"], inst.inputs["Instance"])
    links.new(attr_idx.outputs["Attribute"], inst.inputs["Instance Index"])
    links.new(attr_rot.outputs["Attribute"], inst.inputs["Rotation"])
    links.new(attr_scale.outputs["Attribute"], inst.inputs["Scale"])
    links.new(inst.outputs["Instances"], g_out.inputs["Geometry"])
    return ng


def build_point_cloud_object(col, name, points_data, gn_tree):
    """
    Create a mesh point-cloud object storing (pos, rot_euler, scale, inst_idx)
    vertex attributes and attach the Geometry Nodes instancer modifier.
    """
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    verts = [d[0] for d in points_data]
    mesh.from_pydata(verts, [], [])

    rot_flat = []
    scale_flat = []
    idx_flat = []
    for _, rot, scl, idx in points_data:
        rot_flat.extend((rot.x, rot.y, rot.z))
        scale_flat.append(scl)
        idx_flat.append(idx)

    attr_rot = mesh.attributes.new("rot", "FLOAT_VECTOR", "POINT")
    attr_rot.data.foreach_set("vector", rot_flat)

    attr_scale = mesh.attributes.new("scale", "FLOAT", "POINT")
    attr_scale.data.foreach_set("value", scale_flat)

    attr_idx = mesh.attributes.new("inst_idx", "INT", "POINT")
    attr_idx.data.foreach_set("value", idx_flat)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    mod = obj.modifiers.new(name="Instancer", type="NODES")
    mod.node_group = gn_tree
    return obj


def build_canopy(hero_col, canopy_twigs, proto_col_name, n_protos=4):
    """Anchor ~2,300 fine eucalyptus sprig instances tightly along terminal twigs."""
    rng = random.Random(777)
    points_data = []

    # Weighted distribution favoring outermost Order 4 & 3 twigs for airy lacy canopy
    weights = [t[3] for t in canopy_twigs]
    total_w = sum(weights)
    target_instances = 2850

    for _ in range(target_instances):
        pick = rng.uniform(0.0, total_w)
        acc = 0.0
        chosen = canopy_twigs[-1]
        for seg, w in zip(canopy_twigs, weights):
            acc += w
            if acc >= pick:
                chosen = seg
                break
        p0, p1, order, _ = chosen
        t = rng.uniform(0.06, 0.96)
        base = p0.lerp(p1, t)
        # Wider horizontal lace & flatter vertical profile so crowns layer organically without pom-pom balls
        h_spread = 0.52 if order == 4 else 0.36
        v_spread = 0.28 if order == 4 else 0.22
        pos = base + Vector((
            rng.uniform(-h_spread, h_spread),
            rng.uniform(-h_spread, h_spread),
            rng.uniform(-v_spread * 0.75, v_spread),
        ))
        rot = Euler((
            rng.uniform(-0.58, 0.58),
            rng.uniform(-0.58, 0.58),
            rng.uniform(0.0, 2.0 * math.pi),
        ), "XYZ")
        scl = rng.uniform(0.82, 1.38) if order == 4 else rng.uniform(0.74, 1.18)
        points_data.append(((pos.x, pos.y, pos.z), rot, scl, rng.randrange(n_protos)))

    gn = make_geonodes_instancer("GN_GhostGum_Canopy", proto_col_name)
    return build_point_cloud_object(hero_col, "Corymbia_Canopy", points_data, gn)


# ==============================================================================
# 5. CENTRAL AUSTRALIAN OUTBACK ENVIRONMENT
# ==============================================================================

def build_ground(env_col, red_earth_mat):
    mesh = bpy.data.meshes.new("Outback_Ground_Mesh")
    obj = bpy.data.objects.new("Outback_Ground", mesh)
    env_col.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=180.0)
    rng = random.Random(19)
    for v in bm.verts:
        d = math.hypot(v.co.x, v.co.y)
        z = ground_height(v.co.x, v.co.y)
        if d < 28.0 and d > 0.9:
            z += rng.uniform(-0.025, 0.025)
        v.co.z = z
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(red_earth_mat)
    return obj


def create_sub_proto_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    lc = find_layer_collection(bpy.context.view_layer.layer_collection, name)
    if lc is not None:
        lc.exclude = True
    return col


def build_ironstone_rocks(env_col, ironstone_mat):
    """Scatter angular dark reddish ironstone gibber rocks densely on right slope."""
    rcol = create_sub_proto_collection("Outback_Rock_Protos")
    for idx in range(3):
        rng = random.Random(900 + idx)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.22)
        for v in bm.verts:
            v.co.x *= rng.uniform(0.68, 1.48)
            v.co.y *= rng.uniform(0.68, 1.38)
            v.co.z *= rng.uniform(0.20, 0.44)
        mesh = bpy.data.meshes.new(f"Rock_Proto_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Rock_Proto_{idx}", mesh)
        obj.data.materials.append(ironstone_mat)
        rcol.objects.link(obj)

    rng = random.Random(905)
    pts = []
    # Dense rocky slope on the right foreground (matching 1920px-Corymbia_aparrerinja.jpg)
    for _ in range(360):
        x = rng.uniform(1.8, 12.5)
        y = rng.uniform(-12.5, 4.5)
        z = ground_height(x, y) - rng.uniform(0.02, 0.05)
        rot = Euler((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.28)))
        scl = rng.uniform(0.45, 1.85)
        pts.append(((x, y, z), rot, scl, rng.randrange(3)))
    # Sparse rocks across left/center foreground
    for _ in range(95):
        x = rng.uniform(-10.0, 2.2)
        y = rng.uniform(-11.5, 5.0)
        if math.hypot(x, y) < 0.75:
            continue
        z = ground_height(x, y) - 0.02
        rot = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, 6.28)))
        scl = rng.uniform(0.30, 1.05)
        pts.append(((x, y, z), rot, scl, rng.randrange(3)))

    gn = make_geonodes_instancer("GN_Outback_Rocks", rcol.name)
    return build_point_cloud_object(env_col, "Outback_Rocks", pts, gn)


def build_dry_grass(env_col, grass_mat):
    """Scatter fine dry golden-tan desert grass tussocks across foreground."""
    gcol = create_sub_proto_collection("Outback_Grass_Protos")
    for idx in range(3):
        rng = random.Random(1200 + idx)
        bm = bmesh.new()
        n_blades = rng.randint(42, 56)
        for _ in range(n_blades):
            ang = rng.uniform(0, 2.0 * math.pi)
            tilt = rng.uniform(0.16, 0.72)
            h = rng.uniform(0.18, 0.56)
            w = rng.uniform(0.0055, 0.0095)
            bx = math.cos(ang) * rng.uniform(0.0, 0.16)
            by = math.sin(ang) * rng.uniform(0.0, 0.16)
            dir_v = Vector((math.cos(ang) * tilt, math.sin(ang) * tilt, 1.0)).normalized()
            side = Vector((-math.sin(ang), math.cos(ang), 0.0)) * w
            p0 = Vector((bx, by, -0.02))
            p1 = p0 + dir_v * (h * 0.52)
            p2 = p1 + Vector((math.cos(ang) * tilt * 0.52, math.sin(ang) * tilt * 0.52, h * 0.44 - 0.08))
            v0, v1 = bm.verts.new(p0 - side), bm.verts.new(p0 + side)
            v2, v3 = bm.verts.new(p1 - side * 0.5), bm.verts.new(p1 + side * 0.5)
            v4 = bm.verts.new(p2)
            bm.faces.new((v0, v1, v3, v2))
            bm.faces.new((v2, v3, v4))
        mesh = bpy.data.meshes.new(f"Grass_Proto_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Grass_Proto_{idx}", mesh)
        obj.data.materials.append(grass_mat)
        gcol.objects.link(obj)

    rng = random.Random(1205)
    pts = []
    # Organic patches of dry grass on left foreground, sparser around red earth & right rocks
    patch_centers = [(-6.5, -9.5), (-4.2, -10.8), (-2.8, -8.5), (-5.0, -5.2), (-2.0, -12.5),
                     (0.5, -11.8), (-1.2, -4.5), (-7.8, -4.0), (1.8, -8.2), (-4.8, -1.5)]
    for cx, cy in patch_centers:
        for _ in range(rng.randint(24, 38)):
            x = cx + rng.gauss(0.0, 1.35)
            y = cy + rng.gauss(0.0, 1.35)
            if math.hypot(x, y) < 0.65:
                continue
            z = ground_height(x, y)
            rot = Euler((0.0, 0.0, rng.uniform(0, 6.28)))
            scl = rng.uniform(0.55, 1.45)
            pts.append(((x, y, z), rot, scl, rng.randrange(3)))
    for _ in range(60):
        x = rng.uniform(-11.0, 3.5)
        y = rng.uniform(-13.0, 6.0)
        if math.hypot(x, y) < 0.70:
            continue
        z = ground_height(x, y)
        rot = Euler((0.0, 0.0, rng.uniform(0, 6.28)))
        scl = rng.uniform(0.45, 1.15)
        pts.append(((x, y, z), rot, scl, rng.randrange(3)))

    gn = make_geonodes_instancer("GN_Outback_Grass", gcol.name)
    return build_point_cloud_object(env_col, "Outback_Grass", pts, gn)


def build_background_scrub_and_saplings(env_col, bark_mat, mulga_bark_mat, mulga_foliage_mat, ghost_foliage_mat):
    """
    Subtle low mulga/acacia desert scrubline behind the hero Ghost Gum plus a
    slender foreground-right sapling and distant companion ghost gums so the
    horizon feels grounded like 1920px-Corymbia_aparrerinja.jpg.
    """
    rng = random.Random(3030)

    # 1. Lush Mulga / Acacia shrub prototypes (full ground-to-crown desert mounds!)
    scol = create_sub_proto_collection("Outback_Scrub_Protos")
    for idx in range(3):
        bm = bmesh.new()
        n_stems = rng.randint(6, 9)
        for _ in range(n_stems):
            ang = rng.uniform(0, 2.0 * math.pi)
            r_out = rng.uniform(0.75, 1.75)
            h = rng.uniform(1.8, 3.2)
            pts = [
                Vector((0.0, 0.0, -0.15)),
                Vector((math.cos(ang) * r_out * 0.42, math.sin(ang) * r_out * 0.42, h * 0.48)),
                Vector((math.cos(ang) * r_out, math.sin(ang) * r_out, h)),
            ]
            add_tube_to_bmesh(bm, pts, [0.060, 0.034, 0.015], radial_segs=5, samples_per_seg=2, mat_index=0)
            # Dense olive-brown mulga foliage reaching low so no uniform bare V-stems show
            for _ in range(155):
                t = rng.uniform(0.08, 1.0)
                c = pts[1].lerp(pts[2], (t - 0.48) / 0.52) if t > 0.48 else pts[0].lerp(pts[1], t / 0.48)
                base = c + Vector((rng.uniform(-0.88, 0.88), rng.uniform(-0.88, 0.88), rng.uniform(-0.55, 0.65)))
                if base.z < 0.08:
                    base.z = rng.uniform(0.08, 0.45)
                az = rng.uniform(0, 6.28)
                pitch = math.radians(rng.uniform(-45, 60))
                ld = Vector((math.cos(az) * math.cos(pitch), math.sin(az) * math.cos(pitch), math.sin(pitch)))
                add_narrow_eucalyptus_leaf(bm, base, ld, length=rng.uniform(0.28, 0.48),
                                           width=rng.uniform(0.060, 0.105), curve_amt=0.04, mat_index=1)
        mesh = bpy.data.meshes.new(f"Mulga_Proto_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Mulga_Proto_{idx}", mesh)
        obj.data.materials.append(mulga_bark_mat)
        obj.data.materials.append(mulga_foliage_mat)
        scol.objects.link(obj)

    pts = []
    for _ in range(125):
        x = rng.uniform(-30.0, 28.0)
        # Natural varied horizon dip just right of center behind hero trunk
        if 0.6 < x < 3.8 and rng.random() < 0.55:
            continue
        y = rng.uniform(14.5, 34.0)
        z = ground_height(x, y)
        rot = Euler((0.0, 0.0, rng.uniform(0, 6.28)))
        scl = rng.uniform(0.62, 1.58)
        pts.append(((x, y, z), rot, scl, rng.randrange(3)))

    gn = make_geonodes_instancer("GN_Outback_Scrub", scol.name)
    build_point_cloud_object(env_col, "Outback_Scrub", pts, gn)

    # 2. Companion Ghost Gums reusing the actual lacy sprig Geometry Nodes instancer!
    def build_companion_gum(name, loc_xy, height, trunk_r, sprigs_per_branch=32, seed=1):
        lrng = random.Random(seed)
        bm = bmesh.new()
        lx, ly = loc_xy
        lz = ground_height(lx, ly)
        top = Vector((lrng.uniform(-0.14, 0.14), lrng.uniform(-0.14, 0.14), height * 0.52))
        add_tube_to_bmesh(
            bm,
            [Vector((0, 0, -0.25)), Vector((0.05, 0, height * 0.25)), top],
            [trunk_r * 1.25, trunk_r * 0.78, trunk_r * 0.54],
            radial_segs=10, samples_per_seg=4, mat_index=0,
        )
        sprig_pts = []
        for bi in range(5):
            az = bi * (2.0 * math.pi / 5.0) + lrng.uniform(-0.35, 0.35)
            reach = height * lrng.uniform(0.24, 0.36)
            end = top + Vector((math.cos(az) * reach, math.sin(az) * reach, height * lrng.uniform(0.36, 0.48)))
            mid = top.lerp(end, 0.5) + Vector((lrng.uniform(-0.22, 0.22), lrng.uniform(-0.22, 0.22), 0.14))
            add_tube_to_bmesh(bm, [top - Vector((0, 0, 0.08)), mid, end],
                              [trunk_r * 0.46, trunk_r * 0.26, 0.012],
                              radial_segs=6, samples_per_seg=3, mat_index=0)
            for _ in range(sprigs_per_branch):
                c = mid.lerp(end, lrng.uniform(0.0, 1.0))
                p = c + Vector((lrng.uniform(-0.62, 0.62), lrng.uniform(-0.62, 0.62), lrng.uniform(-0.38, 0.55)))
                rot = Euler((lrng.uniform(-0.45, 0.45), lrng.uniform(-0.45, 0.45), lrng.uniform(0, 6.28)), "XYZ")
                scl = lrng.uniform(0.85, 1.35) * (height / 8.5)
                sprig_pts.append(((lx + p.x, ly + p.y, lz + p.z), rot, scl, lrng.randrange(4)))

        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = (lx, ly, lz)
        obj.data.materials.append(bark_mat)
        env_col.objects.link(obj)
        return sprig_pts

    comp_sprigs = []
    comp_sprigs.extend(build_companion_gum("GhostGum_Sapling", (3.75, -2.6), height=4.4, trunk_r=0.055, sprigs_per_branch=18, seed=401))
    comp_sprigs.extend(build_companion_gum("GhostGum_Distant_Left", (1.65, 17.5), height=7.8, trunk_r=0.14, sprigs_per_branch=34, seed=402))
    comp_sprigs.extend(build_companion_gum("GhostGum_Distant_Right", (8.8, 12.2), height=9.4, trunk_r=0.20, sprigs_per_branch=42, seed=403))

    gn_comp = bpy.data.node_groups.get("GN_GhostGum_Canopy")
    if gn_comp is not None and comp_sprigs:
        build_point_cloud_object(env_col, "Companion_GhostGum_Foliage", comp_sprigs, gn_comp)


# ==============================================================================
# 6. SKY, GOLDEN-HOUR LIGHTING, CAMERA & CYCLES RENDER SETTINGS
# ==============================================================================

def setup_world_sky():
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Outback_Sky")
        bpy.context.scene.world = world
    tree = ensure_node_tree(world)
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    out.location = (440, 0)
    bg = nodes.new("ShaderNodeBackground")
    bg.location = (180, 0)
    bg.inputs["Strength"].default_value = 0.21

    sky = nodes.new("ShaderNodeTexSky")
    sky.location = (-160, 0)
    sky_types = get_enum_identifiers(sky, "sky_type")
    for pref in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "PREETHAM"):
        if pref in sky_types:
            sky.sky_type = pref
            break

    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(14.5)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(118.0)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.25
    if hasattr(sky, "dust_density"):
        sky.dust_density = 0.28
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 3.4

    links.new(sky.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_lighting_and_camera(env_col, hero_col, res=1200):
    # Warm golden-hour sun low from front-left (gold highlights left, cool blue shadows right)
    sun_data = bpy.data.lights.new("Outback_Golden_Sun", type="SUN")
    sun_data.energy = 8.2
    sun_data.color = (1.0, 0.78, 0.50)
    sun_data.angle = math.radians(0.85)
    sun_obj = bpy.data.objects.new("Outback_Golden_Sun", sun_data)
    env_col.objects.link(sun_obj)
    sun_obj.location = (-18.0, -10.0, 7.5)
    sun_dir = Vector((0.84, 0.44, -0.27)).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # Low human eye-level camera, square framing matching 1920px-Corymbia_aparrerinja.jpg
    cam_data = bpy.data.cameras.new("Cam_Corymbia")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("Camera_Hero", cam_data)
    hero_col.objects.link(cam_obj)

    cam_pos = Vector((-0.20, -17.4, 1.85))
    target = Vector((-0.10, 0.0, 6.22))
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    try:
        scene.render.engine = "CYCLES"
    except TypeError:
        pass
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100

    formats = get_enum_identifiers(scene.render.image_settings, "file_format")
    if "PNG" in formats:
        scene.render.image_settings.file_format = "PNG"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = -0.25


# ==============================================================================
# MAIN
# ==============================================================================

def main():
    args = parse_cli_args()
    hero_col, env_col, proto_col = reset_scene()

    bark_mat = create_white_bark_material()
    foliage_mat = create_foliage_material()
    twig_mat = create_twig_material()
    gumnut_mat = create_gumnut_material()
    red_earth_mat = create_red_earth_material()
    ironstone_mat = create_ironstone_material()
    grass_mat = create_dry_grass_material()
    mulga_bark_mat = create_mulga_bark_material()
    mulga_foliage_mat = create_foliage_material(
        name="Outback_Mulga_Foliage",
        dark_col=(0.06, 0.068, 0.032, 1.0),
        mid_col=(0.125, 0.135, 0.062, 1.0),
        light_col=(0.20, 0.20, 0.09, 1.0),
        translucent_fac=0.14,
    )

    _, canopy_twigs = build_ghost_gum(hero_col, bark_mat)
    prototypes = create_sprig_prototypes(proto_col, foliage_mat, twig_mat, gumnut_mat, count=4)
    build_canopy(hero_col, canopy_twigs, proto_col.name, n_protos=len(prototypes))

    build_ground(env_col, red_earth_mat)
    build_ironstone_rocks(env_col, ironstone_mat)
    build_dry_grass(env_col, grass_mat)
    build_background_scrub_and_saplings(env_col, bark_mat, mulga_bark_mat, mulga_foliage_mat, foliage_mat)

    setup_world_sky()
    setup_lighting_and_camera(env_col, hero_col, res=args.res)
    bpy.context.scene.cycles.samples = args.samples

    bpy.context.view_layer.update()
    print(f"Corymbia aparrerinja generated! Canopy twig segments: {len(canopy_twigs)}")

    if args.save_blend:
        blend_path = os.path.abspath(args.save_blend)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved blend file to: {blend_path}")

    if args.render:
        render_path = os.path.abspath(args.render)
        bpy.context.scene.render.filepath = render_path
        bpy.ops.render.render(write_still=True)
        print(f"Saved preview render to: {render_path}")


if __name__ == "__main__":
    main()
