"""Models for the bigger building and for the lost places: safe door, ammo box, shelves, forest, garage.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_places.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start


# --- The office ---

def safe_door():
    """Slides up into the wall. It fills the doorway of SM_WallDoor_200, with its pivot in the middle of the floor."""
    # 9.8: a heavy blast door. A 12 cm steel core, a raised frame of thick plates around the edge, three heavy ribs and a
    # cross brace, rows of rivets, a small wired-glass window, lifting handles, a rubber seal and hazard paint at the bottom.
    m = Model("SM_SafeDoor")
    m.box((0, 0, 106), (12, 104, 212), "PanelDark", bevel=0.6)
    m.box((0, 0, 1.5), (13, 104, 3), "Rubber")                               # The seal it lands on.
    for side in (-1, 1):
        x = side * 6
        face = 0 if side > 0 else 180
        # The frame: four thick plates around the edge.
        for y in (-47, 47):
            m.box((x + side * 1.5, y, 108), (3, 10, 196), "Door", bevel=0.8)
        for z in (12, 204):
            m.box((x + side * 1.5, 0, z), (3, 104, 12), "Door", bevel=0.8)
        # Three heavy ribs across, and an X brace between the lower two.
        for z in (62, 118, 172):
            m.box((x + side * 2.2, 0, z), (4.4, 84, 9), "Door", bevel=1)
        for tilt in (-1, 1):
            m.box((x + side * 1.2, 0, 90), (2.4, 92, 7), "Door", turn=(tilt * 31, 0, 0), bevel=0.6)
        # Rivets along the frame and the ribs.
        for z in range(22, 200, 16):
            for y in (-47, 47):
                m.cylinder((x + side * 3.3, y, z), 1.3, 1.2, "Metal", axis="x", sides=8)
        for z in (62, 118, 172, 12, 204):
            for y in range(-38, 40, 11):
                m.cylinder((x + side * (5 if z not in (12, 204) else 3.3), y, z), 1.3, 1.2, "Metal", axis="x", sides=8)
        # The window at eye height: a steel frame, dark wired glass, and the wires.
        m.box((x + side * 2, 0, 150), (4, 34, 26), "Trim", bevel=0.8)
        m.box((x + side * 4.1, 0, 150), (0.4, 28, 20), "Glass")
        for k in range(-3, 4):
            m.box((x + side * 4.4, k * 4, 150), (0.2, 0.3, 20), "Metal")
        for k in (-1, 0, 1):
            m.box((x + side * 4.4, 0, 150 + k * 5), (0.2, 28, 0.3), "Metal")
        # Handles to lift it by hand if the motor dies.
        for y in (-30, 30):
            m.box((x + side * 5.5, y, 96), (2.5, 3, 24), "Metal", bevel=0.8)
            for z in (85, 107):
                m.box((x + side * 3.5, y, z), (4, 3, 3), "Metal")
        m.box((x + side * 1.4, 0, 30), (2.8, 104, 14), "Hazard")
        m.text("SAFE ROOM", (x + side * 2.6, 0, 132), 10, "Paper", yaw=face, depth=0.4)
        m.text("KEEP CLEAR", (x + side * 3.1, 0, 30), 6, "Void", yaw=face, depth=0.3)
    m.collide((0, 0, 106), (16, 104, 212))
    m.export()

    m = Model("SM_DoorButton")                                # Pivot on the wall, front along +X.
    m.box((2, 0, 0), (4, 15, 22), "Metal", bevel=0.8)
    m.box((4.2, 0, 8), (0.6, 11, 3), "Hazard")
    m.cylinder((5.5, 0, -1.5), 4.6, 3.5, "LightStatus", axis="x", sides=16)
    m.box((3, 0, 55), (3, 3, 90), "Metal")
    m.collide((3, 0, 0), (9, 18, 26))
    m.export()


def ammo_box():
    m = Model("SM_AmmoBox")
    m.box((0, 0, 17), (38, 70, 34), "AmmoGreen", bevel=1.2)
    m.box((0, 0, 36.5), (40, 72, 5), "AmmoGreen", bevel=1.2)
    for y in (-24, 24):
        m.box((20, y, 32), (2, 6, 10), "Metal", bevel=0.4)
    for side in (-1, 1):
        m.box((0, side * 36.5, 22), (14, 3, 3), "Metal")
    m.text("AMMO", (19.4, 0, 16), 13, "Paper", depth=0.5)
    for i in range(4):                                        # A few boxes of rounds on the lid.
        m.box((-6 + (i % 2) * 11, -16 + i * 9, 42), (8, 7, 6), "Cardboard" if i % 2 else "RedPaint", turn=(0, 0, i * 23), bevel=0.3)
    m.collide((0, 0, 20), (40, 74, 40))
    m.export()


def shelf():
    """Archive shelf, 200 wide along Y."""
    rng = random.Random(4)
    m = Model("SM_ArchiveShelf")
    for y in (-98, 98):
        for x in (-20, 20):
            m.box((x, y, 110), (4, 4, 220), "Metal")
    for z in (12, 64, 116, 168, 218):
        m.box((0, 0, z), (44, 200, 3), "Metal")
    for z in (13.5, 65.5, 117.5, 169.5):
        y = -92
        while y < 70:
            wide = rng.uniform(26, 36)
            if rng.random() < 0.8:
                m.box((rng.uniform(-3, 3), y + wide / 2, z + 14), (36, wide - 2, 28), "Cardboard", turn=(0, 0, rng.uniform(-5, 5)), bevel=0.5)
                m.box((18.6, y + wide / 2, z + 15), (0.8, 12, 8), "Paper")
            y += wide + 1
    m.collide((0, 0, 110), (46, 204, 220))
    m.export()


def table():
    m = Model("SM_MeetingTable")                              # 320 long along Y.
    m.box((0, 0, 73), (120, 320, 5), "Laminate", bevel=1.5)
    for y in (-105, 105):
        m.box((0, y, 36), (12, 60, 71), "Metal")
        m.box((0, y, 2), (80, 66, 4), "Metal", bevel=1)
    m.cylinder((0, 0, 79), 13, 5, "Plastic", sides=3)         # The conference phone.
    m.box((20, 80, 75.8), (21, 30, 0.6), "Paper", turn=(0, 0, 12))
    m.collide((0, 0, 37), (116, 316, 76))
    m.export()


def note():
    m = Model("SM_Note")                                      # Pivot on the wall, front along +X.
    m.box((0.4, 0, 0), (0.5, 21, 29), "Paper", turn=(4, 0, 0))
    m.box((0.9, 0, 13), (0.4, 8, 3), "Beige")
    for i in range(8):
        m.box((0.75, -1 - (i * 37 % 5) * 0.6, 8 - i * 2.4), (0.15, 15 - (i * 37 % 5) * 1.2, 0.6), "Plastic", turn=(4, 0, 0))
    m.export()


# --- The forest ---

def limb(m, base, tilt, yaw, length, thick, thin, sides=6):
    t, y = math.radians(tilt), math.radians(yaw)
    way = (math.sin(t) * math.cos(y), math.sin(t) * math.sin(y), math.cos(t))
    m.cylinder([b + w * length / 2 for b, w in zip(base, way)], thick, length, "Bark", sides=sides, top_radius=thin,
               turn=(0, -tilt, yaw))
    return [b + w * length for b, w in zip(base, way)]


def tall_tree(name, seed, height, radius):
    """A high bare trunk. The branches begin far above your head, so the forest is dark but you can walk in it."""
    rng = random.Random(seed)
    m = Model(name)
    for i in range(6):
        limb(m, (0, 0, radius * 0.6), 105, i * 60 + rng.uniform(-20, 20), radius * rng.uniform(2.2, 3.6), radius * 0.45, 2, 6)
    spot, rings = [0, 0, -10], []
    for i in range(9):
        part = i / 8
        rings.append((tuple(spot), radius * (1.25 - 0.95 * part) if i else radius * 1.5, radius * (1.25 - 0.95 * part) if i else radius * 1.5))
        spot = [spot[0] + rng.uniform(-14, 14), spot[1] + rng.uniform(-14, 14), spot[2] + (height + 10) / 8]
    m.loft(rings, "Bark", sides=11)
    for _ in range(26):
        z = rng.uniform(0.34, 0.97)
        index = min(int(z * 8), 7)
        a, b, f = rings[index][0], rings[index + 1][0], z * 8 - index
        base = [p + (q - p) * f for p, q in zip(a, b)]
        yaw, length = rng.uniform(0, 360), rng.uniform(120, 300) * (1.25 - z)
        tip = limb(m, base, rng.uniform(62, 108), yaw, length, radius * 0.22 * (1.3 - z), 1.6, 5)
        for side in (-1, 1):
            limb(m, tip, rng.uniform(50, 110), yaw + side * rng.uniform(15, 50), length * 0.45, 1.8, 0.4, 4)
        middle = [p + (q - p) * 0.55 for p, q in zip(base, tip)]
        limb(m, middle, rng.uniform(60, 110), yaw + rng.choice((-55, 55)), length * 0.4, 1.8, 0.4, 4)
    m.collide((0, 0, height / 2), (radius * 2, radius * 2, height))
    m.export()


def forest_things():
    # Large plates, so a big place needs only a few of them. Pivot in the middle of the visible side.
    for name, slot, size, z in (("SM_Ground_4000", "ForestFloor", 4000, -10), ("SM_Floor_1200", "Floor", 1200, -10), ("SM_Ceiling_1200", "Ceiling", 1200, 10)):
        m = Model(name)
        m.box((0, 0, z), (size, size, 20), slot)
        m.collide((0, 0, z), (size, size, 20))
        m.export()

    for name, seed, size in (("SM_Rock_A", 2, 70), ("SM_Rock_B", 5, 130)):
        rng = random.Random(seed)
        m = Model(name)
        m.loft([((0, 0, -12), size * 0.55, size * 0.7), ((4, 3, size * 0.15), size * 0.62, size * 0.8), ((-6, 5, size * 0.4), size * 0.5, size * 0.62),
                ((3, -4, size * 0.62), size * 0.26, size * 0.34)], "Rock", sides=7, square=rng.uniform(2, 3), smooth=False)
        m.box((size * 0.5, -size * 0.3, size * 0.1), (size * 0.6, size * 0.5, size * 0.4), "Rock", turn=(20, 14, 33), bevel=size * 0.08)
        m.collide((0, 0, size * 0.28), (size * 1.0, size * 1.3, size * 0.66))
        m.export()

    m = Model("SM_FallenTrunk")
    m.loft([((0, -210, 20), 26, 26), ((8, -100, 24), 24, 24), ((0, 40, 26), 21, 21), ((-12, 200, 24), 15, 15)], "Bark", sides=10)
    for y, yaw in ((-120, 10), (-10, 170), (60, 40), (130, 200)):
        limb(m, (0, y, 34), 55, yaw, 70, 4, 0.8, 5)
    m.collide((0, -5, 24), (46, 410, 46))
    m.export()

    for name, seed, count in (("SM_Fern_A", 1, 13), ("SM_Fern_B", 2, 18)):
        rng = random.Random(seed)
        m = Model(name)
        for i in range(count):                                # Leaves that bend outward: three flat pieces each.
            yaw, spot, tilt, piece = i * 360 / count + rng.uniform(-12, 12), [0, 0, 0], rng.uniform(12, 35), rng.uniform(16, 26)
            for k in range(3):
                t, y = math.radians(tilt), math.radians(yaw)
                way = (math.sin(t) * math.cos(y), math.sin(t) * math.sin(y), math.cos(t))
                m.box([p + w * piece / 2 for p, w in zip(spot, way)], (0.5, (7, 6, 3)[k], piece * 1.05), "Leaves", turn=(0, -tilt, yaw))
                spot = [p + w * piece for p, w in zip(spot, way)]
                tilt += rng.uniform(25, 38)
        m.export()


def exit_door():
    """A door frame that stands alone, with black nothing behind it. The EXIT sign above it is a separate Blueprint."""
    m = Model("SM_ExitDoor")
    for y in (-57, 57):
        m.box((0, y, 115), (24, 14, 230), "Metal", bevel=1)
    m.box((0, 0, 221), (24, 128, 22), "Metal", bevel=1)
    m.box((-9, 0, 105), (4, 102, 210), "Void")
    m.box((34, -84, 104), (5, 92, 206), "Door", turn=(0, 0, -62), bevel=0.8)   # The door itself stands open.
    m.box((0, 0, 1), (30, 104, 2), "Metal")
    m.collide((-9, 0, 115), (8, 128, 230))
    for y in (-57, 57):
        m.collide((0, y, 115), (24, 14, 230))
    m.export()


# --- The parking garage ---

def garage_things():
    m = Model("SM_GarageColumn")
    m.box((0, 0, 150), (50, 50, 300), "Concrete", bevel=3)
    m.box((0, 0, 60), (52, 52, 60), "Hazard", bevel=3)
    m.collide((0, 0, 150), (50, 50, 300))
    m.export()

    m = Model("SM_Car")                                       # 440 long along X, the front at +X.
    m.box((0, 0, 58), (440, 170, 46), "CarPaint", bevel=10)
    m.box((165, 0, 78), (108, 160, 16), "CarPaint", turn=(0, -4, 0), bevel=6)
    m.box((-25, 0, 106), (190, 138, 48), "Glass", turn=(0, 0, 0), bevel=14)
    m.box((-28, 0, 130), (150, 132, 5), "CarPaint", bevel=2)
    for y in (-68, 68):
        m.box((-25, y, 106), (6, 6, 48), "CarPaint")
    m.box((219, 0, 48), (10, 168, 18), "Plastic", bevel=3)
    m.box((-219, 0, 48), (10, 168, 18), "Plastic", bevel=3)
    m.box((221, 0, 64), (3, 70, 10), "Plastic")
    for y in (-64, 64):
        m.box((220, y, 66), (4, 30, 12), "Glass", bevel=1)
        m.box((-220, y, 66), (4, 26, 12), "RedPaint", bevel=1)
    for x in (-135, 138):
        for y in (-80, 80):
            m.cylinder((x, y, 32), 32, 22, "Rubber", axis="y", sides=18)
            m.cylinder((x, y * 1.14, 32), 18, 2, "Metal", axis="y", sides=12)
    m.collide((0, 0, 50), (440, 172, 70))
    m.collide((-25, 0, 106), (180, 140, 52))
    m.export()


start()
for make in (safe_door, ammo_box, shelf, table, note, forest_things, exit_door, garage_things):
    make()
tall_tree("SM_ForestTree_A", 21, 1300, 26)
tall_tree("SM_ForestTree_B", 34, 1500, 34)
tall_tree("SM_ForestTree_C", 55, 1100, 19)
print("PLACES OK")
