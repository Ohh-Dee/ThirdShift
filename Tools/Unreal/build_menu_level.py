"""Build L_Night_MainMenu: the guard's desk at night, behind the main menu.

It also tells both game modes about each other's level. Run build_blueprints.py and build_systems_level.py first.
Safe to re-run.
"""
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, MAPS, darkness, finish, open_level, piece, place

NAME = "L_Night_MainMenu"

open_level(NAME)
rng = random.Random(3)
for x in (100, 300, 500):
    for y in (-300, -100, 100, 300):
        piece("Floor_%d_%d" % (x, y), "SM_Floor_200", (x, y, 0), folder="Floor")
        mesh, spot, yaw = kit.ceiling(x, y, rng)
        piece("Ceiling_%d_%d" % (x, y), mesh, (*spot, kit.HEIGHT), yaw, "Ceiling")
count = 0
for line in ((0, -400, 0, 400, [200]), (0, -400, 600, -400), (0, 400, 600, 400), (600, -400, 600, 400)):
    for mesh, spot, yaw in kit.wall(*line):
        piece("Wall_%d" % count, mesh, spot, yaw)
        count += 1
piece("Door", "SM_Door", (0, 200, 0), 0, "Props")
place("BP_NightExitSign", "Exit", (10, 200, 240), 0)
place("BP_NightDesk", "Desk", (75, -90, 0), 0)
piece("Chair", "SM_OfficeChair", (190, -60, 0), 150, "Props")
piece("Clock", "SM_WallClock", (10, -90, 220), 0, "Props")
piece("Cabinet_1", "SM_FilingCabinet", (40, -365, 0), 0, "Props")
piece("Cabinet_2", "SM_FilingCabinet", (40, -317, 0), 0, "Props")
place("BP_NightCeilingLight_Broken", "Lamp", (260, 0, kit.HEIGHT))
camera = place(unreal.CameraActor, "MenuCamera", (470, 40, 150), 180)
camera.camera_component.set_editor_property("constrain_aspect_ratio", False)
darkness()
finish(NAME, "BP_NightMenuGameMode")

for game_mode, setting, level in (("BP_NightGameMode", "main_menu_level", NAME), ("BP_NightMenuGameMode", "night_level", "L_Night_Systems")):
    bp = ts.load(BLUEPRINTS + game_mode)
    ts.defaults(bp).set_editor_property(setting, ts.load(MAPS + level))
    ts.finish(bp)
unreal.log("MENU OK")
