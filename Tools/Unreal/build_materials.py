"""Import our textures, build the master material M_TS_Surface and one material instance per surface.

A master material is a recipe with open settings. An instance fills in the settings, so every surface in the
game shares one recipe, and changing the recipe changes them all. Safe to re-run.
"""
import glob
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
TEXTURES = ts.GENERATED + "/Textures"
MATERIALS = ts.GENERATED + "/Materials"
edit = unreal.MaterialEditingLibrary

GREY, WHITE = (0.5, 0.5, 0.5), (1, 1, 1)
# Surface: (texture, tint, roughness, metallic, grime 0..1, glow color, glow strength)
SURFACES = {
    "Wall":        ("Paint", (0.50, 0.52, 0.42), 0.75, 0, 0.55, None, 0),
    "WallLower":   ("Paint", (0.13, 0.20, 0.16), 0.55, 0, 0.60, None, 0),
    "Trim":        ("Paint", (0.06, 0.07, 0.065), 0.45, 0, 0.40, None, 0),
    "Floor":       ("Carpet", (0.17, 0.20, 0.23), 0.95, 0, 0.60, None, 0),
    "Ceiling":     ("Ceiling", (0.62, 0.62, 0.56), 0.90, 0, 0.45, None, 0),
    "Concrete":    ("Concrete", (0.55, 0.55, 0.52), 0.85, 0, 0.70, None, 0),
    "Metal":       ("Metal", (0.36, 0.40, 0.38), 0.42, 0.5, 0.50, None, 0),
    "Rust":        ("Concrete", (0.36, 0.15, 0.06), 0.85, 0.3, 0.60, None, 0),
    "GunMetal":    ("Metal", (0.045, 0.047, 0.052), 0.33, 0.9, 0.15, None, 0),
    "Door":        ("Metal", (0.17, 0.23, 0.22), 0.50, 0.1, 0.50, None, 0),
    "Laminate":    ("Wood", (0.34, 0.29, 0.25), 0.40, 0, 0.35, None, 0),
    "Wood":        ("Wood", (0.38, 0.25, 0.15), 0.50, 0, 0.40, None, 0),
    "Bark":        ("Concrete", (0.10, 0.075, 0.055), 0.95, 0, 0.50, None, 0),
    "Soil":        ("Concrete", (0.075, 0.055, 0.04), 1.0, 0, 0.70, None, 0),
    "Fabric":      ("Fabric", (0.09, 0.11, 0.14), 0.95, 0, 0.35, None, 0),
    "Plastic":     ("Paint", (0.035, 0.035, 0.038), 0.45, 0, 0.20, None, 0),
    "Beige":       ("Paint", (0.52, 0.47, 0.36), 0.50, 0, 0.45, None, 0),
    "PanelDark":   ("Metal", (0.10, 0.11, 0.11), 0.50, 0.4, 0.50, None, 0),
    "DeadSkin":    ("Concrete", (0.20, 0.23, 0.17), 0.75, 0, 0.80, None, 0),
    "DeadDark":    ("Fabric", (0.06, 0.06, 0.05), 0.90, 0, 0.60, None, 0),
    "SuitBlack":   ("Fabric", (0.016, 0.016, 0.020), 0.60, 0, 0.10, None, 0),
    "SuitGrey":    ("Fabric", (0.30, 0.30, 0.31), 0.60, 0, 0.10, None, 0),
    "Paper":       ("Paint", (0.75, 0.73, 0.65), 0.90, 0, 0.30, None, 0),
    "RedPaint":    ("Paint", (0.35, 0.03, 0.02), 0.50, 0, 0.50, None, 0),
    "Hazard":      ("Hazard", WHITE, 0.60, 0, 0.50, None, 0),
    "Glass":       ("Paint", (0.02, 0.03, 0.03), 0.08, 0, 0.15, None, 0),
    "Water":       ("Paint", (0.10, 0.24, 0.30), 0.08, 0, 0.05, None, 0),
    "Screen":      ("Fabric", (0.02, 0.05, 0.04), 0.15, 0, 0.10, (0.25, 1.0, 0.65), 0.8),
    "LightWhite":  ("Paint", WHITE, 0.50, 0, 0.10, (0.80, 1.0, 0.86), 8.0),
    "LightRed":    ("Paint", (0.5, 0.02, 0.01), 0.50, 0, 0, (1.0, 0.02, 0.005), 2.5),
    "LightGreen":  ("Paint", (0.02, 0.5, 0.05), 0.50, 0, 0, (0.08, 1.0, 0.20), 2.0),
    "LightStatus": ("Paint", GREY, 0.50, 0, 0, (0.1, 1.0, 0.2), 3.0),
}


def import_textures():
    tasks = []
    for path in sorted(glob.glob(os.path.join(PROJECT, "SourceArt", "Generated", "Textures", "*.png"))):
        task = unreal.AssetImportTask()
        ts.set_all(task, filename=path, destination_path=TEXTURES, destination_name=os.path.basename(path)[:-4],
                   automated=True, replace_existing=True, save=False)
        tasks.append(task)
    ts.tools.import_asset_tasks(tasks)
    for task in tasks:
        name = task.get_editor_property("destination_name")
        texture = ts.load(TEXTURES + "/" + name)
        # Only colors are "sRGB". Masks and normal maps hold plain numbers and must not be brightened.
        if name.endswith("_N"):
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif name.endswith("Grime"):
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
        ts.save(texture)
    return len(tasks)


def build_master():
    material = ts.create(MATERIALS + "/M_TS_Surface", unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(material)

    def node(kind, x, y, **properties):
        made = edit.create_material_expression(material, kind, x, y)
        ts.set_all(made, **properties)
        return made

    def link(a, b, pin, output=""):
        if not edit.connect_material_expressions(a, output, b, pin):
            ts.fail("could not connect %s to %s.%s" % (a.get_name(), b.get_name(), pin))

    def number(name, value, x, y):
        return node(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value)

    def color(name, value, x, y):
        return node(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*value, 1))

    def picture(name, texture, sampler, x, y):
        return node(unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name,
                    texture=ts.load(TEXTURES + "/" + texture), sampler_type=sampler)

    def multiply(a, b, x, y):
        made = node(unreal.MaterialExpressionMultiply, x, y)
        link(a, made, "A")
        link(b, made, "B")
        return made

    sampler = unreal.MaterialSamplerType
    base = multiply(picture("BaseTexture", "T_TS_Paint", sampler.SAMPLERTYPE_COLOR, -1200, -400), color("Tint", WHITE, -1200, -150), -850, -300)

    # The grime picture is stretched over a larger area than the base texture, so the two never repeat together.
    grime_uv = node(unreal.MaterialExpressionTextureCoordinate, -1500, 150, u_tiling=0.37, v_tiling=0.37)
    grime_picture = picture("GrimeMask", "T_TS_Grime", sampler.SAMPLERTYPE_MASKS, -1200, 100)
    link(grime_uv, grime_picture, "UVs")
    amount = node(unreal.MaterialExpressionMultiply, -850, 150)
    link(grime_picture, amount, "A", "R")
    link(number("GrimeAmount", 0.5, -1200, 350), amount, "B")

    dirty = multiply(base, color("GrimeColor", (0.22, 0.17, 0.10), -850, -50), -600, -150)
    final_color = node(unreal.MaterialExpressionLinearInterpolate, -350, -250)
    link(base, final_color, "A")
    link(dirty, final_color, "B")
    link(amount, final_color, "Alpha")

    # Dirt is never shiny.
    rough = node(unreal.MaterialExpressionLinearInterpolate, -350, 100, const_b=0.95)
    link(number("Roughness", 0.7, -600, 80), rough, "A")
    link(amount, rough, "Alpha")

    glow = multiply(color("EmissiveColor", WHITE, -600, 300), number("EmissiveStrength", 0.0, -600, 500), -350, 350)

    outputs = unreal.MaterialProperty
    for source, target in (
        (final_color, outputs.MP_BASE_COLOR),
        (rough, outputs.MP_ROUGHNESS),
        (number("Metallic", 0.0, -350, 0), outputs.MP_METALLIC),
        (glow, outputs.MP_EMISSIVE_COLOR),
        (picture("NormalMap", "T_TS_Paint_N", sampler.SAMPLERTYPE_NORMAL, -350, 600), outputs.MP_NORMAL),
    ):
        if not edit.connect_material_property(source, "", target):
            ts.fail("could not connect %s" % target)
    material.set_editor_property("used_with_skeletal_mesh", True)  # Also for characters.
    edit.recompile_material(material)
    ts.save(material)
    return material


def build_steam():
    """See-through steam: a noise picture that moves up and fades out at the sides and the top.

    It only fits SM_Steam, whose sheets are 60 wide and 200 high. One texture repeat is 200 cm,
    so U runs from -0.15 to 0.15 there, and V from 1 (floor) to 0 (top).
    """
    material = ts.create(MATERIALS + "/M_TS_Steam", unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(material)
    ts.set_all(material, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
               translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)

    def node(kind, x, y, **properties):
        made = edit.create_material_expression(material, kind, x, y)
        ts.set_all(made, **properties)
        return made

    def link(a, b, pin="", output=""):
        if not edit.connect_material_expressions(a, output, b, pin):
            ts.fail("steam: could not connect %s to %s.%s" % (a.get_name(), b.get_name(), pin))
        return b

    def multiply(a, b, x, y):
        made = node(unreal.MaterialExpressionMultiply, x, y)
        link(a, made, "A")
        return link(b, made, "B")

    uv = node(unreal.MaterialExpressionTextureCoordinate, -1400, 0)
    move = link(uv, node(unreal.MaterialExpressionPanner, -1200, -100, speed_x=0.02, speed_y=0.22), "Coordinate")
    noise = node(unreal.MaterialExpressionTextureSample, -1000, -100, texture=ts.load(TEXTURES + "/T_TS_Concrete"))
    link(move, noise, "UVs")
    contrast = node(unreal.MaterialExpressionPower, -750, -100, const_exponent=3.0)
    link(noise, contrast, "Base", "R")

    u = link(uv, node(unreal.MaterialExpressionComponentMask, -1200, 150, r=True, g=False, b=False, a=False))
    v = link(uv, node(unreal.MaterialExpressionComponentMask, -1200, 300, r=False, g=True, b=False, a=False))
    side = link(u, node(unreal.MaterialExpressionAbs, -1050, 150))
    side = link(side, node(unreal.MaterialExpressionDivide, -900, 150, const_b=0.15), "A")
    side = link(side, node(unreal.MaterialExpressionOneMinus, -750, 150))
    side = link(side, node(unreal.MaterialExpressionSaturate, -600, 150))
    shape = multiply(side, link(v, node(unreal.MaterialExpressionSaturate, -900, 300)), -450, 200)
    strength = node(unreal.MaterialExpressionScalarParameter, -450, 350, parameter_name="Strength", default_value=4.0)
    opacity = multiply(multiply(contrast, shape, -300, 0), strength, -150, 100)
    soft = link(opacity, node(unreal.MaterialExpressionDepthFade, 0, 100, fade_distance_default=25.0), "Opacity")
    white = node(unreal.MaterialExpressionConstant3Vector, 0, -100, constant=unreal.LinearColor(0.7, 0.75, 0.72, 1))
    # Room light hardly reaches see-through things, so the steam also glows a tiny bit.
    faint = node(unreal.MaterialExpressionConstant3Vector, 0, 250, constant=unreal.LinearColor(0.10, 0.11, 0.105, 1))
    if not (edit.connect_material_property(faint, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            and edit.connect_material_property(soft, "", unreal.MaterialProperty.MP_OPACITY)
            and edit.connect_material_property(white, "", unreal.MaterialProperty.MP_BASE_COLOR)):
        ts.fail("steam: could not connect the outputs")
    edit.recompile_material(material)
    ts.save(material)
    instance = ts.create(MATERIALS + "/MI_TS_Steam", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(instance, material)
    ts.save(instance)


def build_instance(master, name, settings):
    texture, tint, roughness, metallic, grime, glow, strength = settings
    instance = ts.create(MATERIALS + "/MI_TS_" + name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(instance, master)
    edit.set_material_instance_texture_parameter_value(instance, "BaseTexture", ts.load(TEXTURES + "/T_TS_" + texture))
    normal = TEXTURES + "/T_TS_" + (texture if texture != "Hazard" else "Paint") + "_N"
    edit.set_material_instance_texture_parameter_value(instance, "NormalMap", ts.load(normal))
    edit.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*tint, 1))
    for parameter, value in (("Roughness", roughness), ("Metallic", metallic), ("GrimeAmount", grime), ("EmissiveStrength", strength)):
        edit.set_material_instance_scalar_parameter_value(instance, parameter, value)
    if glow:
        edit.set_material_instance_vector_parameter_value(instance, "EmissiveColor", unreal.LinearColor(*glow, 1))
    edit.update_material_instance(instance)
    ts.save(instance)


count = import_textures()
master = build_master()
for surface, values in SURFACES.items():
    build_instance(master, surface, values)
build_steam()
unreal.log("MATERIALS OK: %d textures, %d surfaces" % (count, len(SURFACES)))
