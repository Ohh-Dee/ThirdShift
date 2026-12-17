"""Build L_Night_Systems: a small level that uses every system, made of our room kit.

Seen from above (numbers in cm, X to the right, Y down):

      0              1000 1200   1600     2000     2400   2700
   0  +--------------------------+
      |  desk                    |
 400  |           hub            +-----panel--------+------+
      |                          |                  |      |
 800  |                        Normal  shift room Wrong    |
      |                          |                  |      |
1200  +-------------+    +-------+--Forest--Plant---+      |
              800   |      corridor                        |
1500                +--------------------------------------+

The shift room's walls, floor and lights belong to its four versions, see build_rooms.py (run that first).
Three of its four doors lead into the corridor. Red signs there show the way back to the hub.
Safe to re-run: it clears and rebuilds only this level.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, darkness, finish, nav_bounds, open_level, piece, place

NAME = "L_Night_Systems"


def shell():
    for x in range(100, 2800, 200):
        for y in range(100, 1600, 200):
            if 1600 < x and y < 400 or 1600 < x < 2400 and y < 1200:
                continue  # Outside the building, or inside the shift room.
            piece("Floor_%d_%d" % (x, y), "SM_Floor_200", (x, y, 0), folder="Floor")
            piece("Ceiling_%d_%d" % (x, y), "SM_Ceiling_200", (x, y, kit.HEIGHT), folder="Ceiling")
    walls = [
        (0, 0, 0, 1200), (0, 0, 1600, 0), (1600, 0, 1600, 400),        # hub: left, back, right
        (0, 1200, 1000, 1200), (1200, 1200, 1600, 1200),               # hub: front, with a way to the corridor
        (800, 1200, 800, 1500), (800, 1500, 2700, 1500),               # corridor
        (2400, 400, 2700, 400), (2700, 400, 2700, 1500),               # its part behind the shift room
    ]
    count = 0
    for line in walls:
        for mesh, spot, yaw in kit.wall(*line):
            piece("Wall_%d" % count, mesh, spot, yaw)
            count += 1


def furniture():
    piece("Desk_A", "SM_OfficeDesk", (900, 250, 0), 180, "Props")
    monitor = piece("Desk_A_Monitor", "SM_CRTMonitor", (905, 235, 75), 170, "Props")
    monitor.set_editor_property("tags", ["ShiftLight"])  # Goes dark in a blackout.
    piece("Desk_A_Chair", "SM_OfficeChair", (810, 260, 0), 20, "Props")
    piece("Desk_B", "SM_OfficeDesk", (900, 950, 0), 180, "Props")
    piece("Desk_B_Chair", "SM_OfficeChair", (800, 930, 0), -35, "Props")
    for i in range(3):
        piece("Cabinet_%d" % i, "SM_FilingCabinet", (1400 + i * 48, 42, 0), 90, "Props")
    piece("Cooler", "SM_WaterCooler", (1560, 330, 0), 180, "Props")
    piece("Clock", "SM_WallClock", (10, 300, 220), 0, "Props")
    piece("GuardChair", "SM_OfficeChair", (235, 300, 0), 180, "Props")


def lights():
    lamps = [(350, 350), (350, 900), (950, 600), (1400, 350), (1400, 950), (1000, 1350), (1700, 1350), (2250, 1350), (2550, 750)]
    for i, (x, y) in enumerate(lamps):
        broken = i in (3, 6, 8)
        place("BP_NightCeilingLight_Broken" if broken else "BP_NightCeilingLight", "Light_%d" % i, (x, y, kit.HEIGHT), folder="Lights")
    for i, (x, y) in enumerate([(230, 420), (820, 560), (1300, 820), (2250, 1420)]):
        place("BP_NightEmergencyLight", "Emergency_%d" % i, (x, y, kit.HEIGHT), folder="Lights")
    # The way back: at the corner, and at the opening to the hub.
    place("BP_NightExitSign", "Exit_Corner", (2550, 1490, 240), -90, folder="Lights")
    place("BP_NightExitSign", "Exit_Corridor", (810, 1350, 240), 0, folder="Lights")


def gameplay():
    place(unreal.PlayerStart, "PlayerStart", (700, 600, 92), 0)
    place("BP_NightShiftManager", "ShiftManager", (100, 100, 100))

    cameras = [
        place("BP_NightCamera", "Camera_Hub", (14, 1120, 270), -35, camera_name="CAM 01 - OFFICE"),
        place("BP_NightCamera", "Camera_Corridor", (2688, 1350, 270), 180, camera_name="CAM 02 - CORRIDOR"),
        place("BP_NightCamera", "Camera_Back", (2650, 414, 270), 100, camera_name="CAM 03 - BACK HALL"),
    ]
    place("BP_NightDesk", "SecurityDesk", (120, 300, 0), 0, cameras=cameras)

    middle = (2000, 800, 0)
    variants = [place("BP_NightVariant_" + name, "Variant_" + name, middle) for name in ("Normal", "Wrong", "Forest", "Plant")]
    room = place("BP_NightShiftRoom", "ShiftRoom", middle, variants=variants)

    place("BP_NightPanel", "Panel_Hub", (1200, 10, 140), 90)
    place("BP_NightPanel", "Panel_Corridor", (1500, 1490, 140), -90)
    # On the wall without doors, so the player looks away from all of them while the room changes.
    place("BP_NightPanel", "Panel_ShiftRoom", (2000, 410, 140), 90, shift_room_to_trigger=room)

    place(unreal.EnemySpawner, "Spawner_BackHall", (2550, 500, 0), 90,
          enemy_class=ts.load(BLUEPRINTS + "BP_NightEnemy").generated_class())
    nav_bounds((1350, 750, 150), (2900, 1700, 600))


open_level(NAME)
shell()
furniture()
darkness()
lights()
gameplay()
finish(NAME)
