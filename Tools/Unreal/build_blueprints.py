"""Make the Blueprint children of our C++ classes, with meshes, animation and input filled in.

They live in Content/ThirdShift/Generated/Blueprints. Running this again resets their defaults,
so Oscar should make his own child (or copy) before changing one by hand.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
MESHES = ts.GENERATED + "/Meshes/"
UNARMED = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"


def sound(name, private=None):
    """Our sound, or Oscar's private one (git-ignored, licence unknown) when it is on this PC."""
    if private and ts.assets.does_asset_exist("/Game/ThirdShiftPrivate/Audio/SFX_" + private):
        return ts.load("/Game/ThirdShiftPrivate/Audio/SFX_" + private)
    return ts.load(ts.GENERATED + "/Audio/SFX_" + name)


PEOPLE = ts.GENERATED + "/People/SKM_"      # Made by import_people.py, all on Manny's skeleton.


FACTORY = "/Game/OvergrownFactoryENV/Meshes/"           # Fab pack, not on GitHub. We only point to it.


def manny(character, animation=UNARMED, body=None):
    """Give a character a body (one of our people, or Manny) and an Animation Blueprint (Epic's basic walk by default)."""
    mesh = character.get_editor_property("mesh")
    ts.set_all(
        mesh,
        skeletal_mesh_asset=ts.load(PEOPLE + body if body else MANNY),
        override_materials=[],
        anim_class=ts.load(animation).generated_class(),
        relative_location=unreal.Vector(0, 0, -90),       # The capsule's center is 90 cm above the feet.
        relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90),  # Manny's mesh faces sideways.
    )


def weapon(name, mesh, body=None, body_offset=(0, 0, 0), **data):
    """mesh: a model with bones (Oscar's guns). body: a plain model of ours instead (the SMG), with its own sockets.
    body_offset: moves the plain model so its grip lies in the palm (measured with the screenshot command "weapon3")."""
    bp, cdo = ts.blueprint(name, unreal.Weapon)
    cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", ts.load(mesh) if mesh else None)
    cdo.get_editor_property("body").set_editor_property("static_mesh", ts.load(MESHES + body) if body else None)
    cdo.get_editor_property("body").set_editor_property("relative_location", unreal.Vector(*body_offset))
    values = cdo.get_editor_property("data")
    ts.set_all(
        values,
        muzzle_flash=ts.load("/Game/ThirdShift/FX/NS_MuzzleFlash"),
        impact_effect=ts.load("/Game/ThirdShift/FX/NS_BulletImpact"),
        flash_meshes=[ts.load(MESHES + "SM_MuzzleFlash_%d" % i) for i in range(1, 7)],
        **data
    )
    cdo.set_editor_property("data", values)
    ts.finish(bp)
    return bp.generated_class()


def holes(kind):
    return [ts.load(ts.GENERATED + "/Materials/MI_TS_BulletHole_%s_%s" % (kind, v)) for v in "AB"]


def weapons():
    """Everything here comes from Oscar's BP_Guard: models, numbers, sockets and animations."""
    anims = "/Game/ThirdShift/Animation/"
    return [
        # The pistol model is in Content/M1911, which is not on GitHub.
        weapon("BP_NightPistol", "/Game/M1911/Meshes/SkeletalMesh/Custom/SK_M1911_Fire",
               weapon_name="M1911", pose_index=0, flash_size=0.7, hole_size=7.0, hole_decals=holes("Pistol"), magazine_size=7, start_reserve=28, max_reserve=42,
               reload_time=2.0, loads_one_at_a_time=False, pellet_count=1, spread_degrees=0.0,
               damage_per_pellet=2.0, fire_delay=0.15, hand_socket="PistolSocket", holster_socket="HolsterSocket",
               fire_montage=ts.load("/Game/Characters/Mannequins/Anims/Pistol/MM_Pistol_Fire_Montage"),
               reload_montage=ts.load(anims + "AM_Pistol_Reload"),
               gun_fire_animation=ts.load("/Game/M1911/Meshes/SkeletalMesh/Custom/SK_M1911_Fire_Anim"),
               fire_sound=sound("PistolShot", "OscarPistolShot"),   # 11.4: Oscar's recording when it is on this PC.
               shell_class=ts.load("/Game/ThirdShift/Blueprints/BP_ShellCasing").generated_class()),
        weapon("BP_NightShotgun", "/Game/ThirdShift/Weapons/Shotgun/SK_Shotgun_Package/SK_Shotgun",
               weapon_name="Shotgun", pose_index=1, flash_size=1.4, hole_size=3.5, hole_decals=holes("Shotgun"), magazine_size=6, start_reserve=12, max_reserve=24,
               reload_time=0.85, loads_one_at_a_time=True, pellet_count=8, spread_degrees=4.0,
               damage_per_pellet=1.0, fire_delay=0.9, hand_socket="ShotgunSocket", holster_socket="ShotgunBackSocket",
               fire_montage=ts.load(anims + "AM_ShotgunFire"),
               reload_montage=ts.load(anims + "AM_Shotgun_LoadShell"),
               gun_fire_animation=ts.load("/Game/ThirdShift/Weapons/Shotgun/SK_Shotgun_Package/SK_Shotgun_Anim"),
               fire_sound=sound("ShotgunShot", "OscarShotgunShot")),
    ]


def smg():
    """9.10: our own SMG. Held with both hands like the shotgun, hangs on the back beside it. Found in the server room."""
    anims = "/Game/ThirdShift/Animation/"
    # Oscar's picture (2026-12-18): the SMG sat too high and too far forward. The palm was 7.3 cm behind and 5.9 cm under the grip.
    made = weapon("BP_NightSMG", None, body="SM_SMG", body_offset=(-7.3, 2.3, -5.9),
                  weapon_name="SMG", pose_index=1, automatic=True, flash_size=0.8, hole_size=5.5, hole_decals=holes("Pistol"),
                  magazine_size=30, start_reserve=60, max_reserve=240, reload_time=2.2, loads_one_at_a_time=False,
                  pellet_count=1, spread_degrees=1.6, damage_per_pellet=1.0, fire_delay=0.075, noise_range=3500.0,
                  hand_socket="ShotgunSocket", holster_socket="ShotgunBackSocket",
                  holster_offset=unreal.Transform(location=unreal.Vector(0, 0, -14), rotation=unreal.Rotator(roll=0, pitch=0, yaw=0)),
                  hidden_when_holstered=True,     # Oscar: rather not see it on him than see it go through the floor.
                  fire_montage=ts.load("/Game/Characters/Mannequins/Anims/Pistol/MM_Pistol_Fire_Montage"),
                  reload_montage=ts.load(anims + "AM_Pistol_Reload"),
                  fire_sound=sound("SMGShot", "OscarPistolShot"),   # 11.4: Oscar wants the pistol shot for the SMG too.
                  shell_class=ts.load("/Game/ThirdShift/Blueprints/BP_ShellCasing").generated_class())
    bp, cdo = ts.blueprint("BP_NightSMGPickup", unreal.WeaponPickup)
    cdo.get_editor_property("model").set_editor_property("static_mesh", ts.load(MESHES + "SM_SMG"))
    ts.set_all(cdo, weapon_class=made, pickup_sound=sound("AmmoPickup"))
    ts.finish(bp)

    # The rack: four hooks, one gun on each pair, barrel to the right.
    bp, cdo = ts.blueprint("BP_NightWeaponWall", unreal.WeaponWall)
    cdo.get_editor_property("rack").set_editor_property("static_mesh", ts.load(MESHES + "SM_WeaponRack"))
    hooks = [unreal.Transform(location=unreal.Vector(10, -10, 110 + row * 27), rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90)) for row in range(4)]
    ts.set_all(cdo, hooks=hooks, hang_sound=sound("AmmoPickup"))
    ts.finish(bp)
    return made


def dress(character, parts, hidden=("head",), hide_body=False):
    """Hang models on bones: {"SM_Name": "bone"}. See BodyPartsComponent.h."""
    made = []
    for mesh, bone in parts.items():
        part = unreal.BodyPart()
        ts.set_all(part, mesh=ts.load(MESHES + mesh), bone=bone)
        made.append(part)
    # Never hang something on a hidden bone: Unreal hides a bone by shrinking it to nothing.
    ts.set_all(character.get_editor_property("body_parts"), parts=made, hidden_bones=list(hidden), hide_body=hide_body)


def guard(weapon_classes):
    bp, cdo = ts.blueprint("BP_NightGuard", unreal.GuardCharacter)
    dress(cdo, {}, hidden=())
    manny(cdo, ts.GENERATED + "/Animation/ABP_NightGuard", "Jimbo")  # Run build_guard_anim.py first.
    cdo.get_editor_property("ammo_widget").set_editor_property("widget_class", ts.load("/Game/ThirdShift/UI/WBP_AmmoHUD").generated_class())
    ts.set_all(
        cdo,
        mapping_contexts=[ts.load(ts.INPUT + "/IMC_GuardMove"), ts.load(ts.INPUT + "/IMC_Guard"), ts.load(ts.INPUT + "/IMC_GuardPad")],
        move_action=ts.load(ts.INPUT + "/IA_GuardMove"),
        look_action=ts.load(ts.INPUT + "/IA_GuardLook"),
        sprint_action=ts.load(ts.INPUT + "/IA_Sprint"),
        aim_action=ts.load(ts.INPUT + "/IA_Aim"),
        interact_action=ts.load(ts.INPUT + "/IA_Interact"),
        fire_action=ts.load(ts.INPUT + "/IA_Fire"),
        reload_action=ts.load(ts.INPUT + "/IA_Reload"),
        switch_shoulder_action=ts.load(ts.INPUT + "/IA_SwitchShoulder"),
        flashlight_action=ts.load(ts.INPUT + "/IA_Flashlight"),
        flashlight_sound=sound("Flashlight"),
        weapon_actions=[ts.load(ts.INPUT + "/IA_Weapon1"), ts.load(ts.INPUT + "/IA_Weapon2"), ts.load(ts.INPUT + "/IA_Weapon3")],
        weapon_classes=weapon_classes,
        reticle_class=ts.load("/Game/ThirdShift/UI/WBP_Reticle").generated_class(),
        jump_action=ts.load(ts.INPUT + "/IA_GuardJump"),
        vault_animation=ts.load(JUMPS + "MM_Jump"),
        jump_sound=sound("Jump"),
        land_sound=sound("Land"),
        hard_steps=[sound("Step_Hard_%d" % i) for i in range(1, 5)],
        soft_steps=[sound("Step_Soft_%d" % i) for i in range(1, 5)],
        hurt_sounds=[sound("Hurt_%d" % i) for i in range(1, 4)],
        jump_scare_sound=sound("JumpScare"),
        flatline_sound=sound("Flatline"),
    )
    cdo.get_editor_property("breathing").set_editor_property("sound", sound("HeavyBreath_Loop"))   # 11.3
    cdo.get_editor_property("heartbeat").set_editor_property("sound", sound("Heartbeat_Loop"))     # 11.2
    # The visible cone of the chest lamp. The mesh is 100 long; this makes it 3.5 m.
    ts.set_all(cdo.get_editor_property("flashlight_beam"), static_mesh=ts.load(MESHES + "SM_LightBeam"), relative_scale3d=unreal.Vector(3.5, 3.5, 3.5))
    ts.finish(bp)
    return bp.generated_class()


JUMPS = "/Game/Characters/Mannequins/Anims/Unarmed/Jump/"


def voices(character, pitch=1.0, boss=False):
    """Moans while it walks, a growl when it sees you, a snarl when it bites, grunts when hit, and a death rattle.
    The bosses use the same voices, deeper, and roar instead of growling."""
    zombie = lambda *names: [sound("Zombie_" + n) for n in names]
    ts.set_all(character, idle_sounds=zombie("Moan_1", "Moan_2", "Moan_3"), attack_sounds=zombie("Attack_1", "Attack_2"),
               hurt_sounds=zombie("Hurt_1", "Hurt_2"), death_sounds=zombie("Death"), voice_pitch=pitch,
               alert_sounds=[sound("Boss_Roar")] if boss else zombie("Alert_1", "Alert_2"))


def dazed(character):
    """A headshot stuns the boss instead of killing him: he staggers, holds his head and groans. Time to run."""
    ts.set_all(character, daze_animation=ts.load("/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Hvy_01"), daze_sound=sound("Boss_Daze"))


def attacks():
    folder = "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_0"
    return [ts.load(folder + str(i)) for i in (1, 2, 3)]


def surfaces(*names):
    return [ts.load(ts.GENERATED + "/Materials/MI_TS_" + name) for name in names]


def enemy():
    """Oscar's zombie: the animation and numbers of BP_Zombie. Three different people, picked at random.

    ABP_Zombie plays animations from Content/Mixamo, which is not on GitHub. Without that folder the zombie slides.
    """
    bp, cdo = ts.blueprint("BP_NightEnemy", unreal.ShiftEnemy)
    manny(cdo, "/Game/ThirdShift/Animation/ABP_Zombie", "ZombieA")
    ts.set_all(cdo, max_health=5.0, walk_speed=75.0, chase_speed=75.0, bodies=[ts.load(PEOPLE + "Zombie" + letter) for letter in "ABC"])
    cdo.set_editor_property("attack_animations", attacks())
    voices(cdo)
    ts.finish(bp)


# Where the clipboard and pen sit in his hands, relative to the bones hand_l and hand_r. Found by trying, with screenshots.
CLIPBOARD_HOLD = dict(relative_location=unreal.Vector(0, 0, 0), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=0))
PEN_HOLD = dict(relative_location=unreal.Vector(0, 0, 0), relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=0))


def supervisor():
    """An old man in a suit, 12% taller than a person. A door is 210 cm."""
    bp, cdo = ts.blueprint("BP_NightSupervisor", unreal.Supervisor)
    manny(cdo, body="Suit")
    cdo.get_editor_property("capsule_component").set_editor_property("relative_scale3d", unreal.Vector(1.12, 1.12, 1.12))
    cdo.set_editor_property("attack_animations", attacks())
    voices(cdo, 0.72, boss=True)
    dazed(cdo)
    # The clipboard rules: see Supervisor.h. The pistol aiming pose holds both hands up in front of him.
    ts.set_all(cdo, clipboard_rules=True, writing_animation=ts.load("/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS"),
               pen_click_sound=sound("PenClickReal"), lower_sound=sound("ClipboardDown"), furious_sound=sound("Boss_Roar"),
               appear_sound=sound("BassBoom"))     # 11.1, 11.5
    ts.set_all(cdo.get_editor_property("clipboard"), static_mesh=ts.load(MESHES + "SM_Clipboard"), **CLIPBOARD_HOLD)
    ts.set_all(cdo.get_editor_property("pen"), static_mesh=ts.load(MESHES + "SM_Pen"), **PEN_HOLD)
    ts.finish(bp)
    return bp.generated_class()


def eye_carrier():
    """Walks like the zombie, but with Oscar's eye instead of a head."""
    bp, cdo = ts.blueprint("BP_NightEyeCarrier", unreal.EyeCarrier)
    manny(cdo, "/Game/ThirdShift/Animation/ABP_Zombie", "CoatHeadless")
    dress(cdo, {"SM_EyeHead": "neck_01"}, hidden=())
    voices(cdo, 1.15)                       # A bit higher: something wrong in its throat.
    ts.finish(bp)


def mannequin():
    """Only the wooden parts are visible. Manny's skeleton moves them."""
    bp, cdo = ts.blueprint("BP_NightMannequin", unreal.Mannequin)
    manny(cdo)
    cdo.set_editor_property("attack_animations", attacks())
    parts = {"SM_Mannequin_Head": "neck_02", "SM_Mannequin_Chest": "spine_04", "SM_Mannequin_Belly": "spine_02", "SM_Mannequin_Hips": "pelvis"}
    for side in "LR":
        for name, bone in (("UpperArm", "upperarm"), ("ForeArm", "lowerarm"), ("Hand", "hand"), ("Thigh", "thigh"), ("Shin", "calf"), ("Foot", "foot")):
            parts["SM_Mannequin_%s_%s" % (name, side)] = "%s_%s" % (bone, side.lower())
    dress(cdo, parts, hidden=(), hide_body=True)
    ts.set_all(cdo, attack_sounds=[sound("Zombie_Attack_2")], voice_pitch=0.6)   # Wood does not moan. It only creaks when it bites.
    ts.finish(bp)


def demi_boss():
    """Comes when the suspicion is full. A skull on a black body."""
    bp, cdo = ts.blueprint("BP_NightDemiBoss", unreal.Supervisor)
    manny(cdo, body="SuitHeadless")
    cdo.get_editor_property("capsule_component").set_editor_property("relative_scale3d", unreal.Vector(1.1, 1.1, 1.1))
    cdo.set_editor_property("attack_animations", attacks())
    voices(cdo, 0.62, boss=True)
    dazed(cdo)
    dress(cdo, {"SM_SkullHead": "neck_01"}, hidden=())
    ts.finish(bp)
    return bp.generated_class()


def safe_door():
    """Pivot in the middle of the doorway. Turn the side with the button (+X) to the safe room."""
    bp, cdo = ts.blueprint("BP_NightSafeDoor", unreal.SafeDoor)
    cdo.get_editor_property("slab").set_editor_property("static_mesh", ts.load(MESHES + "SM_SafeDoor"))
    ts.set_all(cdo.get_editor_property("button"), static_mesh=ts.load(MESHES + "SM_DoorButton"), relative_location=unreal.Vector(12, 82, 125))
    cdo.set_editor_property("move_sound", sound("SafeDoorOpen"))
    cdo.set_editor_property("close_sound", sound("SafeDoorClose"))
    cdo.set_editor_property("slam_sound", sound("SafeDoorSlam"))
    ts.finish(bp)


def shootables():
    """9.9: things that break when shot. A computer screen bursts with sparks; a window pane shatters."""
    bp, cdo = ts.blueprint("BP_NightComputer", unreal.ShootableProp)
    cdo.get_editor_property("mesh").set_editor_property("static_mesh", ts.load(MESHES + "SM_CRTMonitor_B"))
    ts.set_all(cdo, health=1.0, broken_mesh=ts.load(MESHES + "SM_CRTMonitor_Broken"), spark_time=1.2, break_sound=sound("ScreenBurst"),
               shard_meshes=[], noise_range=1200.0)
    cdo.get_editor_property("spark").set_editor_property("relative_location", unreal.Vector(22, 0, 24))
    ts.finish(bp)

    bp, cdo = ts.blueprint("BP_NightWindowPane", unreal.ShootableProp)
    pane = cdo.get_editor_property("mesh")
    pane.set_editor_property("static_mesh", ts.load(MESHES + "SM_WindowPane"))
    glass = ts.load("/Game/AdvancedGlassPack/Materials/02_Dirty/_Examples/M_Glass_Dirty_03")   # Fab pack, as on the old windows.
    if glass:
        pane.set_editor_property("override_materials", [glass])
    ts.set_all(cdo, health=1.0, broken_mesh=ts.load(MESHES + "SM_WindowPane_Broken"), still_blocks_pawns=True, shard_count=18, shard_life=10.0,
               shard_meshes=[ts.load(MESHES + "SM_GlassShard_" + k) for k in "ABC"], break_sound=sound("GlassShatter"), noise_range=2200.0)
    ts.finish(bp)


def small_things():
    bp, cdo = ts.blueprint("BP_NightAmmoBox", unreal.AmmoBox)
    ts.clear_components(bp)
    ts.add_mesh(bp, "Box", MESHES + "SM_AmmoLocker")      # A steel cabinet on the office wall, door open, full of boxes of rounds.
    ts.set_all(cdo, refill_sound=sound("AmmoPickup"), use_distance=230.0)
    ts.finish(bp)

    # 11.7: things that heal. Not every one is there each night, and a used one comes back after a while.
    for name, mesh, heal, chance, label in (("BP_NightPills", "SM_Pills", 25.0, 0.7, "PAINKILLERS"), ("BP_NightMedkit", "SM_Medkit", 60.0, 0.45, "MEDKIT")):
        bp, cdo = ts.blueprint(name, unreal.HealthPickup)
        cdo.get_editor_property("model").set_editor_property("static_mesh", ts.load(MESHES + mesh))
        ts.set_all(cdo, heal_amount=heal, spawn_chance=chance, item_name=unreal.Text(label), use_sound=sound("AmmoPickup"))
        ts.finish(bp)

    bp, cdo = ts.blueprint("BP_NightAmmoCan", unreal.AmmoBox)   # The same, as an army can on the ground in the lost places.
    ts.clear_components(bp)
    ts.add_mesh(bp, "Box", MESHES + "SM_AmmoCan2")
    cdo.set_editor_property("refill_sound", sound("AmmoPickup"))
    ts.finish(bp)

    bp, _ = ts.blueprint("BP_NightNote", unreal.WallNote)
    ts.clear_components(bp)
    ts.add_mesh(bp, "Paper", MESHES + "SM_Note")
    ts.finish(bp)


def breaker_box(bp, **light):
    """The cabinet with real switches inside, its door (which hangs open while it is broken), and our status lamp on top."""
    size = 1.25
    movable = unreal.ComponentMobility.MOVABLE
    ts.add_mesh(bp, "PanelBody", FACTORY + "Props/SM_ElectricalPanel_01_Box", (9, 0, -51), -90, size=size)
    gate = ts.add_mesh(bp, "PanelGate", FACTORY + "Props/SM_ElectricalPanel_01_Gate", (9 + 9 * size, -26 * size, -51 + 7.5 * size), -90,
                       collision="NoCollision", size=size, mobility=movable)
    gate.set_editor_property("component_tags", ["Gate"])
    ts.add_mesh(bp, "PanelLamp", MESHES + "SM_PanelLamp", collision="NoCollision")
    ts.add_component(bp, unreal.PointLightComponent, "StatusLight", (34, 0, 57), intensity=500.0, attenuation_radius=250.0, cast_shadows=False, **light)


def lost_places():
    """What every lost place needs: the copy of the panel, and the door back. Both look like the real ones."""
    bp, _ = ts.blueprint("BP_NightPanelCopy", unreal.Actor)
    ts.clear_components(bp)
    breaker_box(bp, light_color=unreal.Color(r=89, g=255, b=124))
    ts.finish(bp)

    bp, _ = ts.blueprint("BP_NightExitDoor", unreal.ExitDoor)
    ts.clear_components(bp)
    movable = unreal.ComponentMobility.MOVABLE
    ts.add_mesh(bp, "Frame", FACTORY + "Props/SM_DoorExit_Frame_01", (9, 53.5, 0), collision="NoCollision", mobility=movable)
    ts.add_mesh(bp, "Leaf", FACTORY + "Props/SM_DoorExit_01", (12, 53, 0), 108, collision="NoCollision", mobility=movable)   # Stands open.
    dark = ts.load(ts.GENERATED + "/Materials/MI_TS_Void")
    ts.add_box(bp, "Darkness", (-9, 0, 121), (4, 112, 242), override_materials=[dark], mobility=movable)     # Nothing behind it.
    ts.add_mesh(bp, "Sign", MESHES + "SM_ExitLight", (12, 0, 266), collision="NoCollision", mobility=unreal.ComponentMobility.MOVABLE)
    # Strong, so the red glow shows the way from far off through the fog.
    ts.add_component(bp, unreal.PointLightComponent, "RedLight", (70, 0, 268), intensity=14000.0, attenuation_radius=1500.0,
                     light_color=unreal.Color(r=255, g=20, b=10), volumetric_scattering_intensity=4.0)
    ts.finish(bp)

    bp, cdo = ts.blueprint("BP_NightLostPlace", unreal.LostPlace)
    ts.set_all(cdo, leave_sound=sound("LeavePlace"), boss_class=ts.load(ts.GENERATED + "/Blueprints/BP_NightSupervisor").generated_class(), boss_sound=None, thunder_sound=sound("Thunder"))
    ts.finish(bp)


def panel():
    """Pivot on the wall, 140 cm above the floor. The front looks along +X."""
    bp, cdo = ts.blueprint("BP_NightPanel", unreal.RepairPanel)
    ts.clear_components(bp)
    breaker_box(bp)
    cdo.get_editor_property("buzz").set_editor_property("sound", sound("ElectricBuzz_Loop"))
    ts.set_all(cdo, break_sound=sound("PanelAlarm"), repair_beep=sound("RepairBeep"), repaired_sound=sound("RepairDone"))
    ts.finish(bp)


def camera():
    """Pivot on the wall near the ceiling. It looks along +X and a little down."""
    bp, _ = ts.blueprint("BP_NightCamera", unreal.SecurityCamera)
    ts.clear_components(bp)
    ts.add_mesh(bp, "CameraBody", MESHES + "SM_SecurityCamera", collision="NoCollision")
    ts.add_component(bp, unreal.CameraComponent, "View", (39, 0, -16), (0, -25, 0), field_of_view=95.0)
    ts.finish(bp)


def desk():
    bp, cdo = ts.blueprint("BP_NightDesk", unreal.SecurityDesk)
    ts.clear_components(bp)
    ts.add_mesh(bp, "DeskBody", MESHES + "SM_SecurityDesk")
    ts.add_mesh(bp, "MonitorLeft", MESHES + "SM_CRTMonitor", (0, -26, 75), yaw=14)
    ts.add_mesh(bp, "MonitorRight", MESHES + "SM_CRTMonitor", (0, 26, 75), yaw=-14)
    ts.add_mesh(bp, "Keyboard", MESHES + "SM_Keyboard", (29, 0, 75), collision="NoCollision")
    ts.add_component(bp, unreal.PointLightComponent, "ScreenLight", (45, 0, 105), intensity=300.0,
                     attenuation_radius=250.0, light_color=unreal.Color(r=150, g=255, b=200), cast_shadows=False)
    ts.set_all(
        cdo,
        camera_mapping_context=ts.load(ts.INPUT + "/IMC_Cameras"),
        camera_pad_mapping_context=ts.load(ts.INPUT + "/IMC_CamerasPad"),
        next_camera_action=ts.load(ts.INPUT + "/IA_CameraNext"),
        previous_camera_action=ts.load(ts.INPUT + "/IA_CameraPrev"),
        camera_switch_sound=sound("CameraSwitch"),
    )
    ts.finish(bp)


def ceiling_light(name, flickers):
    bp, cdo = ts.blueprint(name, unreal.ShiftLight)
    cdo.get_editor_property("mesh").set_editor_property("static_mesh", ts.load(MESHES + "SM_CeilingLight"))
    cdo.get_editor_property("light").set_editor_property("intensity", 4000.0)
    cdo.get_editor_property("hum").set_editor_property("sound", None)      # Oscar found the hum annoying (2026-12-17).
    cdo.set_editor_property("flickers", flickers)
    ts.finish(bp)


def emergency_light():
    """A small amber lamp that only works in a blackout. Not red: red always means "this way out"."""
    bp, cdo = ts.blueprint("BP_NightEmergencyLight", unreal.ShiftLight)
    mesh, light = cdo.get_editor_property("mesh"), cdo.get_editor_property("light")
    ts.set_all(mesh, static_mesh=ts.load(MESHES + "SM_CeilingLight"), relative_scale3d=unreal.Vector(0.35, 0.35, 0.7))
    ts.set_all(light, intensity=2600.0, attenuation_radius=800.0, light_color=unreal.Color(r=255, g=165, b=80))
    ts.set_all(cdo, emergency=True, lamp_glow=1.5)
    ts.finish(bp)


def exit_sign():
    """The red light to follow. Hang it above a door. It has its own battery, so a blackout does not touch it."""
    bp, _ = ts.blueprint("BP_NightExitSign", unreal.Actor)
    ts.clear_components(bp)
    ts.add_mesh(bp, "Sign", MESHES + "SM_ExitLight", collision="NoCollision")
    ts.add_component(bp, unreal.PointLightComponent, "RedLight", (45, 0, -5), intensity=2500.0,
                     attenuation_radius=600.0, light_color=unreal.Color(r=255, g=20, b=10))
    ts.finish(bp)


def shift_manager():
    bp, cdo = ts.blueprint("BP_NightShiftManager", unreal.ShiftManager)
    ts.set_all(cdo, power_out_sound=sound("PowerDown"), win_sound=sound("MorningChime"), supervisor_class=supervisor())
    ts.set_all(cdo.get_editor_property("suspicion"), demi_boss_class=demi_boss(), demi_boss_sound=sound("ItKnows"))
    ts.finish(bp)


def shift_room():
    bp, cdo = ts.blueprint("BP_NightShiftRoom", unreal.ShiftRoom)
    ts.set_all(cdo, shift_sound=sound("RoomShift"), door_sound=sound("DoorThud"))
    ts.finish(bp)


def game_mode(guard_class):
    bp, cdo = ts.blueprint("BP_NightGameMode", unreal.ThirdShiftGameMode)
    cdo.set_editor_property("default_pawn_class", guard_class)
    ts.finish(bp)


def menu_game_mode():
    # Which levels the two game modes lead to is set in build_menu_level.py, because the levels must exist first.
    bp, _ = ts.blueprint("BP_NightMenuGameMode", unreal.MainMenuGameMode)
    ts.finish(bp)


menu_game_mode()
smg()
game_mode(guard(weapons()))
enemy()
eye_carrier()
mannequin()
safe_door()
shootables()
small_things()
shift_manager()      # Also makes the bosses, which the lost places need.
lost_places()
panel()
camera()
desk()
ceiling_light("BP_NightCeilingLight", False)
ceiling_light("BP_NightCeilingLight_Broken", True)
exit_sign()
emergency_light()
shift_room()
unreal.log("BLUEPRINTS OK")
