"""The furniture and machines of the office.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_props.py

The front looks along +X and the pivot is at the bottom center. Things that hang on a wall (clock, camera,
repair panel) have their pivot where they touch the wall, in the middle.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start


def wall_clock():
    m = Model("SM_WallClock")
    m.cylinder((2, 0, 0), 17, 4, "Plastic", axis="x", sides=24)
    m.cylinder((4.1, 0, 0), 15, 0.6, "Paper", axis="x", sides=24)
    # Someone looking at the clock has +Y on their left, so clockwise is a negative angle.
    for hour in range(12):
        a = math.radians(-hour * 30)
        m.box((4.6, math.sin(a) * 12.5, math.cos(a) * 12.5), (0.6, 1, 3), "Plastic", turn=(-hour * 30, 0, 0))
    # Two minutes to three. It never moves; nobody has changed the battery.
    for degrees, length, width in ((-89, 7.5, 1.3), (-348, 11, 0.9)):
        a = math.radians(degrees)
        m.box((5.1, math.sin(a) * length / 2, math.cos(a) * length / 2), (0.5, width, length), "Plastic", turn=(degrees, 0, 0))
    m.cylinder((5.2, 0, 0), 1, 1, "Plastic", axis="x", sides=10)
    m.export()


def security_camera():
    """Pivot on the wall. The body looks 25 degrees down; BP_NightCamera's view starts at the lens."""
    m = Model("SM_SecurityCamera")
    m.box((1, 0, 0), (2, 12, 16), "Metal", bevel=0.3)
    m.cylinder((7, 0, 2), 1.8, 14, "Metal", axis="x", sides=10)
    m.cylinder((13, 0, 0), 2.6, 5, "Metal", sides=10)
    tilt = (0, -25, 0)
    m.box((20, 0, -7), (30, 11, 10), "Beige", turn=tilt, bevel=0.8)
    m.box((21, 0, -1), (34, 13, 1.2), "Beige", turn=tilt)
    m.cylinder((34, 0, -13.6), 4, 4, "Plastic", turn=(0, -115, 0), sides=14)
    m.cylinder((35.8, 0, -14.4), 3, 1, "Glass", turn=(0, -115, 0), sides=14)
    m.box((33.5, 4, -9.6), (2, 1.2, 1.2), "LightRed", turn=tilt)
    m.export()


def repair_panel():
    """The breaker box. The lamp on top uses the surface LightStatus, which the game turns green or red."""
    m = Model("SM_RepairPanel")
    m.box((7, 0, 0), (14, 60, 80), "Metal", bevel=0.8)
    m.box((14.3, 0, -4), (1.2, 50, 60), "PanelDark")
    for row in range(4):
        for col in (-1, 1):
            m.box((15.4, col * 11, 14 - row * 11), (1.6, 16, 7), "Plastic", bevel=0.3)
            m.box((17, col * 11 + (3 if (row + col) % 3 else -3), 14 - row * 11), (2.4, 4, 3.4), "Trim")
    m.box((14.8, 0, -29), (0.8, 50, 6), "Hazard")
    m.box((15, 0, 33), (3, 22, 9), "Trim")
    m.box((17, 0, 33), (2.5, 18, 6), "LightStatus", bevel=0.5)
    for side in (-1, 1):  # Pipes up to the ceiling. Hang the panel with its middle at 140.
        m.cylinder((5, side * 18, 99), 2.5, 118, "Metal", sides=10)
        m.cylinder((5, side * 18, 41), 3.6, 4, "Trim", sides=10)
    m.collide((8, 0, 0), (16, 60, 80))
    m.export()


start()
for build in (wall_clock, security_camera, repair_panel):
    build()
print("PROPS OK")
