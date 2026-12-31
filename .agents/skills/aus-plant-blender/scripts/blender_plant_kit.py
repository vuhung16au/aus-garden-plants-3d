"""
Reusable Blender 5.x helper kit for building realistic Australian garden plants.
Import inside Blender Python:
    import sys
    sys.path.insert(0, ".agents/skills/aus-plant-blender/scripts")
    import blender_plant_kit as kit
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def get_principled(nt):
    return next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def set_sock(node, names, val):
    for nm in (names if isinstance(names, (list, tuple)) else [names]):
        if nm in node.inputs:
            node.inputs[nm].default_value = val
            return True
    return False


def setup_scene(collections=("Plant_Foliage", "Plant_Flowers", "Garden_Ground", "Studio_Rig"), samples=96):
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0

    try:
        scene.render.engine = 'CYCLES'
    except TypeError:
        pass

    if scene.render.engine == 'CYCLES':
        prefs = bpy.context.preferences.addons.get('cycles')
        if prefs:
            cp = prefs.preferences
            for dev_type in ('METAL', 'NONE'):
                try:
                    cp.compute_device_type = dev_type
                    cp.get_devices()
                    if dev_type == 'METAL' and any(d.type != 'CPU' for d in cp.devices):
                        for d in cp.devices:
                            d.use = (d.type != 'CPU')
                        scene.cycles.device = 'GPU'
                        break
                except Exception:
                    pass
            else:
                scene.cycles.device = 'CPU'
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 4

    for vt in ('AgX', 'Filmic'):
        try:
            scene.view_settings.view_transform = vt
            break
        except TypeError:
            pass
    try:
        scene.view_settings.look = 'Medium High Contrast'
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0

    root_col = scene.collection
    for name in collections:
        col = bpy.data.collections.new(name)
        root_col.children.link(col)
    return scene


def build_organic_mat(name, col_a, col_b, rough=0.40, sss=0.12, coat=0.0, noise_scale=40.0, bump_str=0.08):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = get_principled(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (*col_a, 1.0)
    mix.inputs["B"].default_value = (*col_b, 1.0)
    nt.links.new(ns.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    set_sock(bsdf, "Roughness", rough)
    set_sock(bsdf, "Subsurface Weight", sss)
    set_sock(bsdf, "Subsurface Scale", 0.005)
    if coat > 0:
        set_sock(bsdf, "Coat Weight", coat)
        set_sock(bsdf, "Coat Roughness", 0.14)

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump_str
    bmp.inputs["Distance"].default_value = 0.001
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_leaf_shader(name, col_deep, col_fresh, sheath_col=(0.24, 0.19, 0.08), dry_col=(0.32, 0.22, 0.08), attr_name="LeafData", vein_scale=28.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = get_principled(nt)

    tc = nodes.new("ShaderNodeTexCoord")
    sep_uv = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = attr_name
    sep_a = nodes.new("ShaderNodeSeparateColor")
    links.new(attr.outputs["Color"], sep_a.inputs["Color"])

    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = vein_scale
    wave.inputs["Distortion"].default_value = 0.45
    links.new(tc.outputs["UV"], wave.inputs["Vector"])

    mix_g = nodes.new("ShaderNodeMix")
    mix_g.data_type = 'RGBA'
    mix_g.inputs["A"].default_value = (*col_deep, 1.0)
    mix_g.inputs["B"].default_value = (*col_fresh, 1.0)
    links.new(sep_a.outputs["Red"], mix_g.inputs["Factor"])

    ramp_sh = nodes.new("ShaderNodeValToRGB")
    ramp_sh.color_ramp.elements[0].position = 0.0
    ramp_sh.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_sh.color_ramp.elements[1].position = 0.13
    ramp_sh.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(sep_uv.outputs["Y"], ramp_sh.inputs["Fac"])

    mix_sh = nodes.new("ShaderNodeMix")
    mix_sh.data_type = 'RGBA'
    mix_sh.inputs["B"].default_value = (*sheath_col, 1.0)
    links.new(ramp_sh.outputs["Color"], mix_sh.inputs["Factor"])
    links.new(mix_g.outputs["Result"], mix_sh.inputs["A"])

    mix_dry = nodes.new("ShaderNodeMix")
    mix_dry.data_type = 'RGBA'
    mix_dry.inputs["B"].default_value = (*dry_col, 1.0)
    links.new(sep_a.outputs["Blue"], mix_dry.inputs["Factor"])
    links.new(mix_sh.outputs["Result"], mix_dry.inputs["A"])
    links.new(mix_dry.outputs["Result"], bsdf.inputs["Base Color"])

    set_sock(bsdf, "Roughness", 0.34)
    set_sock(bsdf, "Coat Weight", 0.22)
    set_sock(bsdf, "Coat Roughness", 0.20)
    set_sock(bsdf, "Subsurface Weight", 0.18)
    set_sock(bsdf, "Subsurface Scale", 0.008)

    bmp = nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.13
    bmp.inputs["Distance"].default_value = 0.001
    links.new(wave.outputs["Fac"], bmp.inputs["Height"])
    links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_garden_ground(rng, chip_count=2200, pebble_count=8):
    ground_col = bpy.data.collections.get("Garden_Ground") or bpy.context.scene.collection

    # Bed
    mesh_g = bpy.data.meshes.new("Garden_Mulch_Bed_Mesh")
    obj_g = bpy.data.objects.new("Garden_Mulch_Bed", mesh_g)
    ground_col.objects.link(obj_g)
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=64, y_segments=64, size=6.0)
    for v in bm_g.verts:
        r = math.hypot(v.co.x, v.co.y)
        mound = 0.045 * math.exp(-(r * r) / 0.38)
        back_rise = 0.18 * max(0.0, (v.co.y - 1.2) / 4.8) ** 1.3
        ripple = 0.012 * math.sin(v.co.x * 4.1) * math.cos(v.co.y * 3.7)
        v.co.z = mound + back_rise + ripple - 0.015
    for f in bm_g.faces:
        f.smooth = True
    bm_g.to_mesh(mesh_g)
    bm_g.free()

    mat_bed = bpy.data.materials.new("Mat_Mulch_Bed")
    mat_bed.use_nodes = True
    nt_b = mat_bed.node_tree
    bsdf_b = get_principled(nt_b)
    tc_b = nt_b.nodes.new("ShaderNodeTexCoord")
    vor_b = nt_b.nodes.new("ShaderNodeTexVoronoi")
    vor_b.inputs["Scale"].default_value = 95.0
    nt_b.links.new(tc_b.outputs["Object"], vor_b.inputs["Vector"])
    ns_b = nt_b.nodes.new("ShaderNodeTexNoise")
    ns_b.inputs["Scale"].default_value = 42.0
    ns_b.inputs["Detail"].default_value = 8.0
    nt_b.links.new(tc_b.outputs["Object"], ns_b.inputs["Vector"])
    mix_b = nt_b.nodes.new("ShaderNodeMix")
    mix_b.data_type = 'RGBA'
    mix_b.inputs["A"].default_value = (0.012, 0.008, 0.006, 1.0)
    mix_b.inputs["B"].default_value = (0.042, 0.028, 0.018, 1.0)
    nt_b.links.new(ns_b.outputs["Fac"], mix_b.inputs["Factor"])
    nt_b.links.new(mix_b.outputs["Result"], bsdf_b.inputs["Base Color"])
    set_sock(bsdf_b, "Roughness", 0.90)
    add_b = nt_b.nodes.new("ShaderNodeMath")
    add_b.operation = 'ADD'
    nt_b.links.new(vor_b.outputs["Distance"], add_b.inputs[0])
    nt_b.links.new(ns_b.outputs["Fac"], add_b.inputs[1])
    bmp_b = nt_b.nodes.new("ShaderNodeBump")
    bmp_b.inputs["Strength"].default_value = 0.75
    bmp_b.inputs["Distance"].default_value = 0.008
    nt_b.links.new(add_b.outputs["Value"], bmp_b.inputs["Height"])
    nt_b.links.new(bmp_b.outputs["Normal"], bsdf_b.inputs["Normal"])
    obj_g.data.materials.append(mat_bed)

    # Bark chips
    mesh_m = bpy.data.meshes.new("Bark_Mulch_Chips_Mesh")
    obj_m = bpy.data.objects.new("Bark_Mulch_Chips", mesh_m)
    ground_col.objects.link(obj_m)
    bm_m = bmesh.new()
    chip_attr = bm_m.verts.layers.float_color.new("ChipData")
    for _ in range(chip_count):
        r = (rng.random() ** 0.72) * 2.2 + 0.10
        ang = rng.uniform(0.0, 2.0 * math.pi)
        cx, cy = r * math.cos(ang), r * math.sin(ang)
        cz = 0.045 * math.exp(-(r * r) / 0.38) + 0.18 * max(0.0, (cy - 1.2) / 4.8) ** 1.3 + 0.012 * math.sin(cx * 4.1) * math.cos(cy * 3.7) - 0.010
        sx, sy, sz = rng.uniform(0.015, 0.068), rng.uniform(0.006, 0.024), rng.uniform(0.003, 0.010)
        rot = Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, 6.28)), 'XYZ').to_matrix().to_4x4()
        mat_t = Matrix.Translation((cx, cy, cz)) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm_m, size=1.0, matrix=mat_t)
        cv = rng.random()
        for v in ret["verts"]:
            v.co.x += rng.uniform(-0.004, 0.004)
            v.co.y += rng.uniform(-0.004, 0.004)
            v[chip_attr] = (cv, rng.random(), 0.0, 1.0)
    bm_m.to_mesh(mesh_m)
    bm_m.free()

    mat_chip = bpy.data.materials.new("Mat_Bark_Chip")
    mat_chip.use_nodes = True
    nt_c = mat_chip.node_tree
    bsdf_c = get_principled(nt_c)
    tc_c = nt_c.nodes.new("ShaderNodeTexCoord")
    attr_c = nt_c.nodes.new("ShaderNodeAttribute")
    attr_c.attribute_name = "ChipData"
    sep_c = nt_c.nodes.new("ShaderNodeSeparateColor")
    nt_c.links.new(attr_c.outputs["Color"], sep_c.inputs["Color"])
    ns_c = nt_c.nodes.new("ShaderNodeTexNoise")
    ns_c.inputs["Scale"].default_value = 30.0
    nt_c.links.new(tc_c.outputs["Object"], ns_c.inputs["Vector"])
    mix_c = nt_c.nodes.new("ShaderNodeMix")
    mix_c.data_type = 'RGBA'
    mix_c.inputs["A"].default_value = (0.028, 0.020, 0.015, 1.0)
    mix_c.inputs["B"].default_value = (0.095, 0.065, 0.042, 1.0)
    nt_c.links.new(sep_c.outputs["Red"], mix_c.inputs["Factor"])
    nt_c.links.new(mix_c.outputs["Result"], bsdf_c.inputs["Base Color"])
    set_sock(bsdf_c, "Roughness", 0.85)
    bmp_c = nt_c.nodes.new("ShaderNodeBump")
    bmp_c.inputs["Strength"].default_value = 0.35
    nt_c.links.new(ns_c.outputs["Fac"], bmp_c.inputs["Height"])
    nt_c.links.new(bmp_c.outputs["Normal"], bsdf_c.inputs["Normal"])
    obj_m.data.materials.append(mat_chip)

    # Pebbles
    mesh_p = bpy.data.meshes.new("Garden_Pebbles_Mesh")
    obj_p = bpy.data.objects.new("Garden_Pebbles", mesh_p)
    ground_col.objects.link(obj_p)
    bm_p = bmesh.new()
    for _ in range(pebble_count):
        r = rng.uniform(0.42, 1.15)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        px, py = r * math.cos(ang), r * math.sin(ang)
        pz = 0.045 * math.exp(-(r * r) / 0.38) - 0.006
        rad = rng.uniform(0.022, 0.046)
        ret = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=rad)
        sx, sy, sz = rng.uniform(0.8, 1.4), rng.uniform(0.7, 1.2), rng.uniform(0.4, 0.65)
        rot = Euler((rng.uniform(0, 0.5), rng.uniform(0, 0.5), rng.uniform(0, 6.28)), 'XYZ').to_matrix().to_4x4()
        for v in ret["verts"]:
            nf = 1.0 + 0.18 * math.sin(v.co.x * 80.0 + px * 10.0) * math.cos(v.co.y * 75.0)
            v.co.x *= sx * nf; v.co.y *= sy * nf; v.co.z *= sz * nf
            v.co = (Matrix.Translation((px, py, pz)) @ rot) @ v.co
    for f in bm_p.faces:
        f.smooth = True
    bm_p.to_mesh(mesh_p)
    bm_p.free()
    obj_p.data.materials.append(build_organic_mat("Mat_Sandstone_Pebble", (0.28, 0.23, 0.17), (0.45, 0.38, 0.29), rough=0.78, sss=0.0, noise_scale=22.0, bump_str=0.30))


def setup_lighting_and_camera(cam_loc=(0.16, -1.65, 0.72), target_loc=(0.0, 0.0, 0.26), focus_dist=1.60):
    scene = bpy.context.scene
    studio_col = bpy.data.collections.get("Studio_Rig") or scene.collection

    world = bpy.data.worlds.new("Aus_Daylight_World")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    w_out = wn.new("ShaderNodeOutputWorld")
    w_bg = wn.new("ShaderNodeBackground")
    w_bg.inputs["Strength"].default_value = 0.85
    sky = wn.new("ShaderNodeTexSky")
    for st in ('NISHITA', 'PREETHAM'):
        try:
            sky.sky_type = st
            break
        except TypeError:
            pass
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(30.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(135.0)
    wl.new(sky.outputs["Color"], w_bg.inputs["Color"])
    wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    sun_data = bpy.data.lights.new("Aus_Afternoon_Sun", type='SUN')
    sun_data.energy = 3.8
    sun_data.angle = math.radians(1.2)
    sun_data.color = (1.0, 0.94, 0.85)
    sun_obj = bpy.data.objects.new("Aus_Afternoon_Sun", sun_data)
    sun_obj.location = (-2.6, -1.7, 2.2)
    sun_obj.rotation_euler = (Vector(target_loc) - sun_obj.location).to_track_quat('-Z', 'Y').to_euler()
    studio_col.objects.link(sun_obj)

    cam_data = bpy.data.cameras.new("Camera_Hero")
    cam_data.lens = 50.0
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = focus_dist
    cam_data.dof.aperture_fstop = 5.6
    cam_obj = bpy.data.objects.new("Camera_Hero", cam_data)
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (Vector(target_loc) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    studio_col.objects.link(cam_obj)

    scene.camera = cam_obj
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
