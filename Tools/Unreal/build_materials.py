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
DEPTH = {"WallLower": 2.5, "Block": 2.5, "Brick": 2.5, "Asphalt": 2.0}

# 10.7: POM on surfaces that show a photo from a pack: (depth in cm, height picture). None = the photo itself, whose dark
# parts (grout between tiles, pits in concrete) then lie deeper. Only used when the packs are on this PC.
PHOTO_DEPTH = {
    "Floor": (1.2, None), "Wall": (0.6, None), "Concrete": (1.0, None),
    "ForestFloor": (3.0, "/Game/Advanced_Auto_Material/Textures/Ground/Brown_Mud/T_brown_mud_rocks_01_disp_4k"),
    "Soil": (3.0, "/Game/Advanced_Auto_Material/Textures/Ground/Brown_Mud/T_brown_mud_rocks_01_disp_4k"),
    "WetGround": (2.5, "/Game/Advanced_Auto_Material/Textures/Ground/Brown_Mud/T_brown_mud_rocks_01_disp_4k"),
    "Snow": (2.5, "/Game/Advanced_Auto_Material/Textures/Snow/Adv_Snow/T_Adv_Snow_Height"),
    "Rock": (4.0, "/Game/Advanced_Auto_Material/Textures/Rocks/Jagged_Granite_Cliff_Face/T_Jagged_Granite_Cliff_Face_Height"),
}

# How strong the small bumps are, 0 to 1. Clothes and skin would look like knitted rope with the full strength.
BUMPS = {"Uniform": 0.3, "Trousers": 0.3, "Vest": 0.35, "VestTrim": 0.35, "Glove": 0.3, "Hair": 0.6, "Skin": 0.12, "Lips": 0.1,
         # Smooth paint, plastic and glass. With the full strength they look like plaster.
         "Plastic": 0.10, "Beige": 0.10, "RedPaint": 0.08, "Glass": 0, "Water": 0, "Screen": 0, "CarPaint": 0.05, "Rubber": 0.25, "AmmoGreen": 0.3,
         "Paper": 0.15, "Void": 0, "LightWhite": 0, "LightRed": 0, "LightGreen": 0, "LightStatus": 0, "LightWarm": 0, "CableBlue": 0, "CableYellow": 0,
         "CableGrey": 0, "Cardboard": 0.2, "Fabric": 0.5, "Wood": 0.2, "Laminate": 0.15, "TentCloth": 0.25, "TentInside": 0.25, "WhitePaint": 0.06, "Chrome": 0.1, "VendingRed": 0.05, "VendingBlue": 0.05, "VendingArt": 0, "VendingSign": 0, "Products": 0, "AmmoLabels": 0, "MedLabels": 0, "Memos": 0, "Tape": 0, "MedkitGreen": 0.06, "PillAmber": 0, "Brass": 0.05, "LockerGrey": 0.25,
         "MonitorScreen": 0, "CoffeeBlack": 0, "Ice": 0.06,
         "EyeBall": 0, "EyeWhite": 0.1, "EyeIris": 0, "Teeth": 0.15, "Bone": 0.5, "SuitBlack": 0.35, "SuitGrey": 0.35, "DeadDark": 0.5}

# How often the texture repeats per 200 cm, for surfaces with a fine pattern. The others: once.
TILES = {"Fabric": 5, "Wood": 1.8, "Laminate": 1.5, "TentCloth": 6, "TentInside": 6, "Ice": 0.35}

# Snow on everything that looks up, 0 to 1.
SNOW = {"BarkSnow": 1.0, "RockSnow": 1.0, "MetalSnow": 1.0}

# Here the picture itself glows, like a lit sign, and not one color.
GLOW_PICTURE = ("VendingSign", "MonitorScreen")

GREY, WHITE = (0.5, 0.5, 0.5), (1, 1, 1)

# Photos of real surfaces, from the Fab packs in the project. Surface: (color, normal, ORM or None, tint, roughness, sizes
# per 200 cm). An "ORM" picture holds three black and white ones: shadow in the corners (red), roughness (green), metal (blue).
# The packs are not on GitHub. Without them a surface keeps our own drawn texture from SURFACES.
OF = "/Game/OvergrownFactoryENV/Textures/Tilable/T_"
AL = "/Game/Advanced_Auto_Material/Textures/"


def of(name):
    return OF + name + "_BC", OF + name + "_N", OF + name + "_ORM"


PHOTO = {
    "Wall":        (*of("ConcreteGrunge"), (0.95, 1.0, 0.78), 1.0, 0.6),
    "Concrete":    (*of("ConcreteGrunge"), (0.62, 0.62, 0.60), 1.0, 0.6),
    "Floor":       (*of("TileGround"), (2.3, 2.5, 2.6), 0.85, 1.0),
    "Metal":       (*of("PlainMetal"), (0.62, 0.66, 0.64), 1.0, 1.0),
    "Door":        (*of("PlainMetal"), (0.30, 0.38, 0.37), 1.0, 1.0),
    "PanelDark":   (*of("PlainMetal"), (0.085, 0.09, 0.095), 1.0, 1.0),
    "Trim":        (*of("PlainMetal"), (0.12, 0.14, 0.13), 1.0, 1.0),
    "Rust":        (*of("OldRust"), WHITE, 1.0, 1.0),
    "RoofSheet":   (*of("FactoryRoof"), (0.45, 0.42, 0.40), 1.0, 1.0),
    "Bark":        (*of("OakBark"), (0.55, 0.50, 0.45), 1.0, 1.5),
    "ForestFloor": (AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_diff_4k", AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_nor_dx_4k", None, (0.60, 0.56, 0.48), 0.95, 0.7),
    "Soil":        (AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_diff_4k", AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_nor_dx_4k", None, (0.60, 0.50, 0.42), 0.95, 1.0),
    "Rock":        (AL + "Rocks/Jagged_Granite_Cliff_Face/T_Jagged_Granite_Cliff_Face_BaseColor", AL + "Rocks/Jagged_Granite_Cliff_Face/T_Jagged_Granite_Cliff_Face_Normal", None, (0.7, 0.7, 0.7), 0.9, 1.0),
    "Snow":        (AL + "Snow/Adv_Snow/T_Adv_Snow_BaseColor", AL + "Snow/Adv_Snow/T_Adv_Snow_Normal", None, (0.80, 0.86, 0.95), 0.70, 0.55),
    "WetGround":   (AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_diff_4k", AL + "Ground/Brown_Mud/T_brown_mud_rocks_01_nor_dx_4k", None, (0.38, 0.31, 0.24), 0.42, 0.7),
    "Cardboard":   (OF + "ConcreteGrunge_BC", OF + "cardboard_N", OF + "cardboard_ORM", (0.50, 0.34, 0.20), 1.0, 1.0),
}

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
    "RoofSheet":   ("Metal", (0.20, 0.19, 0.18), 0.60, 0.3, 0.60, None, 0),
    "CableBlue":   ("Paint", (0.03, 0.09, 0.30), 0.50, 0, 0.15, None, 0),
    "CableYellow": ("Paint", (0.55, 0.38, 0.04), 0.50, 0, 0.15, None, 0),
    "CableGrey":   ("Paint", (0.30, 0.31, 0.32), 0.50, 0, 0.15, None, 0),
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
    "Snow":        ("Paint", (0.80, 0.86, 0.95), 0.70, 0, 0.02, None, 0),
    "WetGround":   ("Ground", (0.18, 0.14, 0.10), 0.42, 0, 0.30, None, 0),
    "Ice":         ("Ice", (0.42, 0.44, 0.46), 0.12, 0, 0.0, None, 0),
    "BarkSnow":    ("Bark", (0.17, 0.14, 0.115), 0.95, 0, 0.30, None, 0),
    "RockSnow":    ("Concrete", (0.20, 0.21, 0.20), 0.95, 0, 0.30, None, 0),
    "MetalSnow":   ("Metal", (0.36, 0.40, 0.38), 0.42, 0.5, 0.40, None, 0),
    "TentCloth":   ("Fabric", (0.75, 0.22, 0.04), 0.70, 0, 0.35, None, 0),
    "TentInside":  ("Fabric", (0.40, 0.14, 0.05), 0.90, 0, 0.35, None, 0),
    "LightWarm":   ("Paint", WHITE, 0.50, 0, 0, (1.0, 0.55, 0.18), 12.0),
    "WhitePaint":  ("Paint", (0.72, 0.73, 0.71), 0.32, 0, 0.22, None, 0),
    "Chrome":      ("Metal", (0.72, 0.73, 0.74), 0.20, 0.95, 0.08, None, 0),
    "VendingRed":  ("Paint", (0.42, 0.018, 0.022), 0.28, 0, 0.25, None, 0),
    "VendingBlue": ("Paint", (0.025, 0.06, 0.24), 0.28, 0, 0.25, None, 0),
    "VendingArt":  ("VendingArt", WHITE, 0.30, 0, 0.25, None, 0),
    "VendingSign": ("VendingArt", (0.4, 0.4, 0.4), 0.25, 0, 0, WHITE, 2.2),
    "Products":    ("Products", WHITE, 0.35, 0, 0, None, 0),
    "AmmoLabels":  ("AmmoLabels", WHITE, 0.55, 0, 0.25, None, 0),
    "MedLabels":   ("MedLabels", WHITE, 0.40, 0, 0.15, None, 0),
    "Memos":       ("Memos", WHITE, 0.85, 0, 0.20, None, 0),            # 10.9: printed paper, matte.
    "Tape":        ("Paint", (0.70, 0.66, 0.50), 0.35, 0, 0.10, None, 0),  # Yellowed sticky tape, a bit shiny.
    "MedkitGreen": ("Paint", (0.025, 0.16, 0.07), 0.35, 0, 0.30, None, 0),   # Hard plastic case.
    "PillAmber":   ("Paint", (0.32, 0.10, 0.012), 0.22, 0, 0.10, None, 0),   # The brown-orange of a pharmacy bottle.
    "LockerGrey":  ("Metal", (0.20, 0.22, 0.21), 0.45, 0.6, 0.45, None, 0),
    "Brass":       ("Metal", (0.55, 0.38, 0.12), 0.30, 1.0, 0.25, None, 0),
    "MonitorScreen": ("Monitor", (0.05, 0.05, 0.05), 0.12, 0, 0, WHITE, 2.0),
    "CoffeeBlack": ("Paint", (0.02, 0.01, 0.006), 0.06, 0, 0, None, 0),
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
        elif name.endswith(("Grime", "_H", "Flakes", "Rain")):
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
        elif "Spruce" in name:
            # Small copies for far away blur the needles. This keeps as many of them visible as before, or the trees go bald.
            texture.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, 0.4))
        ts.save(texture)
    return len(tasks)


WALK = """
// V points from the surface to the camera. Go the other way: into the surface, layer by layer.
float3 V = normalize(ViewDir);
int Steps = (int)lerp(40, 10, saturate(V.z));
float2 Dx = ddx(UV), Dy = ddy(UV);
float2 Move = -V.xy / max(V.z, 0.2) * Depth / Steps;
float2 P = UV;
float Layer = 1, Before = 1, H = HeightMap.SampleGrad(HeightMapSampler, P * Tile, Dx * Tile, Dy * Tile).r;
for (int i = 0; i < Steps && H < Layer; i++)
{
    Before = Layer - H;
    P += Move;
    Layer -= 1.0 / Steps;
    H = HeightMap.SampleGrad(HeightMapSampler, P * Tile, Dx * Tile, Dy * Tile).r;
}
// The hit lies between the last two layers.
float After = H - Layer;
return lerp(P, P - Move, saturate(After / max(After + Before, 0.0001)) * (Layer < 1));
"""


# 10.14: rain rings on wet ground. The ground is cut into cells of RippleSize cm; in each cell (and in a second, shifted grid)
# a drop lands at a random spot and time, and a ring runs outward and fades. The rings tilt the surface's normal, so they
# catch the light like real ripples. Only on surfaces that look up, and only where UseRain is switched on (RAIN below).
RIPPLES = """
float2 Sum = 0;
for (int Grid = 0; Grid < 2; Grid++)
{
    float2 Q = Pos.xy / Size * (1.0 + Grid * 0.73) + Grid * 17.3;
    float2 Cell = floor(Q);
    for (int Y = -1; Y <= 1; Y++)
    for (int X = -1; X <= 1; X++)
    {
        float2 C = Cell + float2(X, Y);
        float2 R = frac(sin(float2(dot(C, float2(127.1, 311.7)), dot(C, float2(269.5, 183.3)))) * 43758.5453);
        float Age = frac(Time * Speed * (0.8 + 0.4 * R.y) + R.x * 7.13);
        float2 D = Q - (C + 0.2 + 0.6 * R);
        float Far = length(D);
        float Ring = Far - Age * 0.9;
        float Wave = sin(Ring * 45.0) * exp(-Ring * Ring * 150.0) * (1.0 - Age) * (1.0 - Age);
        Sum += D / max(Far, 0.001) * Wave;
    }
}
return float3(Sum * Strength * saturate((N.z - 0.6) * 3.0), 0);
"""

RAIN = {"WetGround": 3.0}


def rain_rings(node, link, number, bumps):
    """The normal with rain rings added, for surfaces that switch on UseRain. See RIPPLES above."""
    pins = []
    for name in ("Pos", "Time", "N", "Size", "Speed", "Strength"):
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    rings = node(unreal.MaterialExpressionCustom, 150, 800, code=RIPPLES, inputs=pins, description="Rain rings",
                 output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    link(node(unreal.MaterialExpressionWorldPosition, -100, 750), rings, "Pos")
    link(node(unreal.MaterialExpressionTime, -100, 800), rings, "Time")
    link(node(unreal.MaterialExpressionVertexNormalWS, -100, 850), rings, "N")
    link(number("RippleSize", 25.0, -100, 900), rings, "Size")
    link(number("RippleSpeed", 1.1, -100, 950), rings, "Speed")
    link(number("RippleStrength", 0.6, -100, 1000), rings, "Strength")
    added = node(unreal.MaterialExpressionAdd, 350, 700)
    link(bumps, added, "A")
    link(rings, added, "B")
    tidy = node(unreal.MaterialExpressionNormalize, 500, 700)
    link(added, tidy, "VectorInput")
    switch = node(unreal.MaterialExpressionStaticSwitchParameter, 650, 650, parameter_name="UseRain", default_value=False)
    link(tidy, switch, "True")
    link(bumps, switch, "False")
    return switch


def depth_uv(material, node, link, number):
    """Texture coordinates, moved by the height map for surfaces that switch on UseDepth. See DEPTH above."""
    flat = node(unreal.MaterialExpressionTextureCoordinate, -2200, -500)
    view = node(unreal.MaterialExpressionTransform, -2200, -350,
                transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    link(node(unreal.MaterialExpressionCameraVectorWS, -2400, -350), view, "")
    # Our height maps are plain numbers ("masks"); the packs' are colour pictures (sRGB). A texture input takes only one kind,
    # so there are two walkers, and HeightFromPhoto picks one (10.7).
    walkers = []
    for y, parameter, default, sampler in ((-200, "HeightMap", "/T_TS_Block_H", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
                                           (-50, "HeightPhoto", "/T_TS_Paint", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)):
        height = node(unreal.MaterialExpressionTextureObjectParameter, -2200, y, parameter_name=parameter,
                      texture=ts.load(TEXTURES + default), sampler_type=sampler)
        inputs = []
        for name in ("UV", "ViewDir", "HeightMap", "Depth", "Tile"):
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            inputs.append(pin)
        walk = node(unreal.MaterialExpressionCustom, -1900, y - 150, code=WALK, inputs=inputs, description="POM",
                    output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2)
        link(flat, walk, "UV")
        link(view, walk, "ViewDir")
        link(height, walk, "HeightMap")
        link(number("Depth", 0.0125, -2200, 0), walk, "Depth")
        link(number("Tiling", 1.0, -2200, 100), walk, "Tile")
        walkers.append(walk)
    walk = node(unreal.MaterialExpressionStaticSwitchParameter, -1750, -300, parameter_name="HeightFromPhoto", default_value=False)
    link(walkers[1], walk, "True")
    link(walkers[0], walk, "False")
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
    uv = multiply(uv, number("Tiling", 1.0, -1600, -150), -1400, -400)
    link(uv, base_picture, "UVs")
    link(uv, normal_picture, "UVs")
    orm = picture("OrmMap", "T_TS_Grime", sampler.SAMPLERTYPE_MASKS, -1200, 600)
    link(uv, orm, "UVs")

    def from_photo(output, otherwise, x, y):
        """One part of the ORM picture, or a plain number for surfaces without one."""
        switch = node(unreal.MaterialExpressionStaticSwitchParameter, x, y, parameter_name="UseOrm", default_value=False)
        link(orm, switch, "True", output)
        link(node(unreal.MaterialExpressionConstant, x - 150, y + 100, r=otherwise), switch, "False")
        return switch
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
    link(multiply(number("Roughness", 0.7, -850, 400), from_photo("G", 1.0, -850, 550), -600, 80), rough, "A")
    link(amount, rough, "Alpha")

    glow = multiply(color("EmissiveColor", WHITE, -600, 300), number("EmissiveStrength", 0.0, -600, 500), -350, 350)
    shown = node(unreal.MaterialExpressionLinearInterpolate, -500, 400, const_a=1.0)
    link(base_picture, shown, "B")
    link(number("GlowPicture", 0.0, -700, 450), shown, "Alpha")
    glow = multiply(glow, shown, -200, 350)

    bumps = node(unreal.MaterialExpressionLinearInterpolate, -100, 600)
    link(node(unreal.MaterialExpressionConstant3Vector, -350, 850, constant=unreal.LinearColor(0, 0, 1, 1)), bumps, "A")  # Flat.
    link(normal_picture, bumps, "B")
    link(number("BumpAmount", 1.0, -350, 950), bumps, "Alpha")

    # Snow lies on what looks up. The grime picture makes its edge ragged.
    up = node(unreal.MaterialExpressionVertexNormalWS, -600, -700)
    pins = []
    for name in ("N", "Ragged", "Amount"):
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    snow = node(unreal.MaterialExpressionCustom, -350, -650, inputs=pins, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                code="return saturate((N.z - 0.30 + (Ragged - 0.3) * 0.7) * 5) * Amount;")
    link(up, snow, "N")
    link(grime_picture, snow, "Ragged", "R")
    link(number("Snow", 0.0, -600, -550), snow, "Amount")
    white = node(unreal.MaterialExpressionLinearInterpolate, -100, -350)
    link(final_color, white, "A")
    link(node(unreal.MaterialExpressionConstant3Vector, -350, -450, constant=unreal.LinearColor(0.78, 0.84, 0.92, 1)), white, "B")
    link(snow, white, "Alpha")
    final_color = white
    dull = node(unreal.MaterialExpressionLinearInterpolate, -100, 100, const_b=0.75)
    link(rough, dull, "A")
    link(snow, dull, "Alpha")
    rough = dull

    outputs = unreal.MaterialProperty
    for source, target in (
        (final_color, outputs.MP_BASE_COLOR),
        (rough, outputs.MP_ROUGHNESS),
        (number("Metallic", 0.0, -350, 0), outputs.MP_METALLIC),
        (glow, outputs.MP_EMISSIVE_COLOR),
        (rain_rings(node, link, number, bumps), outputs.MP_NORMAL),
        (from_photo("R", 1.0, -600, 900), outputs.MP_AMBIENT_OCCLUSION),
    ):
        if not edit.connect_material_property(source, "", target):
            ts.fail("could not connect %s" % target)
    material.set_editor_property("used_with_skeletal_mesh", True)  # Also for characters.
    material.set_editor_property("used_with_nanite", True)         # And for models with many triangles,
    material.set_editor_property("used_with_instanced_static_meshes", True)   # and for AScatter.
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
                             ("BumpAmount", BUMPS.get(name, 1.0)), ("Snow", SNOW.get(name, 0.0)), ("GlowPicture", 1.0 if name in GLOW_PICTURE else 0.0)):
        edit.set_material_instance_scalar_parameter_value(instance, parameter, value)
    if glow:
        edit.set_material_instance_vector_parameter_value(instance, "EmissiveColor", unreal.LinearColor(*glow, 1))
    if name in DEPTH:
        edit.set_material_instance_texture_parameter_value(instance, "HeightMap", ts.load(TEXTURES + "/T_TS_" + texture + "_H"))
        edit.set_material_instance_scalar_parameter_value(instance, "Depth", DEPTH[name] / 200.0)  # One repeat is 200 cm.
    edit.set_material_instance_static_switch_parameter_value(instance, "UseDepth", name in DEPTH)
    edit.set_material_instance_static_switch_parameter_value(instance, "UseRain", name in RAIN)
    if name in RAIN:
        edit.set_material_instance_scalar_parameter_value(instance, "RippleStrength", RAIN[name])
    photo = PHOTO.get(name) or PHOTO.get(name.replace("Snow", "") if name in SNOW else name)
    found = bool(photo) and all(ts.assets.does_asset_exist(path) for path in photo[:3] if path)
    if found:
        color_map, normal_map, orm_map, photo_tint, photo_rough, tiling = photo
        for parameter, path in (("BaseTexture", color_map), ("NormalMap", normal_map), ("OrmMap", orm_map)):
            if path:
                edit.set_material_instance_texture_parameter_value(instance, parameter, ts.load(path))
        edit.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*photo_tint, 1))
        edit.set_material_instance_scalar_parameter_value(instance, "Roughness", photo_rough)
    edit.set_material_instance_scalar_parameter_value(instance, "Tiling", photo[5] if found else TILES.get(name, 1.0))
    deep = PHOTO_DEPTH.get(name) if found else None
    if deep and (deep[1] is None or ts.assets.does_asset_exist(deep[1])):
        edit.set_material_instance_texture_parameter_value(instance, "HeightPhoto", ts.load(deep[1] or photo[0]))
        edit.set_material_instance_scalar_parameter_value(instance, "Depth", deep[0] / 200.0)
        edit.set_material_instance_static_switch_parameter_value(instance, "UseDepth", True)
        edit.set_material_instance_static_switch_parameter_value(instance, "HeightFromPhoto", True)
    edit.set_material_instance_static_switch_parameter_value(instance, "UseOrm", bool(found and photo[2]))
    edit.update_material_instance(instance)
    ts.save(instance)


count = import_textures()
master = build_master()
for surface, values in SURFACES.items():
    build_instance(master, surface, values)
build_steam()
unreal.log("MATERIALS OK: %d textures, %d surfaces" % (count, len(SURFACES)))
