"""Build L_Night_Systems: the whole building and the lost places, made of our room kit.

Seen from above (numbers in cm, X to the right, Y down). D = safe door:

 -800           0        800       1600                2700
 -800 +---------+---------+---------+-------------------+
      |         |  break  | meeting |   server room     |
      |         |  room   +  room   +                   |
    0 +---------+---x-----+---x-----+          200 +-x--+
      | SECURITY|                   |              |    |
  300 | OFFICE  D                   |   400        |    |
      | (safe)  |                   +----panel-----+ b  |
  600 +----D----+       hub         |              | a  |
      |         |                 Normal  shift  Wrong  |
  900 | archive x                   |     room     | k  |
      |         |                   |              |    |
 1200 |         +--------+  +-------+-Forest-Plant-+    |
 1500 +---------+---800--+--corridor--------------------+

The shift room's walls, floor and lights belong to its four versions, see build_rooms.py (run that first).
Three of its four doors lead into the corridor. Red signs there show the way back to the hub.
Repairing the shift room's panel can also lead to a lost place, see lost_places.py.
Safe to re-run: it clears and rebuilds only this level.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lost_places
import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, darkness, finish, nav_bounds, open_level, piece, place

NAME = "L_Night_Systems"

# Rooms as (left, top, right, bottom), and surfaces that differ from the normal office.
ROOMS = [
    ((0, 0, 1600, 1200), {}),
    ((800, 1200, 2400, 1600), {}),
    ((2400, 200, 2800, 1600), {}),
    ((-800, 0, 0, 600), {}),
    ((-800, 600, 0, 1600), {"Floor": "Concrete"}),
    ((0, -800, 800, 0), {}),
    ((800, -800, 1600, 0), {}),
    ((1600, -800, 2800, 200), {"Floor": "Concrete", "Ceiling": "Concrete"}),
]

# (x1, y1, x2, y2, doors)
WALLS = [
    (0, 0, 0, 1200, (300, 900)), (0, 1200, 0, 1500, ()),                 # hub / office and archive
    (0, 0, 1600, 0, (400, 1200)), (1600, 0, 1600, 400, ()),              # hub / break room and meeting room
    (0, 1200, 1000, 1200, ()), (1200, 1200, 1600, 1200, ()),             # hub / corridor
    (800, 1200, 800, 1500, ()), (800, 1500, 2700, 1500, ()),
    (2400, 200, 2400, 400, ()), (2700, 200, 2700, 1500, ()),             # back hall
    (-800, 0, 0, 0, ()), (-800, 0, -800, 600, ()), (-800, 600, 0, 600, (-400,)),      # security office
    (-800, 600, -800, 1500, ()), (-800, 1500, 0, 1500, ()),              # archive
    (0, -800, 0, 0, ()), (0, -800, 1600, -800, ()), (800, -800, 800, 0, (-400,)),     # break room and meeting room
    (1600, -800, 1600, 0, (-400,)), (1600, -800, 2700, -800, ()), (2700, -800, 2700, 200, ()),   # server room
    (1600, 200, 2700, 200, (2500,)),
]


def swapped(actor, surfaces):
    component = actor.static_mesh_component
    for i, slot in enumerate(component.get_material_slot_names()):
        if str(slot) in surfaces:
            component.set_material(i, lost_places.material(surfaces[str(slot)]))


def shell():
    for number, ((left, top, right, bottom), surfaces) in enumerate(ROOMS):
        for x in range(left + 100, right, 200):
            for y in range(top + 100, bottom, 200):
                swapped(piece("Floor_%d_%d_%d" % (number, x, y), "SM_Floor_200", (x, y, 0), folder="Floor"), surfaces)
                swapped(piece("Ceiling_%d_%d_%d" % (number, x, y), "SM_Ceiling_200", (x, y, kit.HEIGHT), folder="Ceiling"), surfaces)
    count = 0
    for x1, y1, x2, y2, doors in WALLS:
        for mesh, spot, yaw in kit.wall(x1, y1, x2, y2, doors=doors):
            piece("Wall_%d" % count, mesh, spot, yaw)
            count += 1


def furniture():
    def put(label, mesh, x, y, yaw=0, z=0):
        return piece(label, mesh, (x, y, z), yaw, "Props")
    def screen(label, x, y, yaw):
        put(label, "SM_CRTMonitor", x, y, yaw, 75).set_editor_property("tags", ["ShiftLight"])  # Goes dark in a blackout.

    # Hub
    put("Desk_A", "SM_OfficeDesk", 900, 250, 180)
    screen("Desk_A_Monitor", 905, 235, 170)
    put("Desk_A_Chair", "SM_OfficeChair", 810, 260, 20)
    put("Desk_B", "SM_OfficeDesk", 900, 950, 180)
    put("Desk_B_Chair", "SM_OfficeChair", 800, 930, -35)
    for i in range(3):
        put("Cabinet_%d" % i, "SM_FilingCabinet", 1400 + i * 48, 42, 90)
    put("Cooler", "SM_WaterCooler", 1560, 330, 180)
    put("Clock", "SM_WallClock", 14, 600, 0, 220)
    # Security office
    put("GuardChair", "SM_OfficeChair", -565, 300, 180)
    put("OfficeCabinet", "SM_FilingCabinet", -760, 560, -90)
    put("OfficeClock", "SM_WallClock", -786, 300, 0, 225)
    # Archive: rows of shelves with ways between them
    for i, (x, y) in enumerate(((-640, 900), (-640, 1110), (-420, 960), (-420, 1170), (-200, 1170))):
        put("Shelf_%d" % i, "SM_ArchiveShelf", x, y, 0)
    put("Shelf_Back_0", "SM_ArchiveShelf", -550, 1462, -90)
    put("Shelf_Back_1", "SM_ArchiveShelf", -300, 1462, -90)
    # Break room
    put("Vending_0", "SM_VendingMachine", 250, -745, 90).set_editor_property("tags", ["ShiftLight"])
    put("Vending_1", "SM_VendingMachine", 350, -745, 90).set_editor_property("tags", ["ShiftLight"])
    put("BreakCooler", "SM_WaterCooler", 450, -755, 90)
    for i, (x, y) in enumerate(((260, -400), (560, -250), (520, -560))):
        put("BreakTable_%d" % i, "SM_OfficeDesk", x, y, 90 * i)
        put("BreakChair_%d" % i, "SM_OfficeChair", x + 85, y - 20, 170 + 40 * i)
    # Meeting room
    put("Meeting", "SM_MeetingTable", 1200, -450, 90)
    for i in range(3):
        put("MeetingChair_A%d" % i, "SM_OfficeChair", 1090 + i * 110, -560, 80 + i * 13)
        put("MeetingChair_B%d" % i, "SM_OfficeChair", 1090 + i * 110, -340, -95 + i * 9)
    # Server room: two rows
    for row, y in enumerate((-620, -300)):
        for i in range(9):
            if i not in (4,):
                put("Rack_%d_%d" % (row, i), "SM_ServerRack", 1800 + i * 64, y, 90 if row else -90).set_editor_property("tags", ["ShiftLight"])


def lights():
    lamps = [(350, 350), (350, 900), (950, 600), (1400, 350), (1400, 950), (1000, 1350), (1700, 1350), (2250, 1350), (2550, 750),
             (-560, 300), (-190, 300), (-400, 1040), (400, -400), (1200, -420), (1950, -460), (2500, -300)]
    for i, (x, y) in enumerate(lamps):
        broken = i in (3, 6, 8, 11, 15)
        place("BP_NightCeilingLight_Broken" if broken else "BP_NightCeilingLight", "Light_%d" % i, (x, y, kit.HEIGHT), folder="Lights")
    for i, (x, y) in enumerate([(230, 420), (820, 560), (1300, 820), (2250, 1420), (-250, 480), (-120, 1400), (700, -700), (1450, -150), (2200, -120)]):
        place("BP_NightEmergencyLight", "Emergency_%d" % i, (x, y, kit.HEIGHT), folder="Lights")
    # The way back: at the corner, and at the opening to the hub.
    place("BP_NightExitSign", "Exit_Corner", (2550, 1490, 240), -90, folder="Lights")
    place("BP_NightExitSign", "Exit_Corridor", (810, 1350, 240), 0, folder="Lights")


NOTES = [
    ((-400, 14, 150), 90, "THIRD SHIFT, READ THIS\nBoth office doors down = nothing gets in. But they eat power.\nFive seconds of quiet and they forget you. Then open up again."),
    ((14, -300, 150), 0, "Whoever took my lunch: there was an eye in the fridge.\nIt looked at me. It is still looking."),
    ((1586, -650, 150), 180, "Minutes, item 4: the ones with the eye do not bite.\nThey TELL. Do not let them look at you for long."),
    ((2686, -600, 150), 180, "The panel in the moving room is never really fixed.\nIf the walls are gone when you turn around: find the red EXIT."),
    ((1586, 700, 150), 180, "The wooden one in the archive is NOT ours.\nIt stands still as long as you look at it. So look at it."),
    ((-14, 1350, 150), 180, "Box 1996-B. Missing guards.\nAll last seen in front of the same panel."),
]


def gameplay():
    place(unreal.PlayerStart, "PlayerStart", (-250, 300, 92), 180)
    place("BP_NightShiftManager", "ShiftManager", (100, 100, 100))

    # The security office: the desk, two safe doors, the ammo box.
    doors = [place("BP_NightSafeDoor", "SafeDoor_Hub", (0, 300, 0), 180), place("BP_NightSafeDoor", "SafeDoor_Archive", (-400, 600, 0), -90)]
    room = place(unreal.SafeRoom, "SafeRoom", (-400, 300, 150), doors=doors)
    room.get_editor_property("area").set_editor_property("box_extent", unreal.Vector(385, 285, 160))
    place("BP_NightAmmoBox", "AmmoBox", (-660, 70, 0), 90)

    cameras = [place("BP_NightCamera", "Camera_" + label, spot, yaw, camera_name="CAM %02d - %s" % (i + 1, title)) for i, (label, title, spot, yaw) in enumerate((
        ("Hub", "OFFICE", (14, 1120, 270), -35),
        ("Corridor", "CORRIDOR", (2688, 1350, 270), 180),
        ("Back", "BACK HALL", (2650, 214, 270), 100),
        ("Archive", "ARCHIVE", (-786, 640, 270), 45),
        ("Break", "BREAK ROOM", (786, -760, 270), 140),
        ("Meeting", "MEETING ROOM", (814, -760, 270), 40),
        ("Server", "SERVER ROOM", (2686, -780, 270), 150),
    ))]
    place("BP_NightDesk", "SecurityDesk", (-680, 300, 0), 0, cameras=cameras)

    back = place(unreal.TargetPoint, "BackFromLostPlace", (700, 600, 92), 180)
    middle = (2000, 800, 0)
    variants = [place("BP_NightVariant_" + name, "Variant_" + name, middle) for name in ("Normal", "Wrong", "Forest", "Plant")]
    room = place("BP_NightShiftRoom", "ShiftRoom", middle, variants=variants, lost_places=lost_places.build(back))

    place("BP_NightPanel", "Panel_Hub", (800, 10, 140), 90)
    place("BP_NightPanel", "Panel_Corridor", (1500, 1490, 140), -90)
    # On the wall without doors, so the player looks away from all of them while the room changes.
    place("BP_NightPanel", "Panel_ShiftRoom", (2000, 410, 140), 90, shift_room_to_trigger=room)
    place("BP_NightPanel", "Panel_Archive", (-790, 1330, 140), 0)
    place("BP_NightPanel", "Panel_Break", (10, -550, 140), 0)
    place("BP_NightPanel", "Panel_Server", (2690, -150, 140), 180)

    for name, spot, enemy, count in (("BackHall", (2550, 500, 0), "BP_NightEnemy", 2), ("Archive", (-150, 1400, 0), "BP_NightMannequin", 1),
                                     ("Server", (2600, -450, 0), "BP_NightEyeCarrier", 1), ("Meeting", (1480, -700, 0), "BP_NightEyeCarrier", 1)):
        place(unreal.EnemySpawner, "Spawner_" + name, spot, 90, enemy_class=ts.load(BLUEPRINTS + enemy).generated_class(), max_alive=count)
    for i, (spot, yaw, text) in enumerate(NOTES):
        place("BP_NightNote", "Note_%d" % i, spot, yaw, text=unreal.Text(text))
    nav_bounds((950, 350, 150), (3700, 2500, 600))


open_level(NAME)
shell()
furniture()
darkness()
lights()
gameplay()
finish(NAME)
