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
Repairing the shift room's panel leads to a lost place first, see lost_places.py.
Safe to re-run: it clears and rebuilds only this level.
"""
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lost_places
import ts_common as ts
import ts_kit as kit
from ts_level import BLUEPRINTS, darkness, finish, nav_bounds, open_level, piece, place, scatter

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

# (x1, y1, x2, y2, doors, windows)
WALLS = [
    (0, 0, 0, 1200, (300, 900), (100, 500)), (0, 1200, 0, 1500, ()),                 # hub / office and archive
    (0, 0, 1600, 0, (400, 1200), (200, 600, 1000)), (1600, 0, 1600, 400, ()),              # hub / break room and meeting room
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
    rng = random.Random(6)
    for number, ((left, top, right, bottom), surfaces) in enumerate(ROOMS):
        for x in range(left + 100, right, 200):
            for y in range(top + 100, bottom, 200):
                swapped(piece("Floor_%d_%d_%d" % (number, x, y), "SM_Floor_200", (x, y, 0), folder="Floor"), surfaces)
                name = "Ceiling_%d_%d_%d" % (number, x, y)
                if "Ceiling" in surfaces:
                    swapped(piece(name, "SM_Ceiling_200", (x, y, kit.HEIGHT), folder="Ceiling"), surfaces)
                else:
                    mesh, spot, yaw = kit.ceiling(x, y, rng)
                    piece(name, mesh, (*spot, kit.HEIGHT), yaw, "Ceiling")
    count = 0
    for x1, y1, x2, y2, doors, *windows in WALLS:
        for mesh, spot, yaw in kit.wall(x1, y1, x2, y2, doors=doors, windows=windows[0] if windows else ()):
            piece("Wall_%d" % count, mesh, spot, yaw)
            count += 1


def furniture():
    def put(label, mesh, x, y, yaw=0, z=0):
        return piece(label, mesh, (x, y, z), yaw, "Props")
    def screen(label, x, y, yaw):
        # 9.9: a computer you can shoot. Goes dark in a blackout (the tag).
        place("BP_NightComputer", label, (x, y, 75), yaw, "Props").set_editor_property("tags", ["ShiftLight"])

    # Hub
    put("Desk_A", "SM_OfficeDesk", 900, 250, 180)
    screen("Desk_A_Monitor", 905, 235, 170)
    put("Desk_A_Keyboard", "SM_Keyboard", 878, 235, 176, 75)
    put("Desk_A_Phone", "SM_DeskPhone", 890, 300, 150, 75)
    put("Desk_A_Mug", "SM_Mug", 878, 268, 70, 75)
    put("Desk_A_Bin", "SM_TrashBin", 900, 345, 40)
    screen("Desk_B_Monitor", 905, 960, 186)
    put("Desk_B_Keyboard", "SM_Keyboard", 878, 955, 184, 75)
    put("Desk_B_Papers", "SM_PaperTray", 905, 900, 175, 75)
    put("Desk_B_Mug", "SM_Mug", 882, 990, 200, 75)
    put("Desk_A_Chair", "SM_OfficeChair", 810, 260, 20)
    put("Desk_B", "SM_OfficeDesk", 900, 950, 180)
    put("Desk_B_Chair", "SM_OfficeChair", 800, 930, -35)
    for i in range(3):
        put("Cabinet_%d" % i, "SM_FilingCabinet", 1400 + i * 48, 42, 90)
    put("Cooler", "SM_WaterCooler", 1560, 330, 180)
    for i, (x, y, yaw) in enumerate(((940, 150, 90), (840, 350, 0), (940, 850, 90), (840, 1050, 0))):      # Cubicle walls around the desks.
        put("Divider_%d" % i, OFFICE + "Divider_2m_01a" if yaw else OFFICE + "Divider_1m_01a", x, y, yaw)
    put("Clock", "SM_WallClock", 14, 600, 0, 220)
    # Security office
    put("GuardChair", "SM_OfficeChair", -565, 300, 180)
    put("OfficeCabinet", "SM_FilingCabinet", -760, 560, -90)
    put("OfficeBin", "SM_TrashBin", -700, 440, 100)
    put("OfficeMug", "SM_Mug", -648, 352, 20, 75)
    put("OfficePhone", "SM_DeskPhone", -660, 245, 20, 75)
    put("Extinguisher", BUCKET + "Industrial/FireExtinguisher/SM_FireExtinguisher", -30, 560, 0)
    put("OfficeClock", "SM_WallClock", -786, 300, 0, 225)
    # Archive: rows of shelves with ways between them
    for i, (x, y) in enumerate(((-640, 900), (-640, 1110), (-420, 960), (-420, 1170), (-200, 1170))):
        put("Shelf_%d" % i, "SM_ArchiveShelf", x, y, 0)
    put("Shelf_Back_0", "SM_ArchiveShelf", -550, 1462, -90)
    put("Shelf_Back_1", "SM_ArchiveShelf", -300, 1462, -90)
    # Break room
    put("Vending_0", "SM_VendingMachine", 250, -745, 90).set_editor_property("tags", ["ShiftLight"])
    put("Vending_1", "SM_VendingMachine_B", 350, -745, 90).set_editor_property("tags", ["ShiftLight"])
    for i, (x, color) in enumerate(((250, (255, 236, 225)), (350, (225, 236, 255)))):
        # One lamp lights the products, the other one the room. The tag makes them go out in a blackout.
        for part, y, size, strength, shadows in (("In", -712, 110, 0.8, False), ("Out", -680, 420, 7.0, True)):
            lamp = place(unreal.PointLight, "VendingLight_%d_%s" % (i, part), (x + 12 * (part == "In"), y, 112), 0, "Lights")
            lamp.point_light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            ts.set_all(lamp.point_light_component, intensity=strength, attenuation_radius=float(size), light_color=unreal.Color(r=color[0], g=color[1], b=color[2]), cast_shadows=shadows)
            lamp.set_editor_property("tags", ["ShiftLight"])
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
                put("Rack_%d_%d" % (row, i), "SM_ServerRack" + ("", "_B", "_C")[(i + row) % 3], 1800 + i * 64, y, -90 if row else 90).set_editor_property("tags", ["ShiftLight"])

    for i in range(5):
        put("Tray_%d" % i, "SM_CableTray_200", 1800 + i * 200 - 100, -640, 90, kit.HEIGHT)
    put("AirCon_0", FACTORY + "SM_AC_Unit_A_01", 2640, -600, 90)
    put("AirCon_1", FACTORY + "SM_AC_Unit_A_01", 2640, -350, 90)
    put("ServerVent", FACTORY + "SM_ACVent_01", 2000, -784, 0, 230)
    put("ServerBox", FACTORY + "SM_ElectricBox_02", 1618, -120, 0, 150)

    # Stored and forgotten things: the corridor, the back hall, the archive and the server room.
    rng = random.Random(12)
    for i, (mesh, x, y, yaw) in enumerate((
            ("SM_TrolleyCart_01", 2080, 1445, 90), ("SM_WoodenCrate_01", 2630, 270, 4), ("SM_CardBox_01", 2625, 268, 30), ("SM_CardBox_01", 2560, 260, 80),
            ("SM_Barrel_02", 2655, 1180, 0), ("SM_Barrel_02", 2650, 1110, 70), ("SM_Cone", 1230, 1452, 0), ("SM_Cone", 2440, 1440, 0),
            ("SM_Plastic_Crate02", -40, 660, 10), ("SM_Plastic_Crate03", -42, 658, 34), ("SM_Plastic_Crate04", -42, 705, 80), ("SM_CardBox_01", -45, 1215, 85),
            ("SM_WoodenCableDrum_01", 2440, -700, 20), ("SM_WoodCrate_01", 2625, 900, 3), ("SM_WoodCrate_02", -560, 1330, 10))):     # 10.12: a pallet and a crate, not flat cardboard.
        height = {1: 0, 2: 86 + 18, 3: 18, 9: 35, 11: 18, 12: 70}.get(i, 0)
        put("Stored_%d" % i, FACTORY + mesh, x, y, yaw, height)
    pack_props()
    scatter("Rubbish", (0, 0, 0), [
        (FACTORY + mesh, [(*spot, height, rng.uniform(0, 360), 1) for spot in spots], False, False, 2500)
        for mesh, height, spots in (("SM_GarbageBud_02", 1, [(rng.uniform(820, 2380), rng.uniform(1230, 1480)) for _ in range(14)] + [(rng.uniform(2420, 2680), rng.uniform(250, 1450)) for _ in range(12)]),
                                    ("SM_Bottle_02", 4, [(2420, 1180), (640, -755), (1660, -90)]))], "Props")


BUCKET = "/Game/UnrealBucket/Library/"      # Fab pack, not on GitHub. We only point to it.


def pack_props():
    """10.12: more lived-in rooms, from the Fab packs (Oscar: "go through the packs and use more props").
    Small things on tables have no collision, so they never get in the way of a bullet or a foot."""
    def put(label, mesh, x, y, yaw=0, z=0, solid=True):
        actor = piece("Pack_" + label, mesh, (x, y, z), yaw, "Props")
        if not solid:
            actor.static_mesh_component.set_collision_profile_name("NoCollision")
        return actor
    various, archviz, tools = BUCKET + "Various/", BUCKET + "ArchViz/", BUCKET + "Tools/CarpenterTools/"
    # 10.9: paper on the walls and monitors. Sticky notes have their back at -X, like the wall notes.
    put("Roster", "SM_Roster", -786, 520, 0, 150, False)
    put("Sticky_Guard", "SM_StickyNote", -14, 470, 180, 140, False)
    put("Sticky_Cabinet", "SM_StickyNote", 1376, 42, 180, 110, False)
    put("Roster_Break", "SM_Roster", 14, -500, 0, 145, False)
    # Break room: someone makes real coffee here.
    put("Kettle", various + "Kettle/SM_Kettle_A", 245, -385, 110, 75, False)
    put("MokaPot", archviz + "MokaPot/SM_MokaPot", 545, -240, 30, 75, False)
    put("Grinder", archviz + "CoffeeGrinder/SM_CoffeeGrinder", 570, -270, 200, 75, False)
    # Security office: the night guard's own shelf, with the things a guard keeps at work.
    put("GuardShelf", archviz + "MetalFrameShelf/SM_MetalFrameShelf", -200, 30, 0, -19)   # Its pivot is 19 cm under its feet.
    put("Canteen", various + "Canteen/SM_Canteen", -215, 30, 60, 104, False)
    put("Drill", tools + "SM_HandDrill_A", -190, 28, 80, 147, False)
    # Meeting room: the boss's things.
    put("Sideboard", archviz + "ClassicConsole/SM_ClassicConsole", 1250, -770, 0)
    put("Globe", various + "VintageGlobe/SM_VintageGlobe", 1520, -720, 40)
    # Back hall: deliveries nobody unpacked.
    put("PalletJack", FACTORY + "SM_Wearhouse_Transpallet_01", 2620, 640, 0)
    put("Pallet", FACTORY + "SM_WoodCrate_01", 2620, 400, 90)
    put("Tank", FACTORY + "SM_WaterTank", 2630, 1380, 20)
    # Server room: the building's fuse board, and pipes along the ceiling.
    put("FuseBoard", FACTORY + "SM_ElectricalPanel_01", 1680, -790, 180, 110)   # Away from the breaker (MAIN SUPPLY).
    for i, x in enumerate(range(1700, 2700, 95)):
        put("Pipe_%d" % i, FACTORY + "SM_SteelPipe_01", x, -770, 0, 270, False).set_actor_rotation(unreal.Rotator(roll=0, pitch=90, yaw=0), False)
OFFICE = kit.OFFICE_PACK + "VOL11_ModularOffice/Meshes/SM_OfficeModule_"
FACTORY = "/Game/OvergrownFactoryENV/Meshes/Props/"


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
    ((2686, -600, 150), 180, "The panel in the moving room is never really fixed.\nIf there is no corridor behind the door: run. Find the red EXIT."),
    ((1586, 700, 150), 180, "The wooden one in the archive is NOT ours.\nIt stands still as long as you look at it. So look at it."),
    ((-14, 1350, 150), 180, "Box 1996-B. Missing guards.\nAll last seen in front of the same panel."),
]


PACK = "/Game/OvergrownFactoryENV/Material/"     # Fab pack, not on GitHub. We only point to it.


def stains():
    """10.8: water leaks running down the walls, puddles and oil on the floors, from the factory pack's decals.
    A decal paints itself onto whatever is inside its box, so each box is thinner than a wall (20 cm): it never shows
    through on the other side."""
    def stain(label, material, spot, rotation, half):
        decal = place(unreal.DecalActor, "Stain_" + label, spot, 0, "Props")
        decal.set_actor_rotation(unreal.Rotator(roll=rotation[0], pitch=rotation[1], yaw=rotation[2]), False)
        component = decal.get_component_by_class(unreal.DecalComponent)
        component.set_decal_material(ts.load(PACK + material))
        component.set_editor_property("decal_size", unreal.Vector(*half))
    # 10.8: our leak decal (soft on every side, see leak() in build_nature_materials.py). Stains 3 m wide, hanging from the
    # ceiling, with bare wall between them. (x, y, yaw)
    leak = "/Game/ThirdShift/Generated/Materials/M_TS_Leak"
    leak = leak if ts.assets.does_asset_exist(leak) else PACK + "MI_DecalLeak_01"
    for i, (x, y, yaw) in enumerate(((1450, 10, -90), (1000, 1490, 90), (1650, 1490, 90), (2350, 1490, 90),
                                     (-790, 900, 180), (-790, 1300, 180), (2690, 550, 0), (2690, 1150, 0))):
        decal = place(unreal.DecalActor, "Stain_Leak_%d" % i, (x, y, 235), 0, "Props")
        decal.set_actor_rotation(unreal.Rotator(roll=-90, pitch=0, yaw=yaw), False)
        component = decal.get_component_by_class(unreal.DecalComponent)
        component.set_decal_material(ts.load(leak))
        component.set_editor_property("decal_size", unreal.Vector(12, 65 + 10 * (i % 3), 150))   # Y is up after the turn.
    # Concrete damage beside doors, where trolleys and boots hit the wall.
    for i, (x, y, z, yaw) in enumerate(((1290, 10, 40, -90), (10, 830, 50, 180), (2410, 330, 60, 0))):
        stain("Dent_%d" % i, "MI_Dent_01", (x, y, z), (0, 0, yaw), (12, 30, 30))
    # Dark stains on the floors: under the leaks, and oil where machines and trolleys stood.
    for i, (x, y, size) in enumerate(((1300, 150, 90), (1300, 1420, 80), (2550, 800, 90), (-700, 1050, 70), (2200, -150, 70), (2600, 1300, 90))):
        stain("Floor_%d" % i, "MI_OilLeak_Decal", (x, y, 0), (0, -90, i * 47), (16, size, size * 1.3))


def gameplay():
    place(unreal.PlayerStart, "PlayerStart", (-250, 300, 92), 180)
    place("BP_NightShiftManager", "ShiftManager", (100, 100, 100))

    # The security office: the desk, two safe doors, the ammo box.
    doors = [place("BP_NightSafeDoor", "SafeDoor_Hub", (0, 300, 0), 180), place("BP_NightSafeDoor", "SafeDoor_Archive", (-400, 600, 0), -90)]
    room = place(unreal.SafeRoom, "SafeRoom", (-400, 300, 150), doors=doors)
    room.get_editor_property("area").set_editor_property("box_extent", unreal.Vector(385, 285, 160))
    place("BP_NightAmmoBox", "AmmoBox", (-660, 34, 0), 90)       # Hangs on the wall: its back is 19 cm behind its middle.
    place("BP_NightWeaponWall", "WeaponWall", (-790, 480, 0), 0)  # 9.11: on the west wall, guns kept from night to night.
    # 9.10: the SMG lies on a crate in the server room.
    piece("SMG_Crate", "SM_AmmoBox", (2450, -130, 0), 15, "Props")
    # 11.7: painkillers and medkits. Not all of them are there each night (see HealthPickup.h). None in the safe room.
    for label, what, spot, yaw in (("Pills_Break", "BP_NightPills", (250, -390, 75), 200), ("Pills_Meeting", "BP_NightPills", (1150, -470, 75.6), 120),
                                   ("Medkit_Archive", "BP_NightMedkit", (-720, 680, 0), 70), ("Medkit_Server", "BP_NightMedkit", (2500, -455, 0), 160)):
        place(what, label, spot, yaw, "Props")
    # 11.6: Oscar's office sound fills the open office, so it is not dead silent. Only on PCs that have the file (licence unknown).
    office = "/Game/ThirdShiftPrivate/Audio/SFX_Office_Loop"
    if ts.assets.does_asset_exist(office):
        ambience = place(unreal.AmbientSound, "OfficeAmbience", (800, 600, 150), 0, "Sound")
        ambience.audio_component.set_editor_property("sound", ts.load(office))
    place("BP_NightSMGPickup", "SMG_Pickup", (2450, -130, 42), 70, "Props")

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
    variants = [place("BP_NightVariant_" + name, "Variant_" + name, middle) for name in ("Normal", "Wrong", "Forest", "Plant",
                "Archive", "Break", "Servers", "Flooded", "Snowed", "Meeting", "Storage", "Shaken", "Blackout", "Overgrown", "Parlour")]
    room = place("BP_NightShiftRoom", "ShiftRoom", middle, variants=variants, lost_places=lost_places.build(back))

    place("BP_NightPanel", "Panel_Hub", (800, 10, 140), 90, panel_name="OFFICE (CAM 01)")
    place("BP_NightPanel", "Panel_Corridor", (1500, 1490, 140), -90, panel_name="CORRIDOR (CAM 02)")
    # On the wall without doors, so the player looks away from all of them while the room changes.
    place("BP_NightPanel", "Panel_ShiftRoom", (2000, 410, 140), 90, shift_room_to_trigger=room, panel_name="THE MOVING ROOM (NO CAMERA)")
    place("BP_NightPanel", "Panel_Archive", (-790, 1330, 140), 0, panel_name="ARCHIVE (CAM 04)")
    place("BP_NightPanel", "Panel_Break", (10, -550, 140), 0, panel_name="BREAK ROOM (CAM 05)")
    place("BP_NightPanel", "Panel_Server", (2690, -150, 140), 180, panel_name="SERVER ROOM (CAM 07)")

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
stains()
gameplay()
finish(NAME)
