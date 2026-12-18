"""Guns put together from parts of Oscar's Firearms kit (CC0, see SourceArt/ThirdParty/FirearmsKit/LICENSE.txt).

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_kit_guns.py

The kit is a box of loose parts lying on a table, each at its own spot and not all at the same scale. So each part is
measured, sized to the real gun, and placed against the parts it touches. Only the shapes are used: the surfaces get our
own materials (GunMetal, Plastic), like every other model.

Like make_weapons.py: the barrel points along +X, the pivot is in the middle of the grip, where the hand closes around it.
"""
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import PROJECT, Model, start

KIT = os.path.join(PROJECT, "SourceArt", "ThirdParty", "FirearmsKit", "Firearms_kit_1.0.blend")


class Part:
    """One part of the kit, in Unreal's numbers (cm, +Y = right), sized and placed by the gun below."""

    def __init__(self, name):
        obj = bpy.data.objects[name]
        self.bm = bmesh.new()
        self.bm.from_mesh(obj.data)
        # Blender's Y is Unreal's -Y. Mirroring turns the faces inside out, so they are flipped back.
        self.bm.transform(Matrix.Diagonal((1.0, -1.0, 1.0, 1.0)) @ obj.matrix_world)
        bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces[:])
        self.name = name

    def box(self):
        xs, ys, zs = zip(*(v.co for v in self.bm.verts))
        return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))

    def size(self):
        low, high = self.box()
        return high - low

    def scale(self, x, y=None, z=None):
        """Make it x cm long. y and z: its width and height in cm, if they should not follow the length."""
        s = self.size()
        f = x / s.x
        self.bm.transform(Matrix.Diagonal((f, (y / s.y) if y else f, (z / s.z) if z else f, 1.0)))
        return self

    def put(self, x=None, y=None, z=None, at=(0.0, 0.5, 0.5)):
        """Move it so the point at (fractions of its box, 0 = low end, 1 = high end) lands on x, y, z. None keeps that axis."""
        low, high = self.box()
        point = Vector([low[i] + (high[i] - low[i]) * at[i] for i in range(3)])
        goal = Vector([v if v is not None else point[i] for i, v in enumerate((x, y, z))])
        self.bm.transform(Matrix.Translation(goal - point))
        return self

    def low(self, axis):
        return self.box()[0][axis]

    def high(self, axis):
        return self.box()[1][axis]

    def mid(self, axis):
        low, high = self.box()
        return (low[axis] + high[axis]) / 2

    def add(self, model, slot):
        for face in self.bm.faces:
            face.material_index = 0
        model.mesh(self.bm, [slot])


def load_kit(names):
    with bpy.data.libraries.load(KIT, link=False) as (source, target):
        target.objects = [n for n in source.objects if n in names]
    missing = set(names) - {o.name for o in target.objects if o}
    if missing:
        raise SystemExit("Firearms kit has no %s" % sorted(missing))


def smg():
    """10.5 / 11.8: SM_SMG again, now from kit parts, like an MP5A3: a steel tube receiver, the H&K trigger group and grip,
    a slim curved magazine, the sliding stock pushed in, a ribbed handguard, a drum rear sight and a hooded front sight.
    55 cm with the stock in. The sockets keep their meaning: Muzzle, LeftHandGrip, ShellEject."""
    parts = ["body", "grip.007", "magazine.007", "stock.002", "hand_guard.006", "irons.001", "irons.009", "barrel", "charge_handle"]
    load_kit(parts)
    m = Model("SM_SMG", nice=True)

    # The trigger group with the grip. The hand holds the grip a quarter of the way along it, a third of the way up.
    lower = Part("grip.007").scale(17.0, 3.4).put(0, 0, -1, at=(0.25, 0.5, 0.35))
    # The receiver, a steel tube lying on the trigger group.
    receiver = Part("body").scale(34.0, 5.0, 7.0).put(lower.low(0) - 2.0, 0, lower.high(2) - 0.6, at=(0, 0.5, 0))
    bore = receiver.low(2) + receiver.size().z * 0.55
    # The magazine goes up into the receiver just in front of the trigger group, curving forward.
    magazine = Part("magazine.007").scale(5.0, 2.6, 22.0).put(lower.high(0) + 0.6, 0, receiver.low(2) + 1.2, at=(0, 0.5, 1))
    # The stock, pushed in: its front end slides along the back of the receiver.
    stock = Part("stock.002").scale(21.0, 4.4).put(receiver.low(0) + 4.0, 0, receiver.high(2) + 0.5, at=(1, 0.5, 1))
    # The handguard around the front of the receiver, below the barrel.
    guard = Part("hand_guard.006").scale(17.0, 5.2, 5.6).put(receiver.high(0) - 4.0, 0, bore - 0.6, at=(0, 0.5, 0.5))
    barrel = Part("barrel").scale(14.0, 2.2, 2.2).put(guard.high(0) + 8.0, 0, bore, at=(1, 0.5, 0.5))
    front = Part("irons.009").scale(4.2).put(receiver.high(0) - 2.5, 0, receiver.high(2) - 0.8, at=(0.5, 0.5, 0))
    rear = Part("irons.001").scale(5.6).put(receiver.low(0) + 4.0, 0, receiver.high(2) - 0.6, at=(0.5, 0.5, 0))
    lever = Part("charge_handle").scale(9.0, 1.6, 0.8).put(receiver.high(0) - 6.0, -receiver.size().y / 2 + 0.8, receiver.high(2) - 1.6, at=(1, 1, 0.5))

    # Sockets and the collision box first: add() hands each part's mesh over to the model.
    m.socket("Muzzle", (barrel.high(0) + 0.5, 0, bore))
    m.socket("LeftHandGrip", (guard.mid(0), -guard.size().y / 2 - 0.3, guard.low(2) + 1.0))
    m.socket("ShellEject", (receiver.high(0) - 14.0, receiver.high(1) + 0.3, bore + 1.0))
    low = Vector((stock.low(0), -3.0, magazine.low(2)))
    high = Vector((barrel.high(0), 3.0, max(front.high(2), rear.high(2))))
    m.collide(tuple((low + high) / 2), tuple(high - low))
    for part, slot in ((lower, "Plastic"), (receiver, "GunMetal"), (magazine, "GunMetal"), (stock, "GunMetal"), (guard, "Plastic"),
                       (barrel, "GunMetal"), (front, "GunMetal"), (rear, "GunMetal"), (lever, "GunMetal")):
        print("PART %-16s x %6.1f..%6.1f  y %5.1f..%5.1f  z %6.1f..%6.1f" % (part.name, *[v for i in range(3) for v in (part.low(i), part.high(i))]))
        part.add(m, slot)
    m.export()


start()
smg()
print("KIT GUNS OK")
