"""Import the people made by Tools/Blender/make_people.py: pictures, materials, and bodies on Manny's skeleton.

Two master materials: M_TS_Skin lets light scatter under the surface, like real skin does. M_TS_Person is for everything
else. Both have dirt, blood and "Dead" settings, so one picture serves for a living guard and for a zombie.
Safe to re-run. It checks that every bone is exactly where Manny has it: otherwise his animations would not fit.
"""
import glob
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt", "Generated", "People")
DEST = ts.GENERATED + "/People"
TEXTURES = ts.GENERATED + "/Textures/"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
edit = unreal.MaterialEditingLibrary

# Dirt, blood and dead: 0 to 1.
STATE = {"Jimbo": (0.15, 0.0, 0.0), "ZombieA": (0.9, 0.9, 0.85), "ZombieB": (0.95, 0.8, 0.9), "ZombieC": (0.9, 0.9, 0.8),
         "Suit": (0.35, 0.15, 1.0), "SuitHeadless": (0.5, 0.6, 1.0), "CoatHeadless": (0.8, 0.45, 0.9)}

WHITE = (1, 1, 1)
# Slot: (picture or None, tint, roughness, metallic, fine bumps, their strength, see-through edges)
SLOTS = {
    "Skin": (None, WHITE, 0.46, 0, None, 0, False),
    "Eyes": (None, WHITE, 0.06, 0, None, 0, True),
    "Teeth": (None, WHITE, 0.30, 0, None, 0, False),
    "Brows": (None, (0.5, 0.45, 0.4), 0.70, 0, None, 0, True),
    "Lashes": (None, (0.3, 0.3, 0.3), 0.70, 0, None, 0, True),
    "Hair": (None, (0.75, 0.68, 0.6), 0.55, 0, None, 0, True),
    "HairCards": ("T_P_HairStrands", (0.85, 0.80, 0.75), 0.48, 0, None, 0, True),   # Single hairs over the hair, on Jimbo.
    "Shirt": (None, (0.50, 0.56, 0.70), 0.85, 0, "Fabric", 0.35, False),
    "Trousers": (None, (0.24, 0.24, 0.28), 0.85, 0, "Fabric", 0.35, False),
    "Cap": ("T_TS_Paint", (0.022, 0.028, 0.055), 0.88, 0, "Fabric", 0.7, False),
    "Vest": ("T_TS_Paint", (0.024, 0.026, 0.032), 0.86, 0, "Fabric", 0.9, False),
    "Webbing": ("T_TS_Paint", (0.034, 0.036, 0.042), 0.80, 0, "Fabric", 1.0, False),
    "Cargo": ("T_TS_Paint", (0.030, 0.032, 0.042), 0.85, 0, "Fabric", 0.4, False),
    "Undershirt": (None, (0.05, 0.05, 0.06), 0.90, 0, "Fabric", 0.4, False),
    "Earpiece": ("T_TS_Paint", (0.62, 0.50, 0.40), 0.22, 0, None, 0, False),
    "Cloth_toigo_gloves_short": (None, (0.16, 0.16, 0.17), 0.62, 0, "Fabric", 0.5, False),
    "Leather": ("T_TS_Paint", (0.022, 0.019, 0.017), 0.42, 0, "Concrete", 0.5, False),
    "Metal": ("T_TS_Metal", (0.62, 0.60, 0.56), 0.28, 1, None, 0, False),
    "Plastic": ("T_TS_Paint", (0.022, 0.022, 0.024), 0.50, 0, "Concrete", 0.2, False),
    "LampLens": ("T_TS_Paint", (1.0, 0.92, 0.78), 0.05, 0, None, 0, False),     # The chest lamp's glass. Glow set by C++.
    "Patch_Back": ("T_P_Patch_Back", WHITE, 0.85, 0, None, 0, True),
    "Patch_Cap": ("T_P_Patch_Cap", WHITE, 0.85, 0, None, 0, True),
    "Patch_Name": ("T_P_Patch_Name", WHITE, 0.30, 0.8, None, 0, False),
    "Patch_Badge": ("T_P_Patch_Badge", WHITE, 0.28, 0.9, None, 0, True),
    "Patch_Sleeve": ("T_P_Patch_Sleeve", WHITE, 0.85, 0, None, 0, True),
}
FADED = (0.34, 0.30, 0.42)                          # The yellow dungarees would glow in the dark.
CLOTH = (None, WHITE, 0.85, 0, "Fabric", 0.3, False)
SHOES = (None, WHITE, 0.50, 0, None, 0, False)


def import_pictures():
    tasks = []
    for path in sorted(glob.glob(SOURCE + "/T_P_*.png")):
        task = unreal.AssetImportTask()
        ts.set_all(task, filename=path, destination_path=DEST + "/Textures", destination_name=os.path.basename(path)[:-4],
                   automated=True, replace_existing=True, save=False)
        tasks.append(task)
    ts.tools.import_asset_tasks(tasks)
    for task in tasks:
        name = task.get_editor_property("destination_name")
        texture = ts.load(DEST + "/Textures/" + name)
        if name.endswith(("_normal", "_norm")):
            # MakeHuman's normal maps count upward, Unreal's downward. Without the flip all folds would look inside out.
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP, flip_green_channel=True)
        elif name.endswith("_ao"):
            ts.set_all(texture, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
        ts.save(texture)
    return len(tasks)


COLOR = """
float3 C = Base * Tint * lerp(1, AO, 0.8);
float Grey = dot(C, float3(0.3, 0.59, 0.11));
C = lerp(C, Grey * float3(0.72, 0.80, 0.62) * 0.75, Dead * DeadTint);   // No blood under the skin any more.
C = lerp(C, C * float3(0.30, 0.24, 0.16) + float3(0.006, 0.004, 0.002), Filth);
return lerp(C, float3(0.10, 0.006, 0.004), Wet);
"""


BLOOD = """
float Near = exp(-dot(P - float3(0, 14, 148), P - float3(0, 14, 148)) / 500.0);      // Mouth and chest.
Near = max(Near, smoothstep(46, 60, abs(P.x)) * 0.8);                                // Hands.
float Edge = M + G * 0.5 + Near * 0.37;
return smoothstep(0.40, 0.46, Edge + (Amount - 1) * 0.15) * step(0.01, Amount);
"""

FILTH = """
float Low = saturate(1 - P.z / 70);
return saturate((G * 2.6 + M * 1.6 + 0.12 + Low * 0.45) * Amount);
"""


def build_master(name, skin):
    material = ts.create(ts.GENERATED + "/Materials/" + name, unreal.Material, unreal.MaterialFactoryNew())
    edit.delete_all_material_expressions(material)
    if skin:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)

    def node(kind, x, y, **properties):
        made = edit.create_material_expression(material, kind, x, y)
        ts.set_all(made, **properties)
        return made

    def link(a, b, pin="", output=""):
        if not edit.connect_material_expressions(a, output, b, pin):
            ts.fail("%s: could not connect %s to %s.%s" % (name, a.get_name(), b.get_name(), pin))
        return b

    def number(title, value, x, y):
        return node(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=title, default_value=value)

    def picture(title, texture, sampler, x, y, uv=None):
        made = node(unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=title, texture=ts.load(TEXTURES + texture), sampler_type=sampler)
        if uv:
            link(uv, made, "UVs")
        return made

    def tiled(title, value, x, y):
        uv = node(unreal.MaterialExpressionTextureCoordinate, x, y)
        made = node(unreal.MaterialExpressionMultiply, x + 200, y)
        link(uv, made, "A")
        return link(number(title, value, x, y + 120), made, "B")

    def formula(code, kind, x, y, **inputs):
        pins = []
        for title in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", title)
            pins.append(pin)
        made = node(unreal.MaterialExpressionCustom, x, y, code=code, inputs=pins, output_type=kind)
        for title, source in inputs.items():
            source, output = source if isinstance(source, tuple) else (source, "")
            link(source, made, title, output)
        return made
    one, three = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    sampler = unreal.MaterialSamplerType

    base = picture("BaseTexture", "T_TS_Paint", sampler.SAMPLERTYPE_COLOR, -1500, -500)
    occlusion = picture("OcclusionMap", "T_TS_Grime", sampler.SAMPLERTYPE_MASKS, -1500, -250)
    use_occlusion = number("OcclusionAmount", 0, -1500, 0)
    shade = formula("return lerp(1, AO, Amount);", one, -1100, -200, AO=(occlusion, "R"), Amount=use_occlusion)
    grime = picture("GrimeMask", "T_TS_Grime", sampler.SAMPLERTYPE_MASKS, -1500, 100, tiled("GrimeTiling", 1.7, -2000, 100))
    spots = picture("BloodMask", "T_TS_Grime", sampler.SAMPLERTYPE_MASKS, -1500, 350, tiled("BloodTiling", 0.83, -2000, 400))
    # Where on the body, in its standard pose (z is up, y to the front): blood around the mouth, the chest and the hands, mud on the legs.
    # Only the points of the model know this; the interpolator hands it on to the pixels between them.
    place = link(node(unreal.MaterialExpressionPreSkinnedPosition, -2200, 700), node(unreal.MaterialExpressionVertexInterpolator, -2000, 700))
    wet = formula(BLOOD, one, -1100, 350, M=(spots, "R"), G=(grime, "R"), Amount=number("Blood", 0, -1500, 600), P=place)
    filth = formula(FILTH, one, -1100, 100, G=(grime, "R"), M=(spots, "R"), Amount=number("Dirt", 0, -1500, 700), P=place)
    tint = node(unreal.MaterialExpressionVectorParameter, -1100, -650, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    color = formula(COLOR, three, -600, -300, Base=(base, "RGB"), Tint=tint, AO=shade, Filth=filth,
                    Dead=number("Dead", 0, -1100, 150), DeadTint=number("DeadTint", 1.0 if skin else 0.35, -1100, 250), Wet=wet)
    rough = formula("return lerp(lerp(R, 0.95, F * 0.7), 0.28, W);", one, -600, 100, R=number("Roughness", 0.8, -1100, 450), F=filth, W=wet)
    normal = picture("NormalMap", "T_TS_Paint_N", sampler.SAMPLERTYPE_NORMAL, -1500, 800)
    fine = picture("FineNormal", "T_TS_Fabric_N", sampler.SAMPLERTYPE_NORMAL, -1500, 1050, tiled("FineTiling", 24, -2000, 1050))
    bumps = formula("return normalize(float3(N.xy * Amount + F.xy * Fine, N.z));", three, -600, 800, N=(normal, "RGB"), Amount=number("BumpAmount", 0, -1100, 900),
                    F=(fine, "RGB"), Fine=number("FineAmount", 0, -1100, 1000))
    out = unreal.MaterialProperty
    for source, output, target in ((color, "", out.MP_BASE_COLOR), (rough, "", out.MP_ROUGHNESS), (bumps, "", out.MP_NORMAL), (shade, "", out.MP_AMBIENT_OCCLUSION),
                                   (number("Metallic", 0, -600, 300), "", out.MP_METALLIC), (base, "A", out.MP_OPACITY_MASK),
                                   # Glow: only the lamp on Jimbo's chest uses it. The guard's C++ turns it up when the flashlight is on.
                                   (formula("return Tint * Glow;", three, -600, 550, Tint=tint, Glow=number("Glow", 0, -1100, 1150)), "", out.MP_EMISSIVE_COLOR)):
        if not edit.connect_material_property(source, output, target):
            ts.fail("%s: could not connect %s" % (name, target))
    if skin:
        # How much light goes through. Dead skin still scatters, only the color differs.
        edit.connect_material_property(node(unreal.MaterialExpressionConstant, -600, 450, r=0.75), "", out.MP_OPACITY)
    material.set_editor_property("used_with_skeletal_mesh", True)
    edit.recompile_material(material)
    ts.save(material)
    return material


def surface(person, slot, files, masters):
    """One material instance for one part of one person."""
    plan = SLOTS.get(slot) or (SHOES if "shoes" in slot or "boots" in slot else CLOTH)
    own, tint, roughness, metallic, fine, fine_amount, cut = plan
    dirt, blood, dead = STATE[person]
    if "worksuit" in slot:
        tint = FADED
    if slot.startswith(("Hair", "Brows", "Lashes", "Teeth")):
        blood = 0
    if slot == "Eyes" and dead:
        tint, blood, dirt = (1.5, 1.5, 1.4), 0, 0       # Milky.
    instance = ts.create(DEST + "/Materials/MI_P_%s_%s" % (person, slot), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(instance, masters[slot == "Skin"])

    def set_picture(parameter, path):
        edit.set_material_instance_texture_parameter_value(instance, parameter, ts.load(path))
    ours = DEST + "/Textures/"
    if own:
        set_picture("BaseTexture", (ours if own.startswith("T_P_") else TEXTURES) + own)
    else:
        set_picture("BaseTexture", ours + files["diffuseTexture"])
    if files.get("normalmapTexture"):
        set_picture("NormalMap", ours + files["normalmapTexture"])
    if files.get("aomapTexture"):
        set_picture("OcclusionMap", ours + files["aomapTexture"])
    if fine:
        set_picture("FineNormal", TEXTURES + "T_TS_%s_N" % fine)
    edit.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*tint, 1))
    for parameter, value in (("Roughness", roughness), ("Metallic", metallic), ("Dirt", dirt), ("Blood", blood), ("Dead", dead), ("FineAmount", fine_amount),
                             ("FineTiling", 40 if slot == "Skin" else 24), ("BumpAmount", 1 if files.get("normalmapTexture") else 0), ("OcclusionAmount", 1 if files.get("aomapTexture") else 0),
                             ("DeadTint", 0.9 if slot == "Eyes" else 1.0 if slot == "Skin" else 0.35)):
        edit.set_material_instance_scalar_parameter_value(instance, parameter, value)
    changes = instance.get_editor_property("base_property_overrides")
    ts.set_all(changes, override_blend_mode=cut, blend_mode=unreal.BlendMode.BLEND_MASKED, override_two_sided=True, two_sided=slot != "Skin",
               override_opacity_mask_clip_value=cut, opacity_mask_clip_value=0.35)
    instance.set_editor_property("base_property_overrides", changes)
    edit.update_material_instance(instance)
    ts.save(instance)
    return instance


def import_bodies(names):
    manny = ts.load(MANNY)
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    ts.set_all(pipeline.common_skeletal_meshes_and_animations_properties, skeleton=manny.get_editor_property("skeleton"), import_only_animations=False)
    ts.set_all(pipeline.mesh_pipeline, import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=False)
    pipeline.material_pipeline.set_editor_property("import_materials", False)
    pipeline.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    pipeline.animation_pipeline.set_editor_property("import_animations", False)
    options = unreal.InterchangePipelineStackOverride()
    options.add_pipeline(pipeline)
    tasks = []
    for name in names:
        task = unreal.AssetImportTask()
        ts.set_all(task, filename=os.path.join(SOURCE, "SK_%s.fbx" % name), destination_path=DEST, destination_name="SKM_" + name,
                   automated=True, replace_existing=True, save=False, options=options)
        tasks.append(task)
    ts.tools.import_asset_tasks(tasks)


def check_bones(mesh):
    """Compare every bone with Manny's."""
    ours, his = unreal.SkeletonModifier(), unreal.SkeletonModifier()
    ours.set_skeletal_mesh(mesh)
    his.set_skeletal_mesh(ts.load(MANNY))
    names = [str(n) for n in ours.get_all_bone_names()]
    missing = {str(n) for n in his.get_all_bone_names()} - set(names)
    if missing:
        ts.fail("%s misses the bones %s" % (mesh.get_name(), sorted(missing)))
    worst = (0, 0, "")
    for name in names:
        a, b = ours.get_bone_transform(name, True), his.get_bone_transform(name, True)
        away = a.translation.distance(b.translation)
        turned = abs(a.rotation.angular_distance(b.rotation)) * 57.3
        worst = max(worst, (away, turned, name), key=lambda w: w[0] + w[1])
    unreal.log("BONES %s: %d, worst: %.3f cm, %.3f degrees (%s)" % (mesh.get_name(), len(names), *worst))
    if worst[0] > 0.1 or worst[1] > 0.5:
        ts.fail("the bones of %s are not Manny's" % mesh.get_name())


def main():
    count = import_pictures()
    masters = {False: build_master("M_TS_Person", False), True: build_master("M_TS_Skin", True)}
    people = json.load(open(SOURCE + "/people.json"))
    import_bodies(sorted(people))
    manny = ts.load(MANNY)
    for person, files in people.items():
        mesh = ts.load(DEST + "/SKM_" + person)
        check_bones(mesh)
        slots = []      # A new list: changing the slots of the mesh itself would only change copies of them.
        for slot in mesh.get_editor_property("materials"):
            name = str(slot.get_editor_property("material_slot_name"))
            slot.set_editor_property("material_interface", surface(person, name, files.get(name, {}), masters))
            slots.append(slot)
        for socket in ("PistolSocket", "ShotgunSocket", "HolsterSocket", "ShotgunBackSocket"):
            if not mesh.find_socket(socket):
                ts.fail("%s has no socket %s, so guns would float" % (person, socket))
        ts.set_all(mesh, materials=slots, physics_asset=manny.get_editor_property("physics_asset"))
        unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, 3, False, False)
        for slot in mesh.get_editor_property("materials"):
            if not slot.get_editor_property("material_interface").get_name().startswith("MI_P_"):
                ts.fail("%s: slot %s has no material" % (person, slot.get_editor_property("material_slot_name")))
        ts.save(mesh)
        box = mesh.get_bounds()
        unreal.log("BODY %s: half size %s, %d surfaces" % (person, box.box_extent, len(slots)))
    unreal.log("PEOPLE OK: %d pictures, %d people" % (count, len(people)))


main()
