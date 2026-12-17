"""The player's security guard: a head and a uniform, worn over Manny's body so all animations keep working.

Every part is its own model, hangs on one bone (see guard_parts in build_blueprints.py) and is drawn exactly where it
belongs on Manny: feet at 0, looking along +Y, left arm on the +X side, arms half down. Numbers measured on Manny.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_guard.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start

SHOULDER, ELBOW, WRIST = Vector((19, -2.6, 143.6)), Vector((35, -1.9, 120.9)), Vector((47.8, 15.7, 104.5))
HIP, KNEE, ANKLE = Vector((10, 2.6, 93.5)), Vector((12.3, 2.6, 50.3)), Vector((14.1, -1.0, 8.2))


def mirrored(spot, side):
    return (spot[0] * side, spot[1], spot[2])


def between(a, b, *steps):
    """Rings from a (0) to b (1): (where, half width, half depth)."""
    return [(a.lerp(b, t), w, d) for t, w, d in steps]


def limb(name, side, rings, slot, extra=None):
    m = Model("%s_%s" % (name, "L" if side > 0 else "R"))
    m.loft([(mirrored(c, side), w, d) for c, w, d in rings], slot, sides=14)
    if extra:
        extra(m)
    m.export()


def head():
    m = Model("SM_Guard_Head")
    m.loft([((0, -1.5, 147), 6.2, 6.4), ((0, -0.8, 152), 5.9, 6.1), ((0, 0.5, 160), 5.7, 6.2)], "Skin", sides=14)
    # Chin, jaw, mouth, nose, eyes, forehead, crown.
    m.loft([((0, 6.0, 155.8), 3.0, 3.6), ((0, 4.0, 157.4), 5.0, 6.6), ((0, 2.4, 160.4), 6.5, 8.6), ((0, 1.9, 163.5), 7.0, 9.2),
            ((0, 1.4, 167), 7.4, 9.5), ((0, 0.6, 169.2), 7.6, 9.7), ((0, 0.8, 171.2), 7.7, 10.2), ((0, 0.4, 176), 7.4, 9.8), ((0, 0, 180), 4.6, 6.2)],
           "Skin", sides=22, square=2.4, flat=True)
    m.box((0, 11.2, 166.0), (2.2, 3.2, 4.4), "Skin", turn=(-16, 0, 0), bevel=0.8)        # Nose
    m.box((0, 10.7, 163.0), (6.6, 1.8, 1.4), "Hair", bevel=0.5)                          # Moustache
    m.box((0, 10.4, 161.0), (4.2, 1.2, 0.6), "Lips", bevel=0.25)
    for side in (-1, 1):
        m.box((side * 3.2, 10.6, 170.9), (3.9, 1.8, 0.8), "Hair", turn=(0, side * -5, 0), bevel=0.3)   # Eyebrow
        m.cylinder((side * 3.1, 9.6, 168.5), 1.2, 1.2, "EyeBall", axis="y", sides=12)
        m.cylinder((side * 3.1, 10.2, 168.5), 0.62, 0.3, "Plastic", axis="y", sides=10)
        m.box((side * 3.1, 10.0, 169.5), (3.2, 1.0, 0.9), "Skin", bevel=0.25)                          # Eyelid
        m.box((side * 7.9, 0.6, 167.8), (1.4, 3.4, 5.6), "Skin", turn=(6, 0, 0), bevel=0.6)            # Ear
        m.box((side * 7.3, 3.4, 168.6), (0.9, 2.2, 6.0), "Hair", bevel=0.3)                            # Sideburn
    # Hair below the cap, at the back and the sides.
    m.loft([((0, -2.2, 160.5), 5.6, 6.2), ((0, -1.9, 164), 7.4, 8.0), ((0, -1.4, 169), 8.0, 8.7), ((0, -1.0, 173.5), 8.1, 9.0)], "Hair", sides=18, square=2.3, flat=True)
    cap(m)
    m.export()


def cap(m):
    m.loft([((0, 0.6, 171.6), 8.5, 11.0), ((0, 0.6, 175.2), 8.7, 11.2)], "Plastic", sides=24, square=2.2, flat=True)      # Band
    m.loft([((0, 0.6, 175.0), 8.8, 11.3), ((0, 1.0, 179.0), 11.0, 13.2), ((0, 1.4, 181.2), 11.2, 13.6),
            ((0, 1.0, 183.0), 8.6, 10.8), ((0, 0.9, 183.6), 4.0, 5.2)], "Uniform", sides=24, square=2.1, flat=True)       # Top
    # Peak: a curved plate over the eyes.
    for i in range(-3, 4):
        a = i * 13
        r = math.radians(a)
        m.box((math.sin(r) * 10.6, 2.6 + math.cos(r) * 11.2, 171.6 - abs(i) * 0.28), (3.2, 6.4, 0.7), "Plastic", turn=(-17, 0, -a))
    m.box((0, 13.5, 178.2), (4.4, 1.2, 4.8), "Gold", turn=(-24, 0, 0), bevel=0.8)                                # Badge
    m.box((0, 12.0, 173.3), (15, 0.5, 0.8), "Gold", bevel=0.1)


def chest():
    m = Model("SM_Guard_Chest")
    m.loft([((0, 0.2, 114), 15.2, 12.6), ((0, 0.6, 121), 17.2, 14.6), ((0, 0.6, 130), 19.0, 15.6), ((0, -0.4, 139), 19.6, 14.8),
            ((0, -2.0, 146), 20.0, 13.4), ((0, -3.0, 151.5), 18.4, 11.4), ((0, -3.0, 155.4), 12.0, 9.0), ((0, -2.4, 157), 7.6, 7.6)], "Uniform", sides=24, square=2.8, flat=True)
    m.loft([((0, -1.8, 153), 8.4, 8.6), ((0, -1.2, 158), 7.2, 7.6)], "Uniform", sides=18, flat=True)                    # Collar
    # The vest over it.
    m.loft([((0, 0.3, 113), 16.2, 13.9), ((0, 0.7, 121), 18.3, 15.9), ((0, 0.7, 130), 19.7, 16.9), ((0, 0.2, 137), 18.6, 16.3)],
           "Vest", sides=24, square=2.8, flat=True)
    for side in (-1, 1):
        m.box((side * 10.6, 11.6, 145.4), (6.4, 3.0, 19), "Vest", turn=(24, 0, 0), bevel=0.8)                  # Straps
        m.box((side * 10.6, -13.6, 145.4), (6.4, 3.0, 19), "Vest", turn=(-12, 0, 0), bevel=0.8)
        m.box((side * 8.6, 17.4, 121), (9.4, 3.4, 8.4), "Vest", bevel=0.9)                                     # Pockets
        m.box((side * 8.6, 18.8, 124.2), (9.8, 1.6, 2.8), "VestTrim", bevel=0.4)
    m.box((0, 17.4, 125), (0.9, 1.0, 24), "Metal")                                                             # Zip
    m.box((8.2, 17.6, 134), (4.6, 0.8, 5.4), "Gold", bevel=1.0)                                                # Badge
    m.box((-8.4, 17.7, 134.4), (9.0, 0.7, 2.8), "Paper", bevel=0.2)                                            # Name tag
    m.text("OSCAR", (-8.4, 18.15, 134.4), 2.4, "Plastic", yaw=90, depth=0.3)
    m.box((0, -16.9, 130), (27, 0.9, 7.6), "Plastic", bevel=0.3)
    m.text("SECURITY", (0, -17.5, 130), 6.2, "Paper", yaw=-90, depth=0.5)
    # Radio on the left shoulder, with its curly cable.
    m.box((13.2, 13.6, 141.4), (4.4, 3.0, 7.4), "Plastic", turn=(20, 0, 0), bevel=0.6)
    m.box((13.2, 15.2, 142.2), (3.0, 0.5, 3.2), "Metal", turn=(20, 0, 0))
    m.cylinder((15.2, 11.6, 147.4), 0.45, 8, "Plastic", sides=6)
    for i in range(7):
        m.cylinder((13.4 + math.sin(i * 2.1) * 0.7, 14.9 + i * 0.28, 137 - i * 1.8), 0.6, 2.2, "Plastic", sides=6, turn=(0, 25 * (-1) ** i, 0))
    m.export()


def belly():
    m = Model("SM_Guard_Belly")
    m.loft([((0, 0.8, 100), 15.4, 13.2), ((0, 1.2, 107), 15.0, 13.6), ((0, 1.0, 114), 15.4, 13.6), ((0, 0.8, 119), 16.0, 13.8)], "Uniform", sides=24, square=2.5, flat=True)
    m.export()


def hips():
    m = Model("SM_Guard_Hips")
    m.loft([((0, 0.6, 82), 13.4, 9.0), ((0, 0.8, 88), 17.2, 13.0), ((0, 0.9, 95), 17.6, 13.8), ((0, 0.8, 103), 16.2, 13.6)], "Trousers", sides=24, square=2.6, flat=True)
    m.loft([((0, 0.8, 100.4), 17.3, 14.8), ((0, 0.8, 105.2), 17.0, 14.6)], "Plastic", sides=24, square=2.6, flat=True)    # Belt
    m.box((0, 15.6, 102.8), (6.4, 1.2, 4.6), "Gold", bevel=0.6)
    for x, y, turn, size in ((11.5, 12.6, -32, (6, 4, 7)), (15.8, 7.2, -66, (6.5, 4, 8)), (8, -13.6, 12, (9, 4, 6.5)), (-8, -13.6, -12, (9, 4, 6.5))):
        m.box((x, y, 101.6), size, "Plastic", turn=(0, 0, turn), bevel=0.8)                                    # Pouches
    m.cylinder((17.6, -3.2, 98), 1.8, 15, "GunMetal", sides=12)                                                # Torch
    m.cylinder((17.6, -3.2, 90), 2.5, 3.6, "GunMetal", sides=12)
    for i in range(5):                                                                                         # Keys
        m.box((-13.2 - i * 0.5, 11.6 - i * 0.8, 96 - (i % 2)), (0.4, 1.3, 5), "Metal" if i % 2 else "Gold", turn=(i * 9 - 18, 0, i * 20))
    m.export()


def arms_and_legs():
    for side in (1, -1):
        upper = between(SHOULDER, ELBOW, (-0.26, 6.4, 7.4), (-0.08, 8.8, 9.6), (0.2, 8.6, 8.8), (0.6, 7.4, 7.2), (1.0, 6.4, 6.2), (1.1, 5.2, 5.2))

        def patch(m, side=side):
            spot = SHOULDER.lerp(ELBOW, 0.3) + Vector((6.6, 0, 4.4))
            m.box(mirrored(spot, side), (1.2, 6.4, 7.4), "Gold", turn=(0, side * 35, 0), bevel=0.5)
            m.box(mirrored(spot + Vector((0.5, 0, 0.3)), side), (1.0, 5.0, 5.8), "Plastic", turn=(0, side * 35, 0), bevel=0.4)
        limb("SM_Guard_UpperArm", side, upper, "Uniform", patch)
        limb("SM_Guard_ForeArm", side, between(ELBOW, WRIST, (-0.12, 5.2, 5.2), (0.0, 6.3, 6.3), (0.3, 6.1, 6.1), (0.8, 4.9, 4.9), (0.86, 5.4, 5.4), (0.99, 5.2, 5.2)), "Uniform")
        limb("SM_Guard_Thigh", side, between(HIP, KNEE, (-0.1, 8.4, 10.2), (0.05, 9.9, 11.6), (0.3, 10.0, 12.0), (0.65, 9.2, 11.0), (0.95, 8.0, 8.6), (1.02, 7.6, 7.9), (1.07, 6.4, 6.8)), "Trousers")

        def boot(m, side=side):
            m.loft([(mirrored((13.9, -1.2, 5), side), 5.9, 7.0), (mirrored((13.7, -1.6, 14), side), 6.1, 6.8), (mirrored((13.2, -1.8, 25), side), 6.9, 7.6)], "Plastic", sides=16)
            m.loft([(mirrored((13.2, -1.8, 23), side), 7.8, 9.2), (mirrored((13.1, -1.8, 28), side), 8.0, 10.2)], "Trousers", sides=16)
        limb("SM_Guard_Shin", side, between(KNEE, ANKLE, (-0.07, 6.8, 7.0), (0.0, 7.9, 8.4), (0.25, 8.6, 12.4), (0.45, 8.2, 11.6), (0.6, 7.8, 9.6)), "Trousers", boot)

        m = Model("SM_Guard_Foot_%s" % ("L" if side > 0 else "R"))
        m.loft([(mirrored((14.4, -7.4, 5.0), side), 4.6, 4.4), (mirrored((14.6, -3, 5.8), side), 5.9, 5.6), (mirrored((15.2, 4, 5.6), side), 6.1, 5.2),
                (mirrored((15.9, 12, 4.6), side), 6.5, 4.2)], "Plastic", sides=14, square=2.6)
        m.box(mirrored((15.2, 2.6, 0.9), side), (12.2, 20, 1.8), "Rubber", bevel=0.4)
        m.export()
        m = Model("SM_Guard_Toe_%s" % ("L" if side > 0 else "R"))
        m.loft([(mirrored((15.8, 11, 4.5), side), 6.4, 4.2), (mirrored((16.2, 17, 4.1), side), 6.4, 3.9), (mirrored((16.2, 21.5, 3.4), side), 4.6, 2.8)], "Plastic", sides=14, square=2.6)
        m.box(mirrored((16.1, 16.6, 0.9), side), (12.4, 10.5, 1.8), "Rubber", bevel=0.4)
        m.export()


class Worn(Model):
    """Clothes are seen from close by, so their textures are four times as fine as those of a wall."""

    def _add(self, piece, center, turn, slot, bevel=0.0, smooth=False, uv_scale=1.0):
        super()._add(piece, center, turn, slot, bevel, smooth, 4.0)


start()
Model = Worn
head()
chest()
belly()
hips()
arms_and_legs()
print("GUARD OK")
