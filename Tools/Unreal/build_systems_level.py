"""Build L_Night_Systems: a small level that uses every system, made of our room kit.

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
import ts_kit as kit

LEVEL = "/Game/ThirdShift/Maps/L_Night_Systems"
BLUEPRINTS = ts.GENERATED + "/Blueprints/"
HEIGHT = kit.HEIGHT

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def variant(name, west_door, north_door, extras):
    """A version of the shift room. Its pivot is the middle of the floor; the room is 800 x 800."""
    bp, _ = ts.blueprint(name, unreal.RoomVariant)
    ts.clear_components(bp)
    pieces = kit.wall(-400, -400, -400, 400, doors=[0], blocked=not west_door) + \
        kit.wall(-400, 400, 400, 400, doors=[0] if north_door else [])
    for i, (mesh, spot, yaw) in enumerate(pieces):
        ts.add_mesh(bp, "Wall%d" % i, kit.MESHES + mesh, spot, yaw)
    extras(bp)
    ts.finish(bp)
    return bp


def normal_room(bp):
    """A boring office. The wrong room must be recognisable as this one."""
    ts.add_mesh(bp, "Desk", kit.MESHES + "SM_OfficeDesk", (120, -250, 0), 90)
    ts.add_mesh(bp, "Monitor", kit.MESHES + "SM_CRTMonitor", (105, -255, 75), 80)
    ts.add_mesh(bp, "Keyboard", kit.MESHES + "SM_Keyboard", (115, -226, 75), 92, collision="NoCollision")
    ts.add_mesh(bp, "Chair", kit.MESHES + "SM_OfficeChair", (100, -165, 0), -70)
    ts.add_mesh(bp, "Cabinet1", kit.MESHES + "SM_FilingCabinet", (-300, 355, 0), -90)
    ts.add_mesh(bp, "Cabinet2", kit.MESHES + "SM_FilingCabinet", (-250, 355, 0), -90)
    ts.add_mesh(bp, "Cooler", kit.MESHES + "SM_WaterCooler", (340, 350, 0), 180)


def wrong_room(bp):
    """The same furniture, hanging from the ceiling. The way out has moved: follow the red light."""
    top = HEIGHT
    ts.add_mesh(bp, "Desk", kit.MESHES + "SM_OfficeDesk", (120, -250, top), 90, roll=180)
    ts.add_mesh(bp, "Monitor", kit.MESHES + "SM_CRTMonitor", (105, -255, top - 75), 80, roll=180)
    ts.add_mesh(bp, "Chair", kit.MESHES + "SM_OfficeChair", (100, -165, top), -70, roll=180)
    ts.add_mesh(bp, "Cabinet1", kit.MESHES + "SM_FilingCabinet", (-300, 355, top), -90, roll=180)
    ts.add_mesh(bp, "Cabinet2", kit.MESHES + "SM_FilingCabinet", (-250, 355, top), -90, roll=180)
    ts.add_mesh(bp, "Cooler", kit.MESHES + "SM_WaterCooler", (340, 350, top), 180, roll=180)
    ts.add_mesh(bp, "ExitSign", kit.MESHES + "SM_ExitLight", (0, 390, 240), -90, collision="NoCollision")
    ts.add_component(bp, unreal.PointLightComponent, "ExitLight", (0, 345, 235), intensity=2500.0,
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


def piece(label, mesh, location, yaw=0, folder="Walls"):
    actor = place(unreal.StaticMeshActor, label, location, yaw)
    actor.static_mesh_component.set_static_mesh(ts.load(kit.MESHES + mesh))
    actor.set_folder_path(folder)
    return actor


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


def main():
    variant("BP_NightVariant_Normal", True, False, normal_room)
    variant("BP_NightVariant_Wrong", False, True, wrong_room)
    open_level()

    for x in range(100, 2400, 200):
        for y in range(100, 1600, 200):
            piece("Floor_%d_%d" % (x, y), "SM_Floor_200", (x, y, 0), folder="Floor")
            piece("Ceiling_%d_%d" % (x, y), "SM_Ceiling_200", (x, y, HEIGHT), folder="Ceiling")
    walls = [
        (0, 0, 0, 1200), (0, 0, 1600, 0), (1600, 0, 1600, 400),                # hub: left, back, right
        (0, 1200, 1000, 1200), (1200, 1200, 1600, 1200),                       # hub: front, with a way to the corridor
        (1600, 400, 2400, 400), (2400, 400, 2400, 1500),                       # shift room: back and right
        (800, 1200, 800, 1500), (800, 1500, 2400, 1500),                       # corridor
    ]
    count = 0
    for line in walls:
        for mesh, spot, yaw in kit.wall(*line):
            piece("Wall_%d" % count, mesh, spot, yaw)
            count += 1

    piece("Desk_A", "SM_OfficeDesk", (900, 250, 0), 180, "Props")
    piece("Desk_A_Monitor", "SM_CRTMonitor", (905, 235, 75), 170, "Props")
    piece("Desk_A_Chair", "SM_OfficeChair", (810, 260, 0), 20, "Props")
    piece("Desk_B", "SM_OfficeDesk", (900, 950, 0), 180, "Props")
    piece("Desk_B_Chair", "SM_OfficeChair", (800, 930, 0), -35, "Props")
    for i in range(3):
        piece("Cabinet_%d" % i, "SM_FilingCabinet", (1400 + i * 48, 42, 0), 90, "Props")
    piece("Cooler", "SM_WaterCooler", (1560, 330, 0), 180, "Props")
    piece("Clock", "SM_WallClock", (10, 300, 220), 0, "Props")
    piece("GuardChair", "SM_OfficeChair", (235, 300, 0), 180, "Props")

    darkness()
    lamps = [(350, 350), (350, 900), (950, 600), (1400, 350), (1400, 950), (2000, 800), (1000, 1350), (1700, 1350), (2250, 1350)]
    for i, (x, y) in enumerate(lamps):
        place("BP_NightCeilingLight", "Light_%d" % i, (x, y, HEIGHT), flickers=i in (3, 7)).set_folder_path("Lights")

    place(unreal.PlayerStart, "PlayerStart", (700, 600, 92), 0)
    place("BP_NightShiftManager", "ShiftManager", (100, 100, 100))

    cameras = [
        place("BP_NightCamera", "Camera_Hub", (14, 1120, 270), -35, camera_name="CAM 01 - OFFICE"),
        place("BP_NightCamera", "Camera_Corridor", (2388, 1350, 270), 180, camera_name="CAM 02 - CORRIDOR"),
    ]
    place("BP_NightDesk", "SecurityDesk", (120, 300, 0), 0, cameras=cameras)

    middle = (2000, 800, 0)
    variants = [place("BP_NightVariant_Normal", "Variant_Normal", middle), place("BP_NightVariant_Wrong", "Variant_Wrong", middle)]
    room = place("BP_NightShiftRoom", "ShiftRoom", middle, variants=variants)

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
