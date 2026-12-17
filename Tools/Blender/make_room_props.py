"""Things that only exist in the strange rooms: dead trees for the Forest, pipes and tanks for the Plant Room.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_room_props.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start


def limb(m, base, tilt, yaw, length, thick, thin, sides=6):
    """A branch from base, leaning tilt degrees away from straight up, toward yaw. Returns its tip."""
    t, y = math.radians(tilt), math.radians(yaw)
    way = (math.sin(t) * math.cos(y), math.sin(t) * math.sin(y), math.cos(t))
    middle = [b + w * length / 2 for b, w in zip(base, way)]
    m.cylinder(middle, thick, length, "Bark", sides=sides, top_radius=thin, turn=(0, -tilt, yaw))
    return [b + w * length for b, w in zip(base, way)]


def dead_tree(name, seed):
    """The trunk is taller than a room (300), so it grows straight through the ceiling."""
    rng = random.Random(seed)
    m = Model(name)
    for i in range(5):  # Roots
        yaw = i * 72 + rng.uniform(-20, 20)
        limb(m, (0, 0, 14), 108, yaw, rng.uniform(45, 70), 8, 1.5, 5)
    spot, yaw, radius = [0, 0, -5], rng.uniform(0, 360), 17
    for i in range(6):
        tip = limb(m, spot, rng.uniform(2, 9), yaw, 64, radius, radius * 0.86, 8)
        if i >= 2:  # Bare branches, only above head height.
            for _ in range(2):
                b_yaw = rng.uniform(0, 360)
                b_tip = limb(m, spot, rng.uniform(50, 80), b_yaw, rng.uniform(50, 85), radius * 0.4, 1.8, 5)
                for side in (-1, 1):
                    limb(m, b_tip, rng.uniform(40, 95), b_yaw + side * rng.uniform(20, 55), rng.uniform(20, 45), 1.8, 0.4, 4)
        spot, yaw, radius = tip, yaw + rng.uniform(90, 220), radius * 0.86
    m.collide((0, 0, 150), (30, 30, 300))
    m.export()


def stump():
    m = Model("SM_Stump")
    m.cylinder((0, 0, 18), 24, 40, "Bark", sides=9, top_radius=19)
    m.cylinder((0, 0, 38.5), 17, 1.5, "Wood", sides=9)
    for i in range(5):
        limb(m, (0, 0, 10), 105, i * 72 + 13, 48, 8, 1.5, 5)
    m.collide((0, 0, 19), (40, 40, 38))
    m.export()


def tank():
    """A standing water tank, 110 wide and 230 tall."""
    m = Model("SM_Tank")
    for x in (-32, 32):
        for y in (-32, 32):
            m.box((x, y, 12), (8, 8, 24), "Metal")
    m.cylinder((0, 0, 115), 55, 180, "Rust", sides=20)
    m.cylinder((0, 0, 212), 55, 14, "Rust", sides=20, top_radius=30)
    m.cylinder((0, 0, 20), 34, 10, "Rust", sides=20, top_radius=55)
    for z in (45, 115, 185):
        m.cylinder((0, 0, z), 56.5, 5, "Metal", sides=20)
    m.cylinder((0, 0, 225), 8, 14, "Metal", sides=10)
    m.box((56, 0, 130), (4, 22, 30), "Hazard")
    m.cylinder((58, 0, 160), 9, 5, "Metal", axis="x", sides=14)     # Pressure gauge
    m.cylinder((60.7, 0, 160), 7.5, 0.6, "Paper", axis="x", sides=14)
    m.box((61.3, 1.5, 162), (0.5, 0.8, 6), "LightRed", turn=(35, 0, 0))
    m.collide((0, 0, 115), (100, 100, 230))
    m.export()


def pipe():
    """200 long along Y, pivot in the middle of the pipe. Thick flanges hide the joints."""
    m = Model("SM_Pipe_200")
    m.cylinder((0, 0, 0), 9, 200, "Rust", axis="y", sides=12)
    for y in (-98, 98):
        m.cylinder((0, y, 0), 13, 4, "Metal", axis="y", sides=12)
    m.collide((0, 0, 0), (20, 200, 20))
    m.export()


def valve():
    """A pipe from floor to ceiling with a wheel at chest height."""
    m = Model("SM_ValvePipe")
    m.cylinder((0, 0, 150), 9, 300, "Rust", sides=12)
    for z in (2, 95, 145, 298):
        m.cylinder((0, 0, z), 13, 4, "Metal", sides=12)
    m.box((0, 0, 120), (24, 24, 34), "Metal", bevel=3)
    m.cylinder((20, 0, 120), 2.2, 20, "Metal", axis="x", sides=8)
    for i in range(12):  # The wheel is a ring of twelve short bars.
        a = math.radians(i * 30)
        m.box((30, math.cos(a) * 17, 120 + math.sin(a) * 17), (3.5, 3.5, 9.6), "RedPaint", turn=(-i * 30, 0, 0))
    for i in range(3):
        m.box((30, 0, 120), (2, 2.5, 34), "RedPaint", turn=(i * 60, 0, 0))
    m.collide((4, 0, 150), (28, 26, 300))
    m.export()


def steam():
    """Two crossed sheets, 60 wide and 200 high. The moving steam is made by the material."""
    m = Model("SM_Steam")
    m.box((0, 0, 100), (0.2, 60, 200), "Steam")
    m.box((0, 0, 100), (60, 0.2, 200), "Steam")
    m.export()


start()
dead_tree("SM_DeadTree_A", 3)
dead_tree("SM_DeadTree_B", 11)
stump()
tank()
pipe()
valve()
steam()
print("ROOM PROPS OK")
