"""Import SourceArt/Audio/SFX_*.wav and set how far each sound carries. Safe to re-run."""
import glob
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
DEST = ts.GENERATED + "/Audio"

# Attenuation: (full volume up to this distance, silent after this much more), in cm.
DISTANCES = {"SA_TS_Near": (80, 450), "SA_TS_Room": (250, 1400), "SA_TS_Far": (600, 4000), "SA_TS_Place": (6000, 3000),
             "SA_TS_Breaker": (120, 2600), "SA_TS_Gun": (1500, 6000),
             "SA_TS_Office": (0, 450)}  # Office: a box over the whole open office (see below), fading out in the doorways.  # Place: everywhere inside a lost place.

# Sound: (volume, attenuation). None = heard everywhere at the same volume.
SOUNDS = {
    "FluorescentHum_Loop": (0.16, "SA_TS_Near"),
    "CameraSwitch": (0.45, None),
    "PowerDown": (0.9, None),
    "PanelAlarm": (0.5, "SA_TS_Far"),      # Must be heard from the desk, or nobody knows where to go.
    "RepairBeep": (0.35, "SA_TS_Room"),
    "RepairDone": (0.5, "SA_TS_Room"),
    "MorningChime": (0.8, None),
    "RoomShift": (1.0, "SA_TS_Far"),
    "DoorThud": (0.9, "SA_TS_Far"),
    "SafeDoor": (0.8, "SA_TS_Room"),
    "SafeDoorOpen": (0.8, "SA_TS_Room"),
    "SafeDoorClose": (0.7, "SA_TS_Room"),
    "SafeDoorSlam": (1.0, "SA_TS_Far"),
    "GlassShatter": (0.9, "SA_TS_Far"),
    "SMGShot": (0.9, "SA_TS_Gun"),
    "ScreenBurst": (0.8, "SA_TS_Room"),       # Heard through the building.
    "ItKnows": (0.9, None),
    "Flashlight": (0.35, "SA_TS_Near"),
    "AmmoPickup": (0.6, "SA_TS_Room"),
    "LeavePlace": (0.8, None),
    "Wind_Loop": (0.5, "SA_TS_Place"),
    "Drone_Loop": (0.45, "SA_TS_Place"),
    "Rain_Loop": (0.5, "SA_TS_Place"),
    "Thunder": (1.0, None),
    "SnowWind_Loop": (0.5, "SA_TS_Place"),
    "ElectricBuzz_Loop": (0.85, "SA_TS_Breaker"),   # Finds the broken breaker by ear: louder and clearer as you get closer.
    "PistolShot": (1.0, "SA_TS_Gun"),
    "ShotgunShot": (1.0, "SA_TS_Gun"),
    "Breathing_Loop": (0.5, "SA_TS_Near"),
    "Jump": (0.45, "SA_TS_Near"),
    "Land": (0.55, "SA_TS_Near"),
    # Footsteps: full volume here, because AGuardCharacter::StepVolume sets how loud each step is.
    **{"Step_%s_%d" % (kind, i): (1.0, "SA_TS_Near") for kind in ("Hard", "Soft") for i in range(1, 5)},
    **{"Hurt_%d" % i: (0.6, "SA_TS_Near") for i in range(1, 4)},
    "JumpScare": (1.0, None),
    "Flatline": (0.5, None),
    "Zombie_Moan_1": (0.7, "SA_TS_Room"),
    "Zombie_Moan_2": (0.7, "SA_TS_Room"),
    "Zombie_Moan_3": (0.7, "SA_TS_Room"),
    "Zombie_Alert_1": (0.9, "SA_TS_Room"),
    "Zombie_Alert_2": (0.9, "SA_TS_Room"),
    "Zombie_Attack_1": (0.9, "SA_TS_Room"),
    "Zombie_Attack_2": (0.9, "SA_TS_Room"),
    "Zombie_Hurt_1": (0.8, "SA_TS_Room"),
    "Zombie_Hurt_2": (0.8, "SA_TS_Room"),
    "Zombie_Death": (0.9, "SA_TS_Room"),
    "Boss_Roar": (1.0, "SA_TS_Far"),
    "Boss_Daze": (0.9, "SA_TS_Room"),
    "PenClick": (1.0, "SA_TS_Far"),      # You must hear him coming from the next room.
    "ClipboardDown": (0.9, "SA_TS_Far"),
    # Oscar's sounds (Phase 11, see SourceArt/ThirdParty/Freesound/LICENSE.txt).
    "BassBoom": (1.0, None),              # The supervisor is here. Heard everywhere.
    "Heartbeat_Loop": (0.8, None),        # His own heart: in your head.
    "HeavyBreath_Loop": (0.7, "SA_TS_Near"),
    "PenClickReal": (1.0, "SA_TS_Far"),
}

# Oscar's sounds whose licence we do not know yet: git-ignored, in Content/ThirdShiftPrivate. Skipped when missing,
# then the Blueprints keep the game's own sounds (see sound() in build_blueprints.py).
PRIVATE_DEST = "/Game/ThirdShiftPrivate/Audio"
PRIVATE_SOUNDS = {
    "OscarPistolShot": (1.0, "SA_TS_Gun"),
    "OscarShotgunShot": (1.0, "SA_TS_Gun"),
    "Office_Loop": (0.35, "SA_TS_Office"),
}

for name, (inner, falloff) in DISTANCES.items():
    asset = ts.create(DEST + "/" + name, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    settings = asset.get_editor_property("attenuation")
    ts.set_all(settings, attenuation_shape_extents=unreal.Vector(inner, 0, 0), falloff_distance=float(falloff))
    if name == "SA_TS_Breaker":
        # Behind a wall it sounds dull. So you also hear whether you are in the right room.
        ts.set_all(settings, distance_algorithm=unreal.AttenuationDistanceModel.NATURAL_SOUND, d_b_attenuation_at_max=-38.0,
                   enable_occlusion=True, occlusion_low_pass_filter_frequency=1400.0, occlusion_volume_attenuation=0.55, occlusion_interpolation_time=0.3)
    if name == "SA_TS_Office":
        # Same loudness everywhere in the hub, and it does not move from ear to ear when you turn: it is the room itself.
        ts.set_all(settings, attenuation_shape=unreal.AttenuationShape.BOX, attenuation_shape_extents=unreal.Vector(800, 600, 250),
                   spatialize=False)
    asset.set_editor_property("attenuation", settings)
    ts.save(asset)

files = {os.path.basename(p)[4:-4]: p for p in glob.glob(os.path.join(PROJECT, "SourceArt", "Audio", "SFX_*.wav"))}
if set(files) != set(SOUNDS):
    ts.fail("sound files and the SOUNDS list differ: %s" % sorted(set(files) ^ set(SOUNDS)))

tasks = []
for name, path in files.items():
    task = unreal.AssetImportTask()
    ts.set_all(task, filename=path, destination_path=DEST, destination_name="SFX_" + name,
               automated=True, replace_existing=True, save=False)
    tasks.append(task)
ts.tools.import_asset_tasks(tasks)

for name, (volume, distance) in SOUNDS.items():
    sound = ts.load(DEST + "/SFX_" + name)
    ts.set_all(sound, volume=volume, looping=name.endswith("_Loop"),
               attenuation_settings=ts.load(DEST + "/" + distance) if distance else None)
    if sound.get_editor_property("duration") <= 0:
        ts.fail("%s has no length" % name)
    ts.save(sound)
private = {os.path.basename(p)[4:-4]: p for p in glob.glob(os.path.join(PROJECT, "SourceArt", "Private", "Audio", "SFX_*.wav"))}
tasks = []
for name, path in private.items():
    if name in PRIVATE_SOUNDS:
        task = unreal.AssetImportTask()
        ts.set_all(task, filename=path, destination_path=PRIVATE_DEST, destination_name="SFX_" + name,
                   automated=True, replace_existing=True, save=False)
        tasks.append(task)
ts.tools.import_asset_tasks(tasks)
for name, (volume, distance) in PRIVATE_SOUNDS.items():
    if name in private:
        sound = ts.load(PRIVATE_DEST + "/SFX_" + name)
        ts.set_all(sound, volume=volume, looping=name.endswith("_Loop"), attenuation_settings=ts.load(DEST + "/" + distance))
        ts.save(sound)
unreal.log("AUDIO OK: %d sounds, %d private" % (len(SOUNDS), len(tasks)))
