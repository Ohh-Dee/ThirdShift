"""The room kit: walls, doors, floor, ceiling and lights that snap together.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_room_kit.py

Walls run along Y, are 20 thick and 300 tall, and look the same from both sides. The pivot is at the bottom center.
Exceptions, because they are easier to place: a floor's pivot is on top, and ceiling pieces have theirs where they touch the ceiling.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start

HEIGHT, THICK = 300, 20
DOOR_W, DOOR_H = 100, 210
LOWER = 95  # Height of the darker paint on the lower wall.


def wall_part(m, y1, y2, z1, z2):
    """Part of a wall: dark paint below, light paint above, with a rail between and a baseboard."""
    middle, width = (y1 + y2) / 2, y2 - y1
    if z1 < LOWER:
        m.box((0, middle, (z1 + LOWER) / 2), (THICK, width, LOWER - z1), "WallLower")
        m.box((0, middle, LOWER), (THICK + 3, width, 5), "Trim")
        m.box((0, middle, 5), (THICK + 3, width, 10), "Trim")
        z1 = LOWER
    m.box((0, middle, (z1 + z2) / 2), (THICK, width, z2 - z1), "Wall")


def wall(length):
    m = Model("SM_Wall_%d" % length)
    wall_part(m, -length / 2, length / 2, 0, HEIGHT)
    m.collide((0, 0, HEIGHT / 2), (THICK, length, HEIGHT))
    m.export()


def wall_door():
    """200 wide, with a 100 x 210 opening and a metal frame around it."""
    m = Model("SM_WallDoor_200")
    half = DOOR_W / 2
    for side in (-1, 1):
        inner, outer = side * half, side * 100
        wall_part(m, min(inner, outer), max(inner, outer), 0, HEIGHT)
        m.box((0, side * (half + 2), DOOR_H / 2), (THICK + 6, 8, DOOR_H), "Metal")
        m.collide((0, (inner + outer) / 2, HEIGHT / 2), (THICK, 50, HEIGHT))
    wall_part(m, -half, half, DOOR_H, HEIGHT)
    m.box((0, 0, DOOR_H + 2), (THICK + 6, DOOR_W + 12, 8), "Metal")
    m.collide((0, 0, (DOOR_H + HEIGHT) / 2), (THICK, DOOR_W, HEIGHT - DOOR_H))
    m.export()


def wall_window():
    """200 wide, with a window of 160 x 120. The glass stops bullets and zombies, but not the view."""
    m = Model("SM_WallWindow_200")
    half, low, high = 80, 100, 220
    for side in (-1, 1):
        wall_part(m, min(side * half, side * 100), max(side * half, side * 100), 0, HEIGHT)
        m.box((0, side * (half - 2), (low + high) / 2), (THICK + 5, 5, high - low), "Metal", bevel=0.6)
    wall_part(m, -half, half, 0, low)
    wall_part(m, -half, half, high, HEIGHT)
    for z in (low + 1, high - 1):
        m.box((0, 0, z), (THICK + (9 if z < 150 else 5), half * 2 + 10, 5), "Metal", bevel=0.6)
    m.box((0, 0, (low + high) / 2), (5, 4, high - low), "Metal")
    m.box((0, 0, (low + high) / 2), (1, half * 2 - 6, high - low - 6), "WindowGlass")
    m.collide((0, 0, HEIGHT / 2), (THICK, 200, HEIGHT))
    m.export()


def door():
    m = Model("SM_Door")
    m.box((0, 0, 104), (5, 94, 206), "Door", bevel=0.6)
    m.box((0, 20, 160), (6, 18, 50), "Glass")       # Narrow window.
    m.box((0, 0, 14), (6, 88, 22), "Metal")         # Kick plate.
    for side in (-1, 1):
        m.box((side * 3.2, 38, 102), (1.5, 6, 18), "Metal", bevel=0.4)
        m.cylinder((side * 7, 33, 104), 1.2, 14, "Metal", axis="y", sides=10)
    m.collide((0, 0, 104), (6, 94, 206))
    m.export()


def door_blocker():
    """Fills the opening of SM_WallDoor_200, so the door seems never to have been there."""
    m = Model("SM_DoorBlocker")
    # Wide and tall enough to hide the metal frame as well.
    width, height, thick = DOOR_W + 14, DOOR_H + 8, THICK + 7
    m.box((0, 0, LOWER / 2), (thick, width, LOWER), "WallLower")
    m.box((0, 0, (LOWER + height) / 2), (thick, width, height - LOWER), "Wall")
    m.box((0, 0, LOWER), (thick + 2, width, 5), "Trim")
    m.box((0, 0, 5), (thick + 2, width, 10), "Trim")
    m.collide((0, 0, height / 2), (thick, width, height))
    m.export()


def floor():
    m = Model("SM_Floor_200")
    m.box((0, 0, -5), (200, 200, 10), "Floor")
    m.collide((0, 0, -5), (200, 200, 10))
    m.export()


def ceiling():
    m = Model("SM_Ceiling_200")
    m.box((0, 0, 5), (200, 200, 10), "Ceiling")
    m.collide((0, 0, 5), (200, 200, 10))
    m.export()


def ceiling_light():
    """A fluorescent panel, 120 x 60, that hangs 6 cm below the ceiling."""
    m = Model("SM_CeilingLight")
    for side in (-1, 1):
        m.box((0, side * 58.5, -3), (60, 3, 6), "Metal")
        m.box((side * 28.5, 0, -3), (3, 114, 6), "Metal")
    m.box((0, 0, -2), (54, 114, 2), "LightWhite")
    m.box((0, 0, -4), (1.5, 114, 2), "Metal")
    m.export()


def exit_light():
    """The red light to follow. Pivot on the wall; it sticks out along +X. Hang it above a door."""
    m = Model("SM_ExitLight")
    m.box((1, 0, 0), (2, 20, 14), "Metal")
    m.box((7, 0, 0), (10, 48, 20), "Metal", bevel=0.8)
    m.box((12.2, 0, 0), (1, 44, 16), "LightRed")
    m.text("EXIT", (13, 0, 0), 15, "LightWhite", depth=0.8)
    m.export()


def baseboard():
    m = Model("SM_Baseboard_200")
    m.box((1, 0, 5), (2, 200, 10), "Trim")
    m.export()


start()
for size in (100, 200, 400):
    wall(size)
wall_door()
wall_window()
door()
door_blocker()
floor()
ceiling()
ceiling_light()
exit_light()
baseboard()
print("ROOM KIT OK")
