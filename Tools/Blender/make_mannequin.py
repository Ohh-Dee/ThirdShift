"""The wooden mannequin: an artist's figure with ball joints, in stiff parts that hang on Manny's bones.

Manny's own body is hidden, see mannequin() in build_blueprints.py. The places are the same as in make_guard.py.
Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_mannequin.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start

SHOULDER, ELBOW, WRIST = Vector((19, -2.6, 143.6)), Vector((35, -1.9, 120.9)), Vector((47.8, 15.7, 104.5))
HIP, KNEE, ANKLE = Vector((10, 2.6, 93.5)), Vector((12.3, 2.6, 50.3)), Vector((14.1, -1.0, 8.2))
TIP = WRIST + (WRIST - ELBOW).normalized() * 19


def side_of(spot, side):
    return (spot[0] * side, spot[1], spot[2])


def ball(m, spot, radius, slot="WoodDark"):
    """A ball joint, as a short row of rings."""
    x, y, z = spot
    rings = []
    for i in range(1, 8):
        a = math.pi * i / 8
        rings.append(((x, y, z - math.cos(a) * radius), math.sin(a) * radius, math.sin(a) * radius))
    m.loft(rings, slot, sides=14, flat=True)


def turned(m, a, b, steps, slot="WoodPale"):
    """A piece of wood from a lathe, from a to b: (part of the way, radius)."""
    m.loft([(a.lerp(b, t), r, r) for t, r in steps], slot, sides=14)


def build():
    m = Model("SM_Mannequin_Head")                        # An egg without a face, with a crack.
    ball(m, (0, -0.4, 155), 4.6)
    m.loft([((0, 2.0, 157.5), 2.6, 3.2), ((0, 2.4, 160), 5.0, 6.0), ((0, 2.0, 164), 7.0, 8.4), ((0, 1.2, 169), 8.2, 9.8),
            ((0, 0.4, 174), 8.2, 9.8), ((0, 0, 178.5), 6.4, 7.6), ((0, 0, 181.5), 3.0, 3.6)], "WoodPale", sides=22, flat=True)
    for i, (x, z, turn) in enumerate(((2.2, 175.5, 24), (3.6, 172, -18), (2.8, 168.6, 22), (4.2, 165.4, -24))):
        m.box((x, 10.4 - abs(z - 170) * 0.22, z), (0.5, 1.2, 4.4), "Void", turn=(0, turn, 0))
    m.export()

    m = Model("SM_Mannequin_Chest")
    m.loft([((0, 0.4, 121), 9.5, 7.6), ((0, 1.2, 126), 13.4, 10.6), ((0, 1.6, 134), 16.2, 12.2), ((0, 0.4, 142), 16.0, 10.8),
            ((0, -1, 148), 12.2, 8.0), ((0, -1.4, 151.5), 6.0, 5.2)], "WoodPale", sides=24, square=2.3, flat=True)
    m.box((0, 13.2, 134), (0.7, 1.4, 20), "WoodDark")      # The seam where two halves were glued.
    for side in (-1, 1):
        m.cylinder((side * 9, 12.2, 140), 0.9, 1.4, "Gold", axis="y", sides=8)
    m.export()

    m = Model("SM_Mannequin_Belly")
    ball(m, (0, 1.4, 113), 10.2)
    m.export()

    m = Model("SM_Mannequin_Hips")
    m.loft([((0, 0.4, 86), 7.0, 6.4), ((0, 0.8, 91), 13.2, 9.6), ((0, 1.0, 98), 14.6, 10.4), ((0, 1.2, 105), 10.6, 8.6)], "WoodPale", sides=22, square=2.3, flat=True)
    m.export()

    for side, letter in ((1, "L"), (-1, "R")):
        def at(spot):
            return Vector(side_of(spot, side))
        m = Model("SM_Mannequin_UpperArm_" + letter)
        ball(m, at(SHOULDER), 5.8)
        turned(m, at(SHOULDER), at(ELBOW), ((0.16, 3.6), (0.26, 5.2), (0.5, 5.4), (0.78, 4.2), (0.88, 3.0)))
        m.export()
        m = Model("SM_Mannequin_ForeArm_" + letter)
        ball(m, at(ELBOW), 4.1)
        turned(m, at(ELBOW), at(WRIST), ((0.12, 2.8), (0.24, 4.5), (0.5, 4.3), (0.82, 3.0), (0.92, 2.2)))
        m.export()
        m = Model("SM_Mannequin_Hand_" + letter)
        ball(m, at(WRIST), 2.9)
        turned(m, at(WRIST), at(TIP), ((0.12, 2.0), (0.25, 3.8), (0.5, 4.1), (0.62, 3.6)))
        for k in range(4):                                # Pointed fingers.
            spread = Vector((0, 0, (k - 1.5) * 2.0))
            m.loft([(at(WRIST.lerp(TIP, 0.55) + spread), 1.0, 1.0), (at(WRIST.lerp(TIP, 0.85) + spread * 1.2), 0.9, 0.9), (at(WRIST.lerp(TIP, 1.1) + spread * 1.3), 0.15, 0.15)], "WoodPale", sides=7)
        m.export()
        m = Model("SM_Mannequin_Thigh_" + letter)
        ball(m, at(HIP), 7.2)
        turned(m, at(HIP), at(KNEE), ((0.12, 4.6), (0.22, 7.6), (0.45, 7.8), (0.78, 5.8), (0.9, 4.0)))
        m.export()
        m = Model("SM_Mannequin_Shin_" + letter)
        ball(m, at(KNEE), 5.4)
        turned(m, at(KNEE), at(ANKLE), ((0.1, 3.6), (0.2, 6.0), (0.4, 6.2), (0.75, 4.2), (0.9, 2.8)))
        m.export()
        m = Model("SM_Mannequin_Foot_" + letter)
        ball(m, at(ANKLE), 3.9)
        m.loft([(side_of((14.2, -5.4, 3.4), side), 3.4, 3.0), (side_of((14.6, 1, 4.2), side), 4.6, 4.0), (side_of((15.4, 11, 3.0), side), 5.2, 2.9),
                (side_of((16, 20, 1.9), side), 3.6, 1.6)], "WoodPale", sides=14)
        m.export()


start()
build()
print("MANNEQUIN OK")
