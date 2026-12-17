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


def drawers(m, x, y, width, z, heights, slot):
    """A stack of drawer fronts with handles. x is the front side."""
    for height in heights:
        m.box((x + 0.8, y, z + height / 2), (1.6, width - 2, height - 1.5), slot, bevel=0.3)
        m.box((x + 3, y, z + height * 0.65), (2.5, 12, 1.5), "Trim")
        z += height


def security_desk():
    """The guard sits on the +X side. The monitors stand on it as separate models."""
    m = Model("SM_SecurityDesk")
    m.box((0, 0, 73), (80, 200, 4), "Laminate", bevel=0.8)
    m.box((-34, 0, 36), (3, 190, 70), "Metal")
    for side in (-1, 1):
        m.box((0, side * 78, 35.5), (70, 38, 71), "Metal")
        drawers(m, 35, side * 78, 38, 3, (28, 20, 20), "Metal")
    m.box((-30, 0, 88), (16, 196, 26), "Laminate", bevel=0.6)   # Raised shelf at the back.
    m.box((-21, 60, 82), (2, 40, 8), "Trim")                     # Switch strip with small lights.
    for i in range(5):
        m.box((-19.8, 46 + i * 7, 82), (0.8, 2.2, 2.2), "LightRed" if i == 3 else "LightGreen")
    m.collide((0, 0, 37.5), (80, 200, 75))
    m.collide((-30, 0, 88), (16, 196, 26))
    m.export()


def office_chair():
    m = Model("SM_OfficeChair")
    for i in range(5):
        a = math.radians(i * 72)
        m.box((math.cos(a) * 15, math.sin(a) * 15, 8), (30, 5, 4), "Plastic", turn=(0, 0, i * 72))
        m.cylinder((math.cos(a) * 28, math.sin(a) * 28, 3), 3, 4, "Plastic", axis="y", sides=8)
    m.cylinder((0, 0, 25), 3, 34, "Metal", sides=10)
    m.box((2, 0, 46), (46, 48, 9), "Fabric", bevel=2.5)
    m.box((-22, 0, 52), (4, 8, 24), "Plastic", turn=(0, 8, 0))
    m.box((-26, 0, 82), (8, 44, 48), "Fabric", turn=(0, 8, 0), bevel=2.5)
    for side in (-1, 1):
        m.box((-2, side * 27, 58), (4, 4, 18), "Plastic")
        m.box((0, side * 27, 68), (26, 6, 3), "Plastic", bevel=0.8)
    m.collide((-2, 0, 54), (54, 56, 108))
    m.export()


def crt_monitor():
    m = Model("SM_CRTMonitor")
    m.cylinder((0, 0, 1.5), 13, 3, "Beige", sides=16)
    m.cylinder((0, 0, 4), 6, 4, "Beige", sides=12)
    m.box((10, 0, 22), (16, 42, 34), "Beige", bevel=1.2)
    m.box((-6, 0, 22), (18, 34, 27), "Beige", bevel=2)
    m.box((-18, 0, 22), (10, 22, 18), "Beige", bevel=2)
    m.box((18.2, 0, 24), (1, 35, 26), "Plastic")
    m.box((18.8, 0, 24), (1, 32, 23), "Screen")
    for i in range(3):
        m.box((18.3, 10 + i * 3.5, 7.8), (1, 2, 1.5), "Plastic")
    m.box((18.3, -14, 7.8), (1, 1.2, 1.2), "LightGreen")
    m.collide((0, 0, 20), (42, 42, 40))
    m.export()


def keyboard():
    m = Model("SM_Keyboard")
    m.box((0, 0, 1.2), (17, 46, 2.4), "Beige", turn=(0, -3, 0), bevel=0.4)
    for row in range(5):
        for col in range(14):
            m.box((-5.6 + row * 2.8, -19.5 + col * 3, 2.9 - row * 0.15), (2.2, 2.4, 1.2), "Plastic")
    m.export()


def filing_cabinet():
    m = Model("SM_FilingCabinet")
    m.box((0, 0, 65), (60, 46, 130), "Metal", bevel=0.6)
    for i in range(4):
        z = 18 + i * 31.5
        m.box((30.8, 0, z), (1.6, 42, 29), "Metal", bevel=0.4)
        m.box((33, 0, z + 5), (3, 14, 2), "Trim")
        m.box((31.9, 0, z + 11), (0.6, 10, 4), "Paper")
    m.collide((0, 0, 65), (62, 46, 130))
    m.export()


def office_desk():
    m = Model("SM_OfficeDesk")
    m.box((0, 0, 73), (70, 140, 4), "Wood", bevel=0.6)
    m.box((-31, 0, 45), (2, 130, 50), "Wood")
    m.box((0, 47, 35.5), (62, 40, 71), "Wood")
    drawers(m, 31, 47, 40, 4, (28, 18, 18), "Wood")
    for x in (-30, 30):
        m.box((x, -65, 35.5), (5, 5, 71), "Metal")
    m.collide((0, 0, 37.5), (70, 140, 75))
    m.export()


def water_cooler():
    m = Model("SM_WaterCooler")
    m.box((0, 0, 48), (32, 32, 96), "Beige", bevel=1)
    m.box((14, 0, 78), (8, 24, 22), "Plastic")
    for side, slot in ((-1, "LightRed"), (1, "Water")):
        m.box((19, side * 6, 82), (4, 3, 4), slot)
    m.box((17, 0, 66), (8, 22, 2), "Metal")
    m.cylinder((0, 0, 100), 7, 8, "Plastic", sides=12)
    m.cylinder((0, 0, 108), 8, 10, "Water", sides=16, top_radius=14)
    m.cylinder((0, 0, 128), 14, 30, "Water", sides=16)
    m.collide((0, 0, 72), (34, 34, 144))
    m.export()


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
for build in (security_desk, office_chair, crt_monitor, keyboard, filing_cabinet, office_desk, water_cooler,
              wall_clock, security_camera, repair_panel):
    build()
print("PROPS OK")
