"""Import every FBX from SourceArt/Generated/Meshes into Content/ThirdShift/Generated/Meshes.

It checks size, position, surfaces and collision against the notes (.json) Blender wrote next to each FBX, and gives
each surface "Name" the material MI_TS_Name when that exists. Safe to re-run: it only overwrites its own meshes.
"""
import glob
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt", "Generated", "Meshes")
DEST = ts.GENERATED + "/Meshes"
SEE_THROUGH = {"WindowGlass", "BottleWater", "BottleClear", "Snowfall", "Rainfall", "Aurora", "Steam", "LightBeam"}


def import_all(files):
    """Import without materials: ours are made by build_materials.py."""
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.material_pipeline.set_editor_property("import_materials", False)
    pipeline.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    options = unreal.InterchangePipelineStackOverride()
    options.add_pipeline(pipeline)

    tasks = []
    for path in files:
        task = unreal.AssetImportTask()
        ts.set_all(task, filename=path, destination_path=DEST, destination_name=os.path.basename(path)[:-4],
                   automated=True, replace_existing=True, save=False, options=options)
        tasks.append(task)
    ts.tools.import_asset_tasks(tasks)


def check(name, mesh, notes):
    box = mesh.get_bounding_box()
    got = (box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z)
    if any(abs(a - b) > 0.2 for a, b in zip(got, notes["min"] + notes["max"])):
        ts.fail("%s has the wrong size or position: %s, expected %s" % (name, [round(v, 1) for v in got], notes))
    shapes = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    count = len(shapes.get_editor_property("convex_elems")) + len(shapes.get_editor_property("box_elems"))
    if count != notes["colliders"]:
        ts.fail("%s has %d collision shapes, expected %d" % (name, count, notes["colliders"]))


def main():
    files = sorted(path for path in glob.glob(SOURCE + "/*.fbx") if os.path.isfile(path[:-4] + ".json"))
    import_all(files)
    missing = set()
    for path in files:
        name = os.path.basename(path)[:-4]
        with open(path[:-4] + ".json") as file:
            notes = json.load(file)
        mesh = ts.load(DEST + "/" + name)
        if name.startswith(("SM_Terrain_", "SM_SnowDrift_")):
            # You walk on the hills themselves, not on boxes around them. Snow drifts too: before, you walked right through them.
            # Complex as simple uses the triangles themselves, so the made-up box below can still go.
            mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if notes["colliders"] == 0:
            # Unreal makes up a collision box when there is none. These pieces are decoration: remove it.
            mesh.get_editor_property("body_setup").set_editor_property("agg_geom", unreal.KAggregateGeom())
        check(name, mesh, notes)

        slots = [str(m.get_editor_property("material_slot_name")) for m in mesh.get_editor_property("static_materials")]
        if sorted(slots) != sorted(notes["slots"]):
            ts.fail("%s has surfaces %s, expected %s" % (name, slots, notes["slots"]))
        for i, slot in enumerate(slots):
            material = ts.GENERATED + "/Materials/MI_TS_" + slot
            if ts.assets.does_asset_exist(material):
                mesh.set_material(i, ts.load(material))
            else:
                missing.add(slot)
        if set(slots) & SEE_THROUGH:
            # Nanite cannot draw see-through surfaces. It would show a rough stand-in of the whole model.
            nanite = mesh.get_editor_property("nanite_settings")
            nanite.set_editor_property("enabled", False)
            mesh.set_editor_property("nanite_settings", nanite)
        for socket_name, place in notes.get("sockets", {}).items():
            socket = mesh.find_socket(socket_name)
            if not socket:
                socket = unreal.StaticMeshSocket(outer=mesh)
                socket.set_editor_property("socket_name", socket_name)
                mesh.add_socket(socket)
            socket.set_editor_property("relative_location", unreal.Vector(*place))
        ts.save(mesh)
    unreal.log("MESHES OK: %d imported. Surfaces without a material yet: %s" % (len(files), sorted(missing)))


main()
