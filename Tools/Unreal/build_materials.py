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

# Depth of surfaces with a height map, in cm. This is POM (parallax occlusion mapping): for every pixel the material
# walks along your line of sight until it hits the height map. Bricks then really hide the joint behind them, while
# the wall stays one flat polygon. It costs more than a normal map, so only these surfaces use it.
DEPTH = {"WallLower": 2.5, "Block": 2.5, "Brick": 2.5, "Bark": 4.0, "ForestFloor": 6.0, "Asphalt": 2.0}

# How strong the small bumps are, 0 to 1. Clothes and skin would look like knitted rope with the full strength.
BUMPS = {"Uniform": 0.3, "Trousers": 0.3, "Vest": 0.35, "VestTrim": 0.35, "Glove": 0.3, "Hair": 0.6, "Skin": 0.12, "Lips": 0.1,
         "EyeBall": 0, "EyeWhite": 0.1, "EyeIris": 0, "Teeth": 0.15, "Bone": 0.5, "SuitBlack": 0.35, "SuitGrey": 0.35, "DeadDark": 0.5}

GREY, WHITE = (0.5, 0.5, 0.5), (1, 1, 1)
# Surface: (texture, tint, roughness, metallic, grime 0..1, glow color, glow strength)
SURFACES = {
    "Wall":        ("Paint", (0.50, 0.52, 0.42), 0.75, 0, 0.55, None, 0),
    "WallLower":   ("Block", (0.15, 0.23, 0.18), 0.55, 0, 0.60, None, 0),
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
    "Bark":        ("Bark", (0.17, 0.14, 0.115), 0.95, 0, 0.40, None, 0),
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
    "Block":       ("Block", (0.50, 0.50, 0.46), 0.70, 0, 0.60, None, 0),
    "Brick":       ("Brick", (0.42, 0.19, 0.13), 0.90, 0, 0.60, None, 0),
    "ForestFloor": ("Ground", (0.26, 0.22, 0.17), 1.0, 0, 0.30, None, 0),
    "Asphalt":     ("Asphalt", (0.34, 0.34, 0.35), 0.60, 0, 0.50, None, 0),
    "Rock":        ("Concrete", (0.20, 0.21, 0.20), 0.95, 0, 0.70, None, 0),
    "Leaves":      ("Fabric", (0.05, 0.075, 0.035), 0.95, 0, 0.40, None, 0),
    "CarPaint":    ("Paint", (0.10, 0.13, 0.17), 0.28, 0.4, 0.60, None, 0),
    "Rubber":      ("Paint", (0.02, 0.02, 0.02), 0.90, 0, 0.40, None, 0),
    "Void":        ("Paint", (0, 0, 0), 1.0, 0, 0, None, 0),
    "Cardboard":   ("Paint", (0.38, 0.26, 0.15), 0.90, 0, 0.45, None, 0),
    "AmmoGreen":   ("Metal", (0.12, 0.15, 0.07), 0.60, 0.1, 0.45, None, 0),
    "WoodPale":    ("Wood", (0.62, 0.43, 0.25), 0.45, 0, 0.55, None, 0),
    "WoodDark":    ("Wood", (0.28, 0.16, 0.08), 0.45, 0, 0.45, None, 0),
    "Skin":        ("Paint", (0.62, 0.40, 0.29), 0.60, 0, 0.08, None, 0),
    "Lips":        ("Paint", (0.42, 0.20, 0.17), 0.55, 0, 0, None, 0),
    "Hair":        ("Fabric", (0.07, 0.045, 0.03), 0.80, 0, 0, None, 0),
    "EyeBall":     ("Paint", (0.85, 0.83, 0.78), 0.15, 0, 0, None, 0),
    "Uniform":     ("Fabric", (0.085, 0.125, 0.23), 0.90, 0, 0.12, None, 0),
    "Trousers":    ("Fabric", (0.035, 0.042, 0.07), 0.90, 0, 0.20, None, 0),
    "Vest":        ("Fabric", (0.035, 0.037, 0.042), 0.80, 0, 0.15, None, 0),
    "VestTrim":    ("Fabric", (0.08, 0.08, 0.085), 0.80, 0, 0.15, None, 0),
    "Gold":        ("Metal", (0.75, 0.52, 0.16), 0.35, 0.9, 0.15, None, 0),
    "Glove":       ("Fabric", (0.022, 0.022, 0.024), 0.75, 0, 0.10, None, 0),
    "EyeWhite":    ("EyeWhite", (0.95, 0.88, 0.84), 0.12, 0, 0, None, 0),
    "EyeIris":     ("EyeIris", WHITE, 0.08, 0, 0, (0.30, 0.04, 0.02), 0.5),
    "Flesh":       ("Concrete", (0.26, 0.035, 0.03), 0.30, 0, 0.30, None, 0),
    "Bone":        ("Concrete", (0.66, 0.58, 0.43), 0.65, 0, 0.65, None, 0),
    "Teeth":       ("Paint", (0.62, 0.52, 0.34), 0.35, 0, 0.35, None, 0),
    "Flash":       ("Paint", (1.0, 0.6, 0.2), 1.0, 0, 0, (1.0, 0.48, 0.12), 30.0),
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
        elif name.endswith("Grime") or name.endswith("_H"):
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
        ts.save(texture)
    return len(tasks)


WALK = """
// V points from the surface to the camera. Go the other way: into the surface, layer by layer.
float3 V = normalize(ViewDir);
int Steps = (int)lerp(40, 10, saturate(V.z));
float2 Dx = ddx(UV), Dy = ddy(UV);
float2 Move = -V.xy / max(V.z, 0.2) * Depth / Steps;
float2 P = UV;
float Layer = 1, Before = 1, H = HeightMap.SampleGrad(HeightMapSampler, P, Dx, Dy).r;
for (int i = 0; i < Steps && H < Layer; i++)
{
    Before = Layer - H;
    P += Move;
    Layer -= 1.0 / Steps;
    H = HeightMap.SampleGrad(HeightMapSampler, P, Dx, Dy).r;
}
// The hit lies between the last two layers.
float After = H - Layer;
return lerp(P, P - Move, saturate(After / max(After + Before, 0.0001)) * (Layer < 1));
"""


def depth_uv(material, node, link, number):
    """Texture coordinates, moved by the height map for surfaces that switch on UseDepth. See DEPTH above."""
    flat = node(unreal.MaterialExpressionTextureCoordinate, -2200, -500)
    view = node(unreal.MaterialExpressionTransform, -2200, -350,
                transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    link(node(unreal.MaterialExpressionCameraVectorWS, -2400, -350), view, "")
    height = node(unreal.MaterialExpressionTextureObjectParameter, -2200, -200, parameter_name="HeightMap",
                  texture=ts.load(TEXTURES + "/T_TS_Block_H"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    inputs = []
    for name in ("UV", "ViewDir", "HeightMap", "Depth"):
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        inputs.append(pin)
    walk = node(unreal.MaterialExpressionCustom, -1900, -350, code=WALK, inputs=inputs, description="POM",
                output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    link(flat, walk, "UV")
    link(view, walk, "ViewDir")
    link(height, walk, "HeightMap")
    link(number("Depth", 0.0125, -2200, 0), walk, "Depth")
    switch = node(unreal.MaterialExpressionStaticSwitchParameter, -1600, -400, parameter_name="UseDepth", default_value=False)
    link(walk, switch, "True")
    link(flat, switch, "False")
    return switch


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
    uv = depth_uv(material, node, link, number)
    base_picture = picture("BaseTexture", "T_TS_Paint", sampler.SAMPLERTYPE_COLOR, -1200, -400)
    normal_picture = picture("NormalMap", "T_TS_Paint_N", sampler.SAMPLERTYPE_NORMAL, -350, 600)
    link(uv, base_picture, "UVs")
    link(uv, normal_picture, "UVs")
    base = multiply(base_picture, color("Tint", WHITE, -1200, -150), -850, -300)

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

    bumps = node(unreal.MaterialExpressionLinearInterpolate, -100, 600)
    link(node(unreal.MaterialExpressionConstant3Vector, -350, 850, constant=unreal.LinearColor(0, 0, 1, 1)), bumps, "A")  # Flat.
    link(normal_picture, bumps, "B")
    link(number("BumpAmount", 1.0, -350, 950), bumps, "Alpha")

    outputs = unreal.MaterialProperty
    for source, target in (
        (final_color, outputs.MP_BASE_COLOR),
        (rough, outputs.MP_ROUGHNESS),
        (number("Metallic", 0.0, -350, 0), outputs.MP_METALLIC),
        (glow, outputs.MP_EMISSIVE_COLOR),
        (bumps, outputs.MP_NORMAL),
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
    normal = TEXTURES + "/T_TS_" + texture + "_N"
    if not ts.assets.does_asset_exist(normal):
        normal = TEXTURES + "/T_TS_Paint_N"
    edit.set_material_instance_texture_parameter_value(instance, "NormalMap", ts.load(normal))
    edit.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*tint, 1))
    for parameter, value in (("Roughness", roughness), ("Metallic", metallic), ("GrimeAmount", grime), ("EmissiveStrength", strength),
                             ("BumpAmount", BUMPS.get(name, 1.0))):
        edit.set_material_instance_scalar_parameter_value(instance, parameter, value)
    if glow:
        edit.set_material_instance_vector_parameter_value(instance, "EmissiveColor", unreal.LinearColor(*glow, 1))
    if name in DEPTH:
        edit.set_material_instance_texture_parameter_value(instance, "HeightMap", ts.load(TEXTURES + "/T_TS_" + texture + "_H"))
        edit.set_material_instance_scalar_parameter_value(instance, "Depth", DEPTH[name] / 200.0)  # One repeat is 200 cm.
    edit.set_material_instance_static_switch_parameter_value(instance, "UseDepth", name in DEPTH)
    edit.update_material_instance(instance)
    ts.save(instance)


count = import_textures()
master = build_master()
for surface, values in SURFACES.items():
    build_instance(master, surface, values)
build_steam()
unreal.log("MATERIALS OK: %d textures, %d surfaces" % (count, len(SURFACES)))
