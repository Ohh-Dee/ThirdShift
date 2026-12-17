"""Shared helpers for our Blender scripts.

Everything is written in UNREAL's numbers: centimetres, +X = front, +Y = right, +Z = up.
Blender's Y points the other way, so this file flips it in one place and the scripts never have to think about it.

A model is a list of simple shapes. Each shape has a "slot": the name of its surface (Wall, Metal, Glass...).
Unreal later gives each slot the matching material, see Tools/Unreal/import_meshes.py.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(PROJECT, "SourceArt", "Generated", "Meshes")
TEXTURE_SIZE = 200.0  # One repeat of a texture covers this many cm, on every model. That keeps walls seamless.


def rotation(roll=0, pitch=0, yaw=0):
    """Degrees, with the same meaning as in Unreal."""
    return (Matrix.Rotation(math.radians(yaw), 4, "Z")
            @ Matrix.Rotation(math.radians(-pitch), 4, "Y")
            @ Matrix.Rotation(math.radians(-roll), 4, "X"))


class Model:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.slots = []
        self.colliders = []
        self.sockets = {}

    def _slot(self, name):
        if name not in self.slots:
            self.slots.append(name)
        return self.slots.index(name)

    def _add(self, piece, center, turn, slot, bevel=0.0, smooth=False, uv_scale=1.0):
        """Move a finished shape to its place, give it a surface and texture coordinates, and add it to the model."""
        if bevel:
            bmesh.ops.bevel(piece, geom=piece.edges[:], offset=bevel, segments=1, affect="EDGES")
        # Texture coordinates come from the position: each face uses the two directions it spans.
        piece.transform(Matrix.Translation(Vector(center)) @ rotation(*turn))
        piece.normal_update()
        layer = piece.loops.layers.uv.new("UVMap")
        index = self._slot(slot)
        for face in piece.faces:
            face.material_index = index
            face.smooth = smooth
            n = [abs(v) for v in face.normal]
            for loop in face.loops:
                x, y, z = loop.vert.co
                u, v = (y, z) if n[0] >= max(n[1], n[2]) else ((x, z) if n[1] >= n[2] else (x, y))
                loop[layer].uv = (u / TEXTURE_SIZE * uv_scale, v / TEXTURE_SIZE * uv_scale)
        temp = bpy.data.meshes.new("temp")
        piece.to_mesh(temp)
        piece.free()
        self.bm.from_mesh(temp)
        bpy.data.meshes.remove(temp)

    def box(self, center, size, slot, turn=(0, 0, 0), bevel=0.0, uv_scale=1.0):
        piece = bmesh.new()
        bmesh.ops.create_cube(piece, size=1.0)
        piece.transform(Matrix.Diagonal((*size, 1.0)))
        self._add(piece, center, turn, slot, bevel, uv_scale=uv_scale)

    def cylinder(self, center, radius, length, slot, axis="z", sides=12, top_radius=None, turn=None, smooth=True, uv_scale=1.0):
        """A cylinder, or a cone when top_radius is given."""
        piece = bmesh.new()
        bmesh.ops.create_cone(piece, cap_ends=True, segments=sides, radius1=radius,
                              radius2=radius if top_radius is None else top_radius, depth=length)
        if turn is None:
            turn = {"z": (0, 0, 0), "x": (0, -90, 0), "y": (90, 0, 0)}[axis]
        self._add(piece, center, turn, slot, smooth=smooth and sides > 8, uv_scale=uv_scale)

    def text(self, words, center, height, slot, yaw=0, depth=1.0):
        """Raised letters that face +X before the yaw turn."""
        curve = bpy.data.curves.new("text", "FONT")
        curve.body, curve.size, curve.extrude = words, height, depth / 2
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        obj = bpy.data.objects.new("text", curve)
        bpy.context.collection.objects.link(obj)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        piece = bmesh.new()
        piece.from_mesh(mesh)
        for layer in list(piece.loops.layers.uv):
            piece.loops.layers.uv.remove(layer)
        # Letters lie flat and read along X. Stand them up, and mirror them because Y gets flipped at the end.
        # Mirroring turns the faces inside out, so turn them back.
        piece.transform(Matrix(((0, 0, 1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        bmesh.ops.reverse_faces(piece, faces=piece.faces[:])
        bpy.data.objects.remove(obj)
        self._add(piece, center, (0, 0, yaw), slot)

    def collide(self, center, size, turn=(0, 0, 0)):
        """A simple box that players, bullets and the NavMesh bump into."""
        self.colliders.append((center, size, turn))

    def socket(self, name, location):
        """A named point, such as the end of a barrel. The import script adds it to the mesh in Unreal."""
        self.sockets[name] = list(location)

    def _object(self, bm, name):
        # The one place where Unreal's Y becomes Blender's Y. Mirroring turns faces inside out, so flip them back.
        bm.transform(Matrix.Diagonal((0.01, -0.01, 0.01, 1.0)))  # Also cm to metres.
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def export(self):
        obj = self._object(self.bm, self.name)
        for slot in self.slots:
            obj.data.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
        objects = [obj]
        for i, (center, size, turn) in enumerate(self.colliders):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bm.transform(Matrix.Translation(Vector(center)) @ rotation(*turn) @ Matrix.Diagonal((*size, 1.0)))
            objects.append(self._object(bm, "UCX_%s_%02d" % (self.name, i)))

        bpy.ops.object.select_all(action="DESELECT")
        for item in objects:
            item.select_set(True)
        os.makedirs(OUT, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, self.name + ".fbx"), use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", bake_anim=False)
        size = [round(v * 100, 1) for v in obj.dimensions]
        # Notes for the import script, so it can check that Unreal got exactly this model.
        corners = [Vector(c) * 100 for c in obj.bound_box]
        notes = {
            "min": [min(c.x for c in corners), min(-c.y for c in corners), min(c.z for c in corners)],
            "max": [max(c.x for c in corners), max(-c.y for c in corners), max(c.z for c in corners)],
            "slots": self.slots, "colliders": len(self.colliders), "sockets": self.sockets,
        }
        with open(os.path.join(OUT, self.name + ".json"), "w") as file:
            json.dump(notes, file, indent=1)
        print("EXPORTED %s size=%s faces=%d slots=%s" % (self.name, size, len(obj.data.polygons), self.slots))
        for item in objects:
            bpy.data.objects.remove(item)


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
