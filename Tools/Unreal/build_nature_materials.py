"""Materials that do not fit the recipe of M_TS_Surface: needles, falling snow and rain, northern lights, and see-through bottles.

Run build_materials.py first, because it imports the pictures. Safe to re-run.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

TEXTURES = ts.GENERATED + "/Textures/T_TS_"
MATERIALS = ts.GENERATED + "/Materials/"
edit = unreal.MaterialEditingLibrary
OUT = unreal.MaterialProperty
FLOAT1, FLOAT3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


class Recipe:
    """A new, empty material, with short ways to add and connect nodes."""

    def __init__(self, name, **settings):
        self.name = name
        self.material = ts.create(MATERIALS + name, unreal.Material, unreal.MaterialFactoryNew())
        edit.delete_all_material_expressions(self.material)
        ts.set_all(self.material, **settings)

    def node(self, kind, **properties):
        made = edit.create_material_expression(self.material, kind, 0, 0)
        ts.set_all(made, **properties)
        return made

    def link(self, a, b, pin="", output=""):
        if not edit.connect_material_expressions(a, output, b, pin):
            ts.fail("%s: could not connect %s to %s.%s" % (self.name, a.get_name(), b.get_name(), pin))
        return b

    def number(self, name, value):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)

    def formula(self, code, kind, **inputs):
        pins = []
        for title in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", title)
            pins.append(pin)
        made = self.node(unreal.MaterialExpressionCustom, code=code, inputs=pins, output_type=kind)
        for title, source in inputs.items():
            source, output = source if isinstance(source, tuple) else (source, "")
            self.link(source, made, title, output)
        return made

    def out(self, target, source, output=""):
        if not edit.connect_material_property(source, output, target):
            ts.fail("%s: could not connect %s" % (self.name, target))

    def finish(self):
        edit.layout_material_expressions(self.material)
        edit.recompile_material(self.material)
        ts.save(self.material)
        return self.material


def instance(name, parent, pictures=(), numbers=()):
    made = ts.create(MATERIALS + "MI_TS_" + name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(made, parent)
    for parameter, texture in pictures:
        edit.set_material_instance_texture_parameter_value(made, parameter, ts.load(TEXTURES + texture))
    for parameter, value in numbers:
        edit.set_material_instance_scalar_parameter_value(made, parameter, value)
    edit.update_material_instance(made)
    ts.save(made)


def needles():
    """Flat pictures of boughs. Light from behind shines through, and the light comes mostly from above, so you do not see that they are flat."""
    m = Recipe("M_TS_Foliage", blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, tangent_space_normal=False, opacity_mask_clip_value=0.4,
               shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    picture = m.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="BaseTexture", texture=ts.load(TEXTURES + "Spruce"))
    # No two trees have exactly the same green. Near the trunk it is darker, because the light does not get there.
    color = m.formula("return C * Bright * lerp(0.78, 1.18, R) * lerp(0.45, 1.1, saturate((1 - UV.y) * 1.4));", FLOAT3, C=(picture, "RGB"), Bright=m.number("Bright", 1.0),
                      R=m.node(unreal.MaterialExpressionPerInstanceRandom), UV=m.node(unreal.MaterialExpressionTextureCoordinate))
    m.out(OUT.MP_BASE_COLOR, color)
    m.out(OUT.MP_OPACITY_MASK, picture, "A")
    m.out(OUT.MP_ROUGHNESS, m.number("Roughness", 0.75))
    m.out(OUT.MP_SUBSURFACE_COLOR, m.formula("return C * 0.35;", FLOAT3, C=color))
    m.out(OUT.MP_NORMAL, m.formula("return normalize(N * 0.6 + float3(0, 0, 0.7));", FLOAT3, N=m.node(unreal.MaterialExpressionVertexNormalWS)))
    ts.set_all(m.material, used_with_instanced_static_meshes=True)
    parent = m.finish()
    instance("Spruce", parent, [("BaseTexture", "Spruce")], [("Bright", 1.0), ("Roughness", 0.55)])
    instance("SpruceSnow", parent, [("BaseTexture", "SpruceSnow")], [("Bright", 0.95), ("Roughness", 0.8)])


def weather():
    """The picture slides down (UV.y counts downward, so subtracting moves it down). It adds light, so it needs no shadow and no sorting."""
    m = Recipe("M_TS_Weather", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    uv = m.node(unreal.MaterialExpressionTextureCoordinate)
    move = m.formula("return UV + float2(Side * T + 0.02 * sin(T * 0.9 + UV.y * 5) * Sway, -Speed * T);", unreal.CustomMaterialOutputType.CMOT_FLOAT2, UV=uv,
                     T=m.node(unreal.MaterialExpressionTime), Speed=m.number("Speed", 0.3), Side=m.number("Side", 0.05), Sway=m.number("Sway", 1.0))
    picture = m.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="Picture", texture=ts.load(TEXTURES + "Flakes"),
                     sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    m.link(move, picture, "UVs")
    soft = m.node(unreal.MaterialExpressionDepthFade, fade_distance_default=40.0)
    m.link(m.formula("return P;", FLOAT1, P=(picture, "R")), soft, "Opacity")
    m.out(OUT.MP_EMISSIVE_COLOR, m.formula("return float3(0.80, 0.90, 1.0) * P * Bright;", FLOAT3, P=soft, Bright=m.number("Bright", 0.2)))
    parent = m.finish()
    instance("Snowfall", parent, [("Picture", "Flakes")], [("Speed", 0.30), ("Side", 0.07), ("Sway", 1.0), ("Bright", 0.30)])
    instance("Rainfall", parent, [("Picture", "Rain")], [("Speed", 2.6), ("Side", 0.10), ("Sway", 0.0), ("Bright", 0.05)])


def aurora():
    m = Recipe("M_TS_Aurora", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    m.material.set_editor_property("use_translucency_vertex_fog", False)       # It is far above the fog.
    uv = m.node(unreal.MaterialExpressionTextureCoordinate)
    time = m.node(unreal.MaterialExpressionTime)

    def rays(width, speed):
        """Upright stripes: the picture is read along one line only, and slides sideways."""
        at = m.formula("return float2(UV.x * %s + T * %s, 0.31 + T * 0.004);" % (width, speed), unreal.CustomMaterialOutputType.CMOT_FLOAT2, UV=uv, T=time)
        return m.link(at, m.node(unreal.MaterialExpressionTextureSample, texture=ts.load(TEXTURES + "Grime"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS), "UVs"), "R"
    # Unreal counts UV.y downward: 1 at the sharp lower edge, 0 at the top, where it fades out.
    glow = m.formula("""
float Up = 1 - UV.y;
float Shape = smoothstep(0, 0.10, Up) * pow(saturate(1 - Up), 1.7);
float Ray = saturate(Fine * 1.6) * 0.65 + saturate(Wide * 1.8) * 0.9;
float End = 1 - smoothstep(5200, 8300, abs(P.y - O.y));
float3 C = lerp(float3(0.10, 1.0, 0.45), float3(0.45, 0.16, 0.85), smoothstep(0.25, 0.8, Up));
return C * Shape * (0.12 + Ray * Ray) * End * Bright;
""", FLOAT3, UV=uv, Fine=rays("2.7", "0.011"), Wide=rays("0.45", "-0.006"), Bright=m.number("Bright", 0.8),
                     P=m.node(unreal.MaterialExpressionWorldPosition), O=m.node(unreal.MaterialExpressionObjectPositionWS))
    m.out(OUT.MP_EMISSIVE_COLOR, glow)
    instance("Aurora", m.finish())


def light_beam():
    """The visible cone of the flashlight: light that hits dust in the air. Brightest at the lamp, gone after a few metres,
    soft at its sides, and it never shows a hard line where it touches a wall."""
    m = Recipe("M_TS_LightBeam", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    uv = m.node(unreal.MaterialExpressionTextureCoordinate)
    edge = m.node(unreal.MaterialExpressionFresnel, exponent=1.0, base_reflect_fraction=0.0)
    soft = m.node(unreal.MaterialExpressionDepthFade, fade_distance_default=60.0)
    near = m.node(unreal.MaterialExpressionCameraPositionWS)
    glow = m.formula("""
float Along = 1 - UV.y;                                   // Unreal counts UV.y downward: 0 at the far end.
float Shape = smoothstep(0.0, 0.04, Along) * pow(saturate(1 - Along), 1.8);
float Side = pow(saturate(1 - Edge), 1.5);                 // Looking at the cone's edge = little dust in the way.
float Close = saturate(distance(Cam, P) / 120);           // Fades when a piece of it is right in front of the camera.
// Is the camera inside the cone? Then you would look through its walls everywhere and see only fog. Here, in the cone's own
// numbers (tip at 0, 100 long along X, 44 wide at the end), it fades out.
float Radius = length(Local.yz);
float Inside = smoothstep(-15, 10, Local.x) * (1 - smoothstep(0.44 * max(Local.x, 0) + 0.4 - 6, 0.44 * max(Local.x, 0) + 0.4 + 10, Radius));
return float3(1.0, 0.93, 0.80) * Shape * Side * Soft * Close * (1 - 0.9 * Inside) * Bright;
""", FLOAT3, UV=uv, Edge=edge, Soft=soft, Cam=near, P=m.node(unreal.MaterialExpressionWorldPosition), Bright=m.number("Bright", 0.35),
                     Local=m.link(near, m.node(unreal.MaterialExpressionTransformPosition, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
                                                    transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)))
    m.out(OUT.MP_EMISSIVE_COLOR, glow)
    instance("LightBeam", m.finish())


def bottles():
    """See-through plastic with water in it. At the edges you look through more of it, so there it is darker and shinier."""
    m = Recipe("M_TS_Bottle", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    tint = m.node(unreal.MaterialExpressionVectorParameter, parameter_name="Tint", default_value=unreal.LinearColor(0.3, 0.5, 0.6, 1))
    edge = m.node(unreal.MaterialExpressionFresnel, exponent=2.2, base_reflect_fraction=0.0)
    m.out(OUT.MP_BASE_COLOR, tint)
    m.out(OUT.MP_ROUGHNESS, m.node(unreal.MaterialExpressionConstant, r=0.06))
    m.out(OUT.MP_OPACITY, m.formula("return lerp(Middle, Side, E);", FLOAT1, Middle=m.number("Middle", 0.2), Side=m.number("Side", 0.75), E=edge))
    parent = m.finish()
    for name, color, middle, side in (("BottleWater", (0.16, 0.38, 0.55), 0.22, 0.8), ("WaterInside", (0.05, 0.16, 0.24), 0.30, 0.55), ("BottleClear", (0.45, 0.55, 0.60), 0.12, 0.6),
                                      ("BottleAmber", (0.30, 0.12, 0.02), 0.78, 0.95), ("BottleDark", (0.06, 0.01, 0.09), 0.85, 0.97)):
        instance(name, parent, (), [("Middle", middle), ("Side", side)])
        made = ts.load(MATERIALS + "MI_TS_" + name)
        edit.set_material_instance_vector_parameter_value(made, "Tint", unreal.LinearColor(*color, 1))
        edit.update_material_instance(made)
        ts.save(made)


def bullet_holes():
    """9.9: decals for bullet holes. One picture holds four holes (2 x 2); each instance shows one of them (TileU, TileV)."""
    m = Recipe("M_TS_BulletHole", material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    tile = m.formula("return UV * 0.5 + float2(U, V) * 0.5;", unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                     UV=m.node(unreal.MaterialExpressionTextureCoordinate), U=m.number("TileU", 0.0), V=m.number("TileV", 0.0))
    color = m.link(tile, m.node(unreal.MaterialExpressionTextureSample, texture=ts.load(TEXTURES + "BulletHoles")), "UVs")
    dent = m.link(tile, m.node(unreal.MaterialExpressionTextureSample, texture=ts.load(TEXTURES + "BulletHoles_N"),
                              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), "UVs")
    m.out(OUT.MP_BASE_COLOR, color, "RGB")
    m.out(OUT.MP_OPACITY, color, "A")
    m.out(OUT.MP_NORMAL, dent, "RGB")
    m.out(OUT.MP_ROUGHNESS, m.node(unreal.MaterialExpressionConstant, r=0.8))
    parent = m.finish()
    for name, u, v in (("Pistol_A", 0, 0), ("Pistol_B", 1, 0), ("Shotgun_A", 0, 1), ("Shotgun_B", 1, 1)):
        instance("BulletHole_" + name, parent, (), [("TileU", u), ("TileV", v)])


def leak():
    """10.8: water stains running down a wall. The picture comes from the factory pack (only pointed to, not copied); the
    pack's own decal has hard edges, so this one fades out on all four sides and is a little lighter."""
    pack = "/Game/OvergrownFactoryENV/Textures/Decal/T_LeakDecal_"
    if not ts.assets.does_asset_exist(pack + "BC"):
        return   # The pack is not on this PC (it is not on GitHub).
    m = Recipe("M_TS_Leak", material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = m.node(unreal.MaterialExpressionTextureCoordinate)
    color = m.link(uv, m.node(unreal.MaterialExpressionTextureSample, texture=ts.load(pack + "BC")), "UVs")
    bump = m.link(uv, m.node(unreal.MaterialExpressionTextureSample, texture=ts.load(pack + "N"),
                             sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), "UVs")
    # 1 in the middle, 0 at every edge: no hard ends, no line where two stains meet.
    fade = m.formula("float2 d = min(UV, 1 - UV); return smoothstep(0, Edge, d.x) * smoothstep(0, Edge, d.y) * A * Strength;", FLOAT1,
                     UV=uv, A=(color, "A"), Edge=m.number("Edge", 0.18), Strength=m.number("Strength", 0.75))
    m.out(OUT.MP_BASE_COLOR, m.formula("return C * Tint;", FLOAT3, C=(color, "RGB"),
                                       Tint=m.node(unreal.MaterialExpressionVectorParameter, parameter_name="Tint",
                                                   default_value=unreal.LinearColor(0.8, 0.75, 0.65, 1))))
    m.out(OUT.MP_OPACITY, fade)
    m.out(OUT.MP_NORMAL, bump, "RGB")
    m.out(OUT.MP_ROUGHNESS, m.node(unreal.MaterialExpressionConstant, r=0.45))   # Still a little wet.
    m.finish()


needles()
leak()
light_beam()
bottles()
weather()
aurora()
bullet_holes()
unreal.log("NATURE MATERIALS OK")
