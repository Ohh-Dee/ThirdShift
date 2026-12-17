"""Build the four versions of the shift room, and a small level for each one to look at it.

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


rooms = [(normal(), "Normal"), (wrong_office(), "WrongOffice"), (forest(), "Forest"), (plant_room(), "PlantRoom")]
for made, title in rooms:
    show_level(made, title)
unreal.log("ROOMS OK")
