"""Build the fifteen versions of the shift room (ten more since 9.13, the parlour since 10.12), and a small level for each one to look at it.

Every version is a complete room of 800 x 800 with its own floor, ceiling, walls and lights. The pivot is the middle
of the floor. The way out is in another place each time, always under a red light:

                 Forest   Plant
                +--x------x--+        x = door
         Normal x            x Wrong office
                |            |
                +---panel----+        the panel belongs to the level, not to the room

While the player repairs the panel they look at the south wall, so they cannot see the doors change.
Keep the floor in front of the panel empty in every version.
"""
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts
import ts_kit as kit
import ts_level as level

WEST, EAST, NORTH_LEFT, NORTH_RIGHT = "west", "east", "north left", "north right"
LAMP, BROKEN_LAMP = "BP_NightCeilingLight", "BP_NightCeilingLight_Broken"


class Room:
    def __init__(self, name, way_out, swap=None, lamp=LAMP):
        """swap: surfaces to replace in floor, ceiling and walls, such as {"Floor": "Soil"}."""
        self.name, self.way_out, self.count, self.swap = name, way_out, 0, swap or {}
        self.bp, _ = ts.blueprint("BP_NightVariant_" + name, unreal.RoomVariant)
        ts.clear_components(self.bp)
        rng = random.Random(name)

        for x in (-300, -100, 100, 300):
            for y in (-300, -100, 100, 300):
                if self.swap.get("Floor") == "Ceiling":
                    mesh, spot, yaw = kit.ceiling(x, y, rng, upside_down=True)
                    self.add(mesh, (*spot, 0), yaw, roll=180)
                else:
                    self.add("SM_Floor_200", (x, y, 0), swap=self.swap)
                if "Ceiling" in self.swap:
                    self.add("SM_Ceiling_200", (x, y, kit.HEIGHT), swap=self.swap)
                else:
                    mesh, spot, yaw = kit.ceiling(x, y, rng)
                    self.add(mesh, (*spot, kit.HEIGHT), yaw)
        north = {NORTH_LEFT: [-200], NORTH_RIGHT: [200]}.get(way_out, [])
        walls = kit.wall(-400, -400, 400, -400) + kit.wall(-400, 400, 400, 400, doors=north) \
            + kit.wall(-400, -400, -400, 400, doors=[0] if way_out == WEST else []) \
            + kit.wall(400, -400, 400, 400, doors=[0] if way_out == EAST else [])
        for mesh, spot, yaw in walls:
            self.add(mesh, spot, yaw, swap=self.swap)

        # A lid. In a lost place this room stands on its own, and light would shine out between the ceiling tiles.
        ts.add_box(self.bp, "Lid", (0, 0, kit.HEIGHT + 14), (822, 822, 8), override_materials=[ts.load(ts.GENERATED + "/Materials/MI_TS_Concrete")])
        for i, (x, y, sx, sy) in enumerate(((406, 0, 10, 822), (-406, 0, 10, 822), (0, 406, 822, 10), (0, -406, 822, 10))):
            ts.add_box(self.bp, "LidEdge_%d" % i, (x, y, kit.HEIGHT + 7), (sx, sy, 16), override_materials=[ts.load(ts.GENERATED + "/Materials/MI_TS_Concrete")])

        x, y, yaw = self.door()
        self.actor("BP_NightExitSign", (x * 0.975, y * 0.975 if yaw == -90 else y, 240), yaw=yaw)
        if lamp:
            self.actor(lamp, (0, 0, kit.HEIGHT))

    def door(self):
        """Where the way out is, and the direction into the room."""
        return {WEST: (-400, 0, 0), EAST: (400, 0, 180), NORTH_LEFT: (-200, 400, -90), NORTH_RIGHT: (200, 400, -90)}[self.way_out]

    def add(self, mesh, spot, yaw=0, roll=0, swap=None, **properties):
        self.count += 1
        path = mesh if mesh.startswith("/") else kit.MESHES + mesh
        if "Drop_Ceiling" in path:
            properties.setdefault("cast_shadow", False)   # 10.10: see piece() in ts_level.py.
        asset = ts.load(path)
        if swap:
            slots = [str(m.get_editor_property("material_slot_name")) for m in asset.get_editor_property("static_materials")]
            if set(slots) & set(swap):
                properties["override_materials"] = [
                    ts.load(ts.GENERATED + "/Materials/MI_TS_" + swap[s]) if s in swap else None for s in slots]
        ts.add_mesh(self.bp, "%s_%d" % (mesh.split("/")[-1][3:], self.count), path, spot, yaw, roll, **properties)

    def actor(self, blueprint, spot, yaw=0, roll=0):
        """Put a whole other Blueprint in the room, such as a lamp."""
        self.count += 1
        ts.add_component(self.bp, unreal.ChildActorComponent, "%s_%d" % (blueprint[9:], self.count), spot, (roll, 0, yaw),
                         child_actor_class=ts.load(level.BLUEPRINTS + blueprint).generated_class())

    def glow(self, spot, color, intensity, radius=700.0):
        self.count += 1
        ts.add_component(self.bp, unreal.PointLightComponent, "Glow_%d" % self.count, spot, intensity=float(intensity),
                         attenuation_radius=radius, light_color=unreal.Color(r=color[0], g=color[1], b=color[2]))

    def office(self, upside_down=False):
        """The furniture. The wrong office has exactly the same, or nobody would notice what is wrong."""
        def put(mesh, x, y, z, yaw, **properties):
            if upside_down:
                self.add(mesh, (x, y, kit.HEIGHT - z), yaw, roll=180, **properties)
            else:
                self.add(mesh, (x, y, z), yaw, **properties)
        put("SM_OfficeDesk", 220, 220, 0, -90)
        put("SM_CRTMonitor", 235, 225, 75, -100)
        if not upside_down:
            put("SM_Keyboard", 225, 196, 75, -88, collision="NoCollision")
        put("SM_OfficeChair", 200, 135, 0, 70)
        put("SM_FilingCabinet", -300, 355, 0, -90)
        put("SM_FilingCabinet", -250, 355, 0, -90)
        put("SM_WaterCooler", -355, 250, 0, 0)

    def finish(self):
        ts.finish(self.bp)
        return self


def normal():
    room = Room("Normal", WEST)
    room.office()
    return room.finish()


def wrong_office():
    """The same office upside down: carpet above, ceiling tiles and the lamp below."""
    room = Room("Wrong", EAST, swap={"Floor": "Ceiling", "Ceiling": "Floor"}, lamp=None)
    room.office(upside_down=True)
    room.actor(LAMP, (0, 60, 1), roll=180)
    return room.finish()


def forest():
    """Dead trees stand in the office and grow through the ceiling. One desk is left."""
    room = Room("Forest", NORTH_LEFT, swap={"Floor": "Soil"}, lamp=BROKEN_LAMP)
    trees = [(-290, -170, 10), (-70, 90, 200), (170, -90, 75), (320, 250, 140), (70, 310, 300), (310, -300, 30),
             (-330, 120, 250), (20, 190, 110), (-300, -330, 160)]
    for i, (x, y, yaw) in enumerate(trees):
        room.add("SM_DeadTree_A" if i % 2 else "SM_DeadTree_B", (x, y, 0), yaw)
    room.add("SM_Stump", (-150, -90, 0), 40)
    room.add("SM_Stump", (310, 60, 0), 100)
    room.add("SM_OfficeDesk", (210, 210, -6), -78, roll=4)
    room.add("SM_CRTMonitor", (222, 212, 69), -95, roll=4)
    room.glow((-120, -20, 230), (120, 165, 255), 900)
    room.glow((230, 90, 230), (120, 165, 255), 600)
    return room.finish()


def plant_room():
    """The machines under the building: tanks, pipes, valves and steam."""
    room = Room("Plant", NORTH_RIGHT, swap={"Floor": "Concrete", "Ceiling": "Concrete", "Wall": "Concrete", "WallLower": "Concrete"})
    room.add("SM_Tank", (-310, 300, 0), -40)
    room.add("SM_Tank", (-310, 140, 0), 0)
    room.add("SM_Tank", (310, -160, 0), 180)
    for y in (-300, -100, 100, 300):          # Under the ceiling, along the west and east walls.
        room.add("SM_Pipe_200", (-365, y, 272))
        room.add("SM_Pipe_200", (-335, y, 285))
        room.add("SM_Pipe_200", (365, y, 272))
    for x in (-300, -100, 100, 300):          # Across the room.
        room.add("SM_Pipe_200", (x, -60, 284), 90)
        room.add("SM_Pipe_200", (x, 330, 284), 90)
    room.add("SM_ValvePipe", (-372, -120, 0), 0)
    room.add("SM_ValvePipe", (-372, -200, 0), 0)
    room.add("SM_ValvePipe", (372, 80, 0), 180)
    room.add("SM_ValvePipe", (-60, 372, 0), -90)
    for x, y in ((-230, 220), (320, -40), (-335, -160), (-60, 330)):
        room.add("SM_Steam", (x, y, 0), x, collision="NoCollision", cast_shadow=False)
    room.glow((-230, 220, 60), (255, 150, 60), 350, 350.0)
    room.glow((300, -60, 60), (255, 150, 60), 350, 350.0)
    return room.finish()


# --- 9.13: ten more versions. Same rules: nothing in front of the panel (south wall, middle), the way out kept clear. ---
FACTORY = "/Game/OvergrownFactoryENV/Meshes/Props/"     # Fab pack, not on GitHub. We only point to it.


def archive():
    """Rows of archive shelves full of boxes, and boxes that fell off."""
    room = Room("Archive", WEST, lamp=BROKEN_LAMP)
    for x, y, yaw in ((80, 190, 0), (260, 190, 0), (260, -140, 0), (-180, 335, 90), (330, 335, 90)):
        room.add("SM_ArchiveShelf", (x, y, 0), yaw)
    for x, y, yaw in ((-260, -300, 20), (-330, -250, 75), (-300, 220, 40), (150, 40, 10)):
        room.add(FACTORY + "SM_CardBox_01", (x, y, 18), yaw)   # Its pivot is in its middle.
    room.add(FACTORY + "SM_CardBox_01", (-120, 120, 18), 30)      # Fell off and stayed closed. (Its pivot is in its middle.)
    room.add(FACTORY + "SM_WoodCrate_02", (170, -40, 0), 80)
    room.glow((170, 60, 220), (255, 214, 150), 250, 500.0)
    return room.finish()


def break_room():
    """The break room: two humming snack machines, the water cooler, a long table with chairs pushed back."""
    room = Room("Break", EAST)
    room.add("SM_VendingMachine", (-270, 348, 0), -90)
    room.add("SM_VendingMachine_B", (-160, 348, 0), -90)
    room.add("SM_WaterCooler", (-40, 362, 0), -90)
    room.add("SM_MeetingTable", (-170, 20, 0), 0)
    for x, y, yaw in ((-270, -60, 10), (-270, 100, -20), (-60, -40, 170), (-40, 120, 200)):
        room.add("SM_OfficeChair", (x, y, 0), yaw)
    room.add("SM_Mug", (-160, 40, 76), 30, collision="NoCollision")
    room.add("SM_Mug", (-190, -60, 76), 140, collision="NoCollision")
    room.add("SM_TrashBin", (320, 340, 0), 0)
    room.glow((-210, 280, 140), (150, 200, 255), 300, 450.0)
    return room.finish()


def server_closet():
    """Two rows of server racks, blinking, with cables along the ceiling. Cold air from the AC."""
    room = Room("Servers", NORTH_LEFT, swap={"Floor": "Concrete"})
    for i, x in enumerate(range(0, 330, 64)):
        room.add("SM_ServerRack" + ("", "_B", "_C")[i % 3], (x, 170, 0), 90)
        room.add("SM_ServerRack" + ("_C", "", "_B")[i % 3], (x + 30, -110, 0), -90)
    for x in (-300, -100, 100, 300):
        room.add("SM_CableTray_200", (x, 30, kit.HEIGHT - 10), 90)
    room.add(FACTORY + "SM_AC_Unit_A_01", (-350, -250, 0), 0)
    room.glow((160, 30, 200), (90, 160, 255), 400, 600.0)
    return room.finish()


def flooded():
    """Black water over the whole floor. Chairs lie in it, the desk leans."""
    room = Room("Flooded", WEST, swap={"Floor": "Concrete"}, lamp=BROKEN_LAMP)
    # 10.8: real water from the landscape pack, 12 cm deep over the concrete. Our own dark water when the pack is missing.
    water = "/Game/Advanced_Auto_Material/Material_Water/MI_Adv_MM_Water_Single_Layer_Island"
    ts.add_component(room.bp, unreal.StaticMeshComponent, "WaterSurface", (0, 0, 12), scale=(8.1, 8.1, 1), collision="NoCollision",
                     static_mesh=ts.load("/Engine/BasicShapes/Plane"),
                     override_materials=[ts.load(water if ts.assets.does_asset_exist(water) else ts.GENERATED + "/Materials/MI_TS_Water")])
    room.add("SM_OfficeDesk", (220, 220, -10), -90, roll=6)
    room.add("SM_CRTMonitor", (235, 225, 62), -100, roll=8)
    room.add("SM_OfficeChair", (60, 120, -20), 30, roll=80)
    room.add("SM_OfficeChair", (-220, 250, -10), 140, roll=-70)
    room.add("SM_FilingCabinet", (320, -120, -15), 0, roll=12)
    room.add(FACTORY + "SM_DirtyPlasticWater_02", (-300, -280, 0), 40)
    room.glow((0, 100, 40), (60, 200, 190), 250, 600.0)
    return room.finish()


def snowed_in():
    """Snow came in through the ceiling. Drifts against the walls, an office buried up to the desk."""
    room = Room("Snowed", EAST, swap={"Floor": "Snow"}, lamp=BROKEN_LAMP)
    room.add("SM_SnowDrift_A", (-280, 150, 0), 10)
    room.add("SM_SnowDrift_B", (240, 310, 0), 80)
    room.add("SM_SnowDrift_B", (-300, -260, 0), 30)
    room.add("SM_OfficeDesk", (60, 230, 0), -90)
    room.add("SM_CRTMonitor", (75, 235, 75), -100)
    room.add("SM_Rock_A", (300, -200, 0), 50)
    room.add("SM_SnowfallRoom", (0, 0, 0), 0, collision="NoCollision", cast_shadow=False)
    room.glow((0, 60, 250), (170, 200, 255), 500, 700.0)
    return room.finish()


def meeting():
    """A meeting that never ended: the chairs still stand around the table, a phone in the middle."""
    room = Room("Meeting", NORTH_RIGHT)
    room.add("SM_MeetingTable", (-40, 110, 0), 90)
    for x in (-160, -40, 80):
        room.add("SM_OfficeChair", (x, 30, 0), 90)
        room.add("SM_OfficeChair", (x, 190, 0), -90)
    room.add("SM_DeskPhone", (-40, 110, 76), 0)
    room.add("SM_Note", (40, 100, 76.5), 20, collision="NoCollision")
    room.add("SM_WallClock", (-200, 392, 220), -90)
    room.add("SM_FilingCabinet", (-350, -300, 0), 0)
    return room.finish()


def storage():
    """A store room: steel shelves, crates, barrels, and a trolley left in the middle."""
    room = Room("Storage", WEST, swap={"Floor": "Concrete"})
    room.add("SM_ArchiveShelf", (330, 160, 0), 0)          # The pack's warehouse shelves are too big for this room.
    room.add("SM_ArchiveShelf", (330, -90, 0), 0)
    for x, y, yaw, mesh in ((-250, 300, 10, "SM_WoodenCrate_01"), (-150, 320, 40, "SM_Plastic_Crate02"), (100, 330, 0, "SM_Barrel_02"),
                            (160, 330, 70, "SM_Barrel_02"), (-300, -250, 20, "SM_Plastic_Crate03"), (-240, -300, 70, "SM_CardBox_01")):
        room.add(FACTORY + mesh, (x, y, 0), yaw)
    room.add(FACTORY + "SM_TrolleyCart_01", (40, 60, 0), 25)
    return room.finish()


def earthquake():
    """The same office, after something shook it: desk turned over, cabinets fallen, the monitor smashed on the floor."""
    room = Room("Shaken", EAST, lamp=BROKEN_LAMP)
    room.add("SM_OfficeDesk", (180, 230, 0), -60, roll=180)
    room.add("SM_CRTMonitor_Broken", (60, 160, 12), 30, roll=-80)
    room.add("SM_OfficeChair", (-60, 220, 0), 30, roll=90)
    room.add("SM_FilingCabinet", (-260, 320, 25), -90, roll=-88)
    room.add("SM_FilingCabinet", (-300, 120, 0), -70)
    room.add("SM_WaterCooler", (-330, -200, 16), 20, roll=88)
    room.add("SM_Keyboard", (-120, 40, 1), 70, collision="NoCollision")
    return room.finish()


def blackout():
    """No ceiling light: one lantern on a desk, and the red of the exit sign."""
    room = Room("Blackout", NORTH_LEFT, lamp=None)
    room.add("SM_OfficeDesk", (220, 200, 0), -90)
    room.add("SM_Lantern", (230, 150, 75), 0)
    room.add("SM_OfficeChair", (180, 100, 0), 60)
    room.add("SM_FilingCabinet", (340, -200, 0), 180)
    room.add("SM_SecurityCamera", (380, 380, 270), -135)
    room.glow((230, 150, 100), (255, 170, 80), 120, 450.0)
    return room.finish()


def overgrown():
    """Soil instead of carpet, ferns everywhere, a fallen trunk through the middle of the room."""
    room = Room("Overgrown", NORTH_RIGHT, swap={"Floor": "Soil"}, lamp=BROKEN_LAMP)
    room.add("SM_FallenTrunk", (-120, 120, 0), 70)
    rng = random.Random(13)
    for i in range(14):
        x, y = rng.uniform(-350, 350), rng.uniform(-150, 350)
        if abs(x - 200) < 110 and y > 250:
            continue                                            # The way out stays clear.
        room.add("SM_Fern_A" if i % 2 else "SM_Fern_B", (x, y, 0), rng.uniform(0, 360), collision="NoCollision")
    room.add("SM_Stump", (300, -250, 0), 20)
    room.add("SM_OfficeDesk", (-280, -250, -4), 0, roll=3)
    room.glow((0, 100, 240), (140, 200, 120), 300, 600.0)
    return room.finish()


def show_level(room, title):
    """The room alone, with a closed door in the way out so you cannot fall into nothing."""
    name = "L_Night_Room_" + title
    level.open_level(name)
    level.place("BP_NightVariant_" + room.name, "Room")
    x, y, yaw = room.door()
    level.piece("Door", "SM_Door", (x, y, 0), yaw)
    level.place("BP_NightPanel", "Panel", (0, -390, 140), 90)
    level.place(unreal.PlayerStart, "PlayerStart", (0, -180, 92), 90)
    level.darkness()
    level.nav_bounds((0, 0, 150), (900, 900, 400))
    level.finish(name)


BUCKET = "/Game/UnrealBucket/Library/"     # Fab pack (UnrealBucket), not on GitHub. We only point to it.


def parlour():
    """10.12: a Victorian parlour where an office should be. Wooden floor, a grandfather clock, a piano nobody plays,
    a sofa and presents nobody opened. Warm lamp light, which is the worst part."""
    room = Room("Parlour", NORTH_LEFT, swap={"Floor": "WoodDark"}, lamp=BROKEN_LAMP)
    various, archviz = BUCKET + "Various/", BUCKET + "ArchViz/"
    room.add(various + "GrandfatherClock/SM_GrandfatherClock_Body", (360, 280, 0), 180)
    room.add(various + "Piano/SM_Piano_A", (170, 360, 0), 180)
    room.add(archviz + "VictorianSofa/SM_VictorianSofa", (-350, -20, 0), 90)
    room.add(archviz + "Armchair/SM_ArmChair", (-120, -230, 0), -130)
    room.add(archviz + "Nightstand_01/SM_Nightstand_01", (-345, 300, 0), 90)
    room.add(archviz + "AntiqueVase/SM_AntiqueVase", (-345, 300, 70), 20)
    room.add(archviz + "OrnateMirror/SM_OrnateMirror", (395, -120, 170), 90)
    room.add(various + "Phonograph/SM_Phonograph", (80, 120, 0), 210)
    room.add(various + "VintageGlobe/SM_VintageGlobe", (290, -250, 0), 30)
    for i, (x, y, yaw) in enumerate(((-60, 210, 10), (-10, 250, 70), (-90, 260, 140), (-40, 225, 30), (30, 190, 300))):
        room.add(various + "Presents/SM_Present_" + "ABCDE"[i], (x, y, 16 if i == 3 else 0), yaw)
    room.glow((-200, 100, 170), (255, 170, 90), 400, 600.0)
    room.glow((250, 250, 200), (255, 150, 70), 250, 400.0)
    return room.finish()


rooms = [(normal(), "Normal"), (wrong_office(), "WrongOffice"), (forest(), "Forest"), (plant_room(), "PlantRoom"),
         (archive(), "Archive"), (break_room(), "BreakRoom"), (server_closet(), "Servers"), (flooded(), "Flooded"), (snowed_in(), "Snowed"),
         (meeting(), "Meeting"), (storage(), "Storage"), (earthquake(), "Shaken"), (blackout(), "Blackout"), (overgrown(), "Overgrown"),
         (parlour(), "Parlour")]
for made, title in rooms:
    show_level(made, title)
unreal.log("ROOMS OK")
