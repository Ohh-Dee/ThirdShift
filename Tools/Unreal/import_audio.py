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
DISTANCES = {"SA_TS_Near": (80, 450), "SA_TS_Room": (250, 1400), "SA_TS_Far": (600, 4000), "SA_TS_Place": (6000, 3000)}  # Place: everywhere inside a lost place.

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
    "ItKnows": (0.9, None),
    "Flashlight": (0.35, "SA_TS_Near"),
    "AmmoPickup": (0.6, "SA_TS_Room"),
    "LeavePlace": (0.8, None),
    "Wind_Loop": (0.5, "SA_TS_Place"),
    "Drone_Loop": (0.45, "SA_TS_Place"),
}

for name, (inner, falloff) in DISTANCES.items():
    asset = ts.create(DEST + "/" + name, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    settings = asset.get_editor_property("attenuation")
    ts.set_all(settings, attenuation_shape_extents=unreal.Vector(inner, 0, 0), falloff_distance=float(falloff))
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
unreal.log("AUDIO OK: %d sounds" % len(SOUNDS))
