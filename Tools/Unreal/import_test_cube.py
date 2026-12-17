"""Smoke test: import SM_TestCube.fbx into Unreal and check that it arrived correctly.

Run from the project folder, with the Unreal editor closed:
  ~/Unreal/5.8.1/Engine/Binaries/Linux/UnrealEditor-Cmd "$PWD/ThirdShift.uproject" \
      -run=pythonscript -script="$PWD/Tools/Unreal/import_test_cube.py" -unattended -nosplash -nop4

Safe to re-run: it only overwrites /Game/ThirdShift/Generated/Meshes/SM_TestCube.
"""
import os

import unreal

NAME = "SM_TestCube"
DEST = "/Game/ThirdShift/Generated/Meshes"
ASSET = DEST + "/" + NAME

project = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
source = os.path.join(project, "SourceArt", "Generated", "Meshes", NAME + ".fbx")


def check(ok, message):
    """Stop with an error when something is wrong, so a bad import never looks like a success."""
    if not ok:
        raise RuntimeError("IMPORT CHECK FAILED: " + message)


check(os.path.isfile(source), "missing source file " + source)

task = unreal.AssetImportTask()
task.filename = source
task.destination_path = DEST
task.destination_name = NAME
task.automated = True         # never open a dialog
task.replace_existing = True  # this is what makes a re-run safe
task.save = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

imported = [str(path) for path in task.imported_object_paths]
unreal.log("IMPORTED " + str(imported))

mesh = unreal.load_asset(ASSET)
check(isinstance(mesh, unreal.StaticMesh), ASSET + " is not a static mesh")

# 1 Unreal unit = 1 cm: expect 100 x 100 x 100 with the pivot at the bottom center.
box = mesh.get_bounding_box()
low = (box.min.x, box.min.y, box.min.z)
high = (box.max.x, box.max.y, box.max.z)
unreal.log("BOUNDS min={} max={}".format(low, high))
for got, want in zip(low + high, (-50, -50, 0, 50, 50, 100)):
    check(abs(got - want) < 0.1, "wrong size or pivot: min={} max={}".format(low, high))

# The UCX_ box must have become collision, not a second visible mesh.
geometry = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
shapes = sum(len(geometry.get_editor_property(kind)) for kind in ("convex_elems", "box_elems"))
unreal.log("COLLISION shapes={}".format(shapes))
check(shapes == 1, "expected 1 collision shape, got {}".format(shapes))

unreal.log("SMOKE TEST OK " + ASSET)
