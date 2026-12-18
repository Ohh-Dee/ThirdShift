"""Shared helpers to build levels."""
import unreal

import ts_common as ts
import ts_kit as kit

BLUEPRINTS = ts.GENERATED + "/Blueprints/"
MAPS = "/Game/ThirdShift/Maps/"

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def open_level(name):
    """Open one of our levels and empty it, or make it. Refuses every level that is not ours."""
    if not name.startswith("L_Night_"):
        ts.fail("these scripts only touch levels named L_Night_...")
    path = MAPS + name
    if ts.assets.does_asset_exist(path):
        if not levels.load_level(path):
            ts.fail("could not load " + path)
        # Lamps inside a room go away together with their room, so skip those.
        for actor in [a for a in actors.get_all_level_actors() if not a.get_parent_actor()]:
            if not isinstance(actor, (unreal.WorldSettings, unreal.WorldDataLayers)) and type(actor) is not unreal.Brush:
                actors.destroy_actor(actor)
    elif not levels.new_level(path):
        ts.fail("could not create " + path)


def place(what, label, location=(0, 0, 0), yaw=0, folder=None, **properties):
    """Put a class or a generated Blueprint (by name) in the level."""
    actor_class = ts.load(BLUEPRINTS + what).generated_class() if isinstance(what, str) else what
    actor = actors.spawn_actor_from_class(actor_class, unreal.Vector(*location), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    if not actor:
        ts.fail("could not place " + label)
    actor.set_actor_label(label)
    ts.set_all(actor, **properties)
    if folder:
        actor.set_folder_path(folder)
    return actor


def piece(label, mesh, location, yaw=0, folder="Walls"):
    if mesh == "SM_WallWindow_200":
        # 9.9: the glass is its own actor now, so it can be shot to pieces. The wall keeps a hole for it.
        place("BP_NightWindowPane", label + "_Glass", location, yaw, folder)
        mesh = "SM_WallWindowFrame_200"
    actor = place(unreal.StaticMeshActor, label, location, yaw, folder)
    actor.static_mesh_component.set_static_mesh(ts.load(mesh if mesh.startswith("/") else kit.MESHES + mesh))
    if "Drop_Ceiling" in mesh:
        # 10.10: the pack's ceiling tiles are not Nanite, and every lamp hangs under them, so their shadow falls on nothing.
        # Casting it anyway filled the shadow map's job queue.
        actor.static_mesh_component.set_editor_property("cast_shadow", False)
    glass = actor.static_mesh_component.get_material_index("WindowGlass")
    if glass >= 0:
        actor.static_mesh_component.set_material(glass, ts.load("/Game/AdvancedGlassPack/Materials/" + ("01_Clean/_Examples/M_Glass_Scratched_01" if "Vending" in mesh else "02_Dirty/_Examples/M_Glass_Dirty_03")))
    return actor


def scatter(label, location, groups, folder):
    """Many copies in one actor. groups: (mesh path, [(x, y, z, yaw, size)], solid, shadow, distance from where it is not drawn).

    A sixth item is a material to use instead of the model's own.
    """
    actor = place(unreal.Scatter, label, location, folder=folder)
    for mesh, spots, solid, shadow, cull, *other in groups:
        places = [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw), scale=unreal.Vector(size, size, size))
                  for x, y, z, yaw, size in spots]
        # other: a material to use instead of the model's own, then True for "only its shadow" (see Scatter.h).
        actor.add_copies(ts.load(mesh), places, solid, shadow, float(cull), other[0] if other else None, len(other) > 1 and other[1])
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


def nav_bounds(center, size):
    """Enemies can walk inside this volume. A new volume is a 200 cm cube, so scale it up."""
    volume = place(unreal.NavMeshBoundsVolume, "NavMeshBounds", center)
    volume.set_actor_scale3d(unreal.Vector(*[s / 200.0 for s in size]))


def finish(name, game_mode="BP_NightGameMode"):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", ts.load(BLUEPRINTS + game_mode).generated_class())
    if not levels.save_current_level():
        ts.fail("could not save " + name)
    unreal.log("LEVEL OK: %s, %d actors" % (name, len(actors.get_all_level_actors())))
