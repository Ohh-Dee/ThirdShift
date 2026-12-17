"""Make game models from the CC0 files Oscar downloaded: an eye, a skull and six muzzle flashes.

Run: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/Blender/convert_downloads.py -- ~/Downloads
The .blend files themselves are not in the project, because the skull alone is 66 MB.

The eye and the skull are placed where Manny's head is, see UBodyPartsComponent.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, PROJECT

FOLDER = os.path.expanduser(sys.argv[sys.argv.index("--") + 1])
TEXTURES = os.path.join(PROJECT, "SourceArt", "Generated", "Textures")
FLIP = Matrix.Diagonal((1, -1, 1, 1))  # From Blender's Y to Unreal's Y. Manny then looks along +Y.


def open_file(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(FOLDER, name), use_scripts=False)


def baked(obj, faces=None):
    """The object as you see it, with all modifiers done, as a bmesh in world space with at most this many faces."""
    if faces:
        now = len(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
        obj.modifiers.new("Fewer", "DECIMATE").ratio = min(1.0, faces / (now * 2))  # Decimate counts triangles.
    shape = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    piece = bmesh.new()
    piece.from_mesh(shape.to_mesh())
    piece.transform(obj.matrix_world)
    shape.to_mesh_clear()
    return piece


def place(piece, matrix):
    """Move, scale and flip. Flipping turns faces inside out, so turn them back."""
    piece.transform(matrix)
    if matrix.determinant() < 0:
        bmesh.ops.reverse_faces(piece, faces=piece.faces[:])
    for face in piece.faces:
        face.smooth = True
    piece.normal_update()


def save_picture(name, target, size):
    image = bpy.data.images[name].copy()
    image.scale(*size)
    image.filepath_raw, image.file_format = os.path.join(TEXTURES, target + ".png"), "PNG"
    image.save()


def eye():
    open_file("3D EYE.blend")
    m = Model("SM_EyeHead")
    scale = 15.0 / 1.197                                     # 30 cm across.
    matrix = Matrix.Translation((0, 1, 171)) @ FLIP @ Matrix.Scale(scale, 4)
    for name, slot in (("Occhio", "EyeWhite"), ("Iride", "EyeIris")):
        obj = bpy.data.objects[name]
        for modifier in obj.modifiers:
            modifier.levels = 2
        piece = baked(obj)
        print("EYE", name, [l.name for l in obj.data.uv_layers], min(v.co.y for v in piece.verts), max(v.co.y for v in piece.verts))
        if name == "Occhio":
            # The front of the white is a clear window in Blender. Cut it out, so you look at the iris behind it.
            front = [f for f in piece.faces if f.calc_center_median().y < 0 and math.hypot(f.calc_center_median().x, f.calc_center_median().z) < 0.52]
            bmesh.ops.delete(piece, geom=front, context="FACES")
        place(piece, matrix)
        m.mesh(piece, [slot], obj.data.uv_layers[0].name if obj.data.uv_layers else None)
    # A stump of flesh, so the eye does not float.
    m.loft([((0, -1, 148), 7, 7.5), ((0, -1, 153), 5.5, 6), ((0, -1, 160), 8, 8)], "Flesh", sides=14)
    for i in range(7):
        a = math.radians(i * 51)
        m.cylinder((math.cos(a) * 6, math.sin(a) * 6 - 1, 157), 1.3, 15, "Flesh", sides=6, top_radius=0.5,
                   turn=(0, -28, math.degrees(a)))
    m.export()
    save_picture("Iris color.png", "T_TS_EyeIris", (512, 512))
    save_picture("Sclera color.png", "T_TS_EyeWhite", (1024, 512))


def skull():
    open_file("Human skull male.blend")
    m = Model("SM_SkullHead")
    scale = 27.0 / 2.11                                      # 27 cm from chin to crown: a bit too big for its body.
    matrix = Matrix.Translation((0, 1, 170)) @ FLIP @ Matrix.Scale(scale, 4)
    for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
        if obj.name.startswith("Eye"):
            continue
        teeth = obj.name.startswith("Tooths")
        for modifier in obj.modifiers:
            if modifier.type == "SUBSURF":
                modifier.levels = 0
        piece = baked(obj, None if teeth else (7000 if obj.name == "Up" else 2500))
        place(piece, matrix)
        m.mesh(piece, ["Teeth" if teeth else "Bone"])
    m.loft([((0, -3, 146), 5.5, 6), ((0, -3.5, 158), 4.0, 4.2), ((0, -4, 168), 4.4, 4.6)], "DeadDark", sides=10)
    m.export()


def flashes():
    open_file("Muzzle Flashes/muzzle flashes.blend")
    for i, obj in enumerate(sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name), 1):
        for modifier in obj.modifiers:
            if modifier.type == "SUBSURF":
                modifier.levels = min(modifier.levels, 1)
        piece = baked(obj, 700)
        ys = [v.co.y for v in piece.verts]
        low, high = min(ys), max(ys)
        x, z = (sum(v.co[k] for v in piece.verts) / len(piece.verts) for k in (0, 2))

        def width(y):
            near = [math.hypot(v.co.x - x, v.co.z - z) for v in piece.verts if abs(v.co.y - y) < (high - low) * 0.12]
            return max(near or [0])
        thin_low = width(low) < width(high)
        # The thin end sits on the barrel and the flame points along +X.
        turn = Matrix.Rotation(math.radians(-90 if thin_low else 90), 4, "Z")
        start = low if thin_low else high
        place(piece, Matrix.Scale(34.0 / (high - low), 4) @ turn @ Matrix.Translation((-x, -start, -z)))
        m = Model("SM_MuzzleFlash_%d" % i)
        m.mesh(piece, ["Flash"])
        m.export()


eye()
skull()
flashes()
print("DOWNLOADS OK")
