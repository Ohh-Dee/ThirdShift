"""Build L_Night_Systems: a small level that uses every system, made of plain boxes.

Seen from above (numbers in cm, X to the right, Y down):

      0              1000 1200   1600     2000     2400
   0  +--------------------------+
      |  desk                    |
 400  |           hub            +------------------+
      |                          A    shift room    | panel
1200  +-------------+    +-------+--------B---------+
              800   |      corridor                 |
1500                +-------------------------------+

Normal room: door A is open and B is a wall. Wrong room: A is a wall and B is open with a red light.
Safe to re-run: it clears and rebuilds only this level and its own two room variants.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

LEVEL = "/Game/ThirdShift/Maps/L_Night_Systems"
BLUEPRINTS = ts.GENERATED + "/Blueprints/"
HEIGHT = 300
DOOR_WIDTH, DOOR_HEIGHT = 100, 210
THICK = 20

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def wall_boxes(x1, y1, x2, y2, door=None):
    """Boxes (center, size) for a straight wall. With a door position, leave a gap there."""
    along_x = y1 == y2
    start, end = (x1, x2) if along_x else (y1, y2)

    def box(a, b, bottom, top):
        middle, length = (a + b) / 2.0, b - a
        z, tall = (bottom + top) / 2.0, top - bottom
        if along_x:
            return (middle, y1, z), (length, THICK, tall)
        return (x1, middle, z), (THICK, length, tall)

    if door is None:
        return [box(start, end, 0, HEIGHT)]
    left, right = door - DOOR_WIDTH / 2.0, door + DOOR_WIDTH / 2.0
    return [box(start, left, 0, HEIGHT), box(right, end, 0, HEIGHT), box(left, right, DOOR_HEIGHT, HEIGHT)]


def variant(name, west_door, north_door, extras):
    """A version of the shift room. Its pivot is the middle of the floor; the room is 800 x 800."""
    bp, _ = ts.blueprint(name, unreal.RoomVariant)
    ts.clear_components(bp)
    boxes = wall_boxes(-400, -400, -400, 400, west_door) + wall_boxes(-400, 400, 400, 400, north_door)
    for i, (center, size) in enumerate(boxes):
        ts.add_box(bp, "Wall%d" % i, center, size)
    extras(bp)
    ts.finish(bp)
    return bp


def normal_room(bp):
    ts.add_box(bp, "Table", (150, -250, 37.5), (160, 70, 75))
    ts.add_box(bp, "Cabinet", (-330, 330, 65), (60, 45, 130))


def wrong_room(bp):
    ts.add_box(bp, "CeilingTable", (150, -250, HEIGHT - 37.5), (160, 70, 75))
    ts.add_box(bp, "CeilingCabinet", (-330, 330, HEIGHT - 65), (60, 45, 130))
    ts.add_component(bp, unreal.PointLightComponent, "ExitLight", (0, 360, 240), intensity=2500.0,
                     attenuation_radius=600.0, light_color=unreal.Color(r=255, g=20, b=10))


def open_level():
    if ts.assets.does_asset_exist(LEVEL):
        if not levels.load_level(LEVEL):
            ts.fail("could not load " + LEVEL)
        for actor in actors.get_all_level_actors():
            if not isinstance(actor, (unreal.WorldSettings, unreal.WorldDataLayers)) and type(actor) is not unreal.Brush:
                actors.destroy_actor(actor)
    elif not levels.new_level(LEVEL):
        ts.fail("could not create " + LEVEL)


def place(what, label, location=(0, 0, 0), yaw=0, **properties):
    """Put a class or a generated Blueprint (by name) in the level."""
    actor_class = ts.load(BLUEPRINTS + what).generated_class() if isinstance(what, str) else what
    actor = actors.spawn_actor_from_class(actor_class, unreal.Vector(*location), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    if not actor:
        ts.fail("could not place " + label)
    actor.set_actor_label(label)
    ts.set_all(actor, **properties)
    return actor


def box(label, center, size):
    actor = place(unreal.StaticMeshActor, label, center)
    actor.static_mesh_component.set_static_mesh(ts.load(ts.CUBE))
    actor.set_actor_scale3d(unreal.Vector(*[s / 100.0 for s in size]))
    actor.set_folder_path("Walls")


def darkness():
    """Keep the camera's exposure fixed. Normally it brightens dark rooms like an eye does, and nothing looks like night."""
    volume = place(unreal.PostProcessVolume, "NightLook")
    settings = volume.get_editor_property("settings")
    ts.set_all(
        settings,
        override_auto_exposure_min_brightness=True, auto_exposure_min_brightness=1.5,
        override_auto_exposure_max_brightness=True, auto_exposure_max_brightness=1.5,
        override_vignette_intensity=True, vignette_intensity=0.7,
        override_film_grain_intensity=True, film_grain_intensity=0.25,
    )
    ts.set_all(volume, settings=settings, unbound=True)


def light(label, location, intensity=130.0):
    actor = place(unreal.PointLight, label, location)
    ts.set_all(actor.point_light_component, intensity=intensity, attenuation_radius=1200.0,
               mobility=unreal.ComponentMobility.MOVABLE, light_color=unreal.Color(r=215, g=255, b=225))
    actor.tags = ["ShiftLight"]  # 4.1 turns these off in a blackout.
    actor.set_folder_path("Lights")


def main():
    variant("BP_NightVariant_Normal", 0, None, normal_room)
    variant("BP_NightVariant_Wrong", None, 0, wrong_room)
    open_level()

    box("Floor", (1200, 750, -10), (2460, 1560, 20))
    box("Ceiling", (1200, 750, HEIGHT + 10), (2460, 1560, 20))
    walls = [
        (0, 0, 0, 1200), (0, 0, 1600, 0), (1600, 0, 1600, 400),                # hub: left, back, right
        (0, 1200, 1000, 1200), (1200, 1200, 1600, 1200),                       # hub: front, with a way to the corridor
        (1600, 400, 2400, 400), (2400, 400, 2400, 1500),                       # shift room: back and right
        (800, 1200, 800, 1500), (800, 1500, 2400, 1500),                       # corridor
    ]
    for i, line in enumerate(walls):
        for j, (center, size) in enumerate(wall_boxes(*line)):
            box("Wall_%d_%d" % (i, j), center, size)

    darkness()
    for i, spot in enumerate([(400, 600, 270), (1200, 600, 270), (2000, 800, 270), (1200, 1350, 270), (2000, 1350, 270)]):
        light("Light_%d" % i, spot)

    place(unreal.PlayerStart, "PlayerStart", (700, 600, 92), 0)
    place(unreal.ShiftManager, "ShiftManager", (100, 100, 100))

    cameras = [
        place("BP_NightCamera", "Camera_Hub", (40, 1150, 270), -45, camera_name="CAM 01 - OFFICE"),
        place("BP_NightCamera", "Camera_Corridor", (2360, 1450, 270), 190, camera_name="CAM 02 - CORRIDOR"),
    ]
    place("BP_NightDesk", "SecurityDesk", (250, 300, 0), 0, cameras=cameras)

    middle = (2000, 800, 0)
    variants = [place("BP_NightVariant_Normal", "Variant_Normal", middle), place("BP_NightVariant_Wrong", "Variant_Wrong", middle)]
    room = place(unreal.ShiftRoom, "ShiftRoom", middle, variants=variants)

    place("BP_NightPanel", "Panel_Hub", (1200, 10, 140), 90)
    place("BP_NightPanel", "Panel_Corridor", (1500, 1490, 140), -90)
    # Opposite door A, so the player looks away from the door while it disappears.
    place("BP_NightPanel", "Panel_ShiftRoom", (2390, 800, 140), 180, shift_room_to_trigger=room)

    place(unreal.EnemySpawner, "Spawner_Corridor", (2250, 1350, 0), 180,
          enemy_class=ts.load(BLUEPRINTS + "BP_NightEnemy").generated_class())

    # Enemies can walk inside this volume. A new volume is a 200 cm cube, so scale it up.
    volume = place(unreal.NavMeshBoundsVolume, "NavMeshBounds", (1200, 750, 150))
    volume.set_actor_scale3d(unreal.Vector(13, 9, 3))

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property(
        "default_game_mode", ts.load(BLUEPRINTS + "BP_NightGameMode").generated_class())

    if not levels.save_current_level():
        ts.fail("could not save " + LEVEL)
    unreal.log("LEVEL OK: %d actors, nav bounds %s" % (len(actors.get_all_level_actors()), volume.get_actor_bounds(False)[1]))


main()
