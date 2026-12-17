"""Smoke test: build a 100 cm cube with simple collision and export it as FBX.

Run from the project folder:
  blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_test_cube.py

Output: SourceArt/Generated/Meshes/SM_TestCube.fbx
"""
import os

import bpy

NAME = "SM_TestCube"
SIZE = 1.0  # Blender works in metres, so 1.0 here becomes 100 Unreal units (100 cm).

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_FILE = os.path.join(PROJECT, "SourceArt", "Generated", "Meshes", NAME + ".fbx")


def add_box(name, size):
    """Add a box whose origin (the pivot in Unreal) is at the center of its bottom face."""
    bpy.ops.mesh.primitive_cube_add(size=size)
    box = bpy.context.object
    box.name = name
    box.data.name = name
    # Move the points up instead of the object, so the pivot stays at 0,0,0 on the floor.
    for vertex in box.data.vertices:
        vertex.co.z += size / 2
    return box


# Start from an empty scene, so nothing from Blender's default scene is exported.
bpy.ops.wm.read_factory_settings(use_empty=True)

add_box(NAME, SIZE)
# Unreal turns any object named UCX_<MeshName> into collision instead of visible geometry.
add_box("UCX_" + NAME, SIZE)

os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
bpy.ops.export_scene.fbx(
    filepath=OUT_FILE,
    object_types={"MESH"},
    apply_unit_scale=True,
    # Keep these axes in every script. Tested with a lopsided box: Blender +X stays Unreal +X,
    # but Blender +Y becomes Unreal -Y, so left and right placement must be planned for that.
    axis_forward="-Z",
    axis_up="Y",
    mesh_smooth_type="FACE",
    bake_anim=False,
)
print("EXPORTED", OUT_FILE, os.path.getsize(OUT_FILE), "bytes")
