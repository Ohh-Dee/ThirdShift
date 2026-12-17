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


def sound(name):
    return ts.load(ts.GENERATED + "/Audio/SFX_" + name)


def manny(character, animation=UNARMED):
    """Give a character Manny's body and an Animation Blueprint (Epic's basic walk by default)."""
    mesh = character.get_editor_property("mesh")
    ts.set_all(
        mesh,
        skeletal_mesh_asset=ts.load(MANNY),
        anim_class=ts.load(animation).generated_class(),
        relative_location=unreal.Vector(0, 0, -90),       # The capsule's center is 90 cm above the feet.
        relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90),  # Manny's mesh faces sideways.
    )


def weapon(name, mesh, **data):
    bp, cdo = ts.blueprint(name, unreal.Weapon)
    cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", ts.load(mesh))
    values = cdo.get_editor_property("data")
    ts.set_all(
        values,
        muzzle_flash=ts.load("/Game/ThirdShift/FX/NS_MuzzleFlash"),
        impact_effect=ts.load("/Game/ThirdShift/FX/NS_BulletImpact"),
        fire_sound=ts.load("/Game/ThirdShift/Audio/SW_PistolShot"),
        **data
    )
    cdo.set_editor_property("data", values)
    ts.finish(bp)
    return bp.generated_class()


def weapons():
    """Everything here comes from Oscar's BP_Guard: models, numbers, sockets and animations."""
    anims = "/Game/ThirdShift/Animation/"
    return [
        # The pistol model is in Content/M1911, which is not on GitHub.
        weapon("BP_NightPistol", "/Game/M1911/Meshes/SkeletalMesh/Custom/SK_M1911_Fire",
               weapon_name="M1911", magazine_size=7, start_reserve=28, max_reserve=42,
               reload_time=2.0, loads_one_at_a_time=False, pellet_count=1, spread_degrees=0.0,
               damage_per_pellet=2.0, fire_delay=0.15, hand_socket="PistolSocket", holster_socket="HolsterSocket",
               fire_montage=ts.load("/Game/Characters/Mannequins/Anims/Pistol/MM_Pistol_Fire_Montage"),
               reload_montage=ts.load(anims + "AM_Pistol_Reload"),
               gun_fire_animation=ts.load("/Game/M1911/Meshes/SkeletalMesh/Custom/SK_M1911_Fire_Anim"),
               shell_class=ts.load("/Game/ThirdShift/Blueprints/BP_ShellCasing").generated_class()),
        weapon("BP_NightShotgun", "/Game/ThirdShift/Weapons/Shotgun/SK_Shotgun_Package/SK_Shotgun",
               weapon_name="Shotgun", magazine_size=6, start_reserve=12, max_reserve=24,
               reload_time=0.85, loads_one_at_a_time=True, pellet_count=8, spread_degrees=4.0,
               damage_per_pellet=1.0, fire_delay=0.9, hand_socket="ShotgunSocket", holster_socket="ShotgunBackSocket",
               fire_montage=ts.load(anims + "AM_ShotgunFire"),
               reload_montage=ts.load(anims + "AM_Shotgun_LoadShell"),
               gun_fire_animation=ts.load("/Game/ThirdShift/Weapons/Shotgun/SK_Shotgun_Package/SK_Shotgun_Anim")),
    ]


def guard(weapon_classes):
    bp, cdo = ts.blueprint("BP_NightGuard", unreal.GuardCharacter)
    manny(cdo, ts.GENERATED + "/Animation/ABP_NightGuard")  # Run build_guard_anim.py first.
    cdo.get_editor_property("ammo_widget").set_editor_property("widget_class", ts.load("/Game/ThirdShift/UI/WBP_AmmoHUD").generated_class())
    ts.set_all(
        cdo,
        mapping_contexts=[ts.load(ts.INPUT + "/IMC_GuardMove"), ts.load(ts.INPUT + "/IMC_Guard")],
        move_action=ts.load(ts.INPUT + "/IA_GuardMove"),
        look_action=ts.load(ts.INPUT + "/IA_GuardLook"),
        sprint_action=ts.load(ts.INPUT + "/IA_Sprint"),
        aim_action=ts.load(ts.INPUT + "/IA_Aim"),
        interact_action=ts.load(ts.INPUT + "/IA_Interact"),
        fire_action=ts.load(ts.INPUT + "/IA_Fire"),
        reload_action=ts.load(ts.INPUT + "/IA_Reload"),
        switch_shoulder_action=ts.load(ts.INPUT + "/IA_SwitchShoulder"),
        weapon_actions=[ts.load(ts.INPUT + "/IA_Weapon1"), ts.load(ts.INPUT + "/IA_Weapon2")],
        weapon_classes=weapon_classes,
        reticle_class=ts.load("/Game/ThirdShift/UI/WBP_Reticle").generated_class(),
    )
    ts.finish(bp)
    return bp.generated_class()


def attacks():
    folder = "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_0"
    return [ts.load(folder + str(i)) for i in (1, 2, 3)]


def surfaces(*names):
    return [ts.load(ts.GENERATED + "/Materials/MI_TS_" + name) for name in names]


def enemy():
    """Oscar's zombie: the animation and numbers of BP_Zombie. Grey and dirty, so nobody mistakes it for the guard.

    ABP_Zombie plays animations from Content/Mixamo, which is not on GitHub. Without that folder the zombie slides.
    """
    bp, cdo = ts.blueprint("BP_NightEnemy", unreal.ShiftEnemy)
    manny(cdo, "/Game/ThirdShift/Animation/ABP_Zombie")
    ts.set_all(cdo, max_health=5.0, walk_speed=75.0, chase_speed=75.0)
    cdo.get_editor_property("mesh").set_editor_property("override_materials", surfaces("DeadSkin", "DeadDark"))
    cdo.set_editor_property("attack_animations", attacks())
    ts.finish(bp)


def supervisor():
    """Black, and 12% taller: 202 cm. A door is 210."""
    bp, cdo = ts.blueprint("BP_NightSupervisor", unreal.Supervisor)
    manny(cdo)
    cdo.get_editor_property("mesh").set_editor_property("override_materials", surfaces("SuitBlack", "SuitGrey"))
    cdo.get_editor_property("capsule_component").set_editor_property("relative_scale3d", unreal.Vector(1.12, 1.12, 1.12))
    cdo.set_editor_property("attack_animations", attacks())
    ts.finish(bp)
    return bp.generated_class()


def panel():
    """Pivot on the wall, 140 cm above the floor. The front looks along +X."""
    bp, cdo = ts.blueprint("BP_NightPanel", unreal.RepairPanel)
    ts.clear_components(bp)
    ts.add_mesh(bp, "PanelBody", MESHES + "SM_RepairPanel")
    ts.add_component(bp, unreal.PointLightComponent, "StatusLight", (32, 0, 33),
                     intensity=500.0, attenuation_radius=250.0, cast_shadows=False)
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
        next_camera_action=ts.load(ts.INPUT + "/IA_CameraNext"),
        previous_camera_action=ts.load(ts.INPUT + "/IA_CameraPrev"),
        camera_switch_sound=sound("CameraSwitch"),
    )
    ts.finish(bp)


def ceiling_light(name, flickers):
    bp, cdo = ts.blueprint(name, unreal.ShiftLight)
    cdo.get_editor_property("mesh").set_editor_property("static_mesh", ts.load(MESHES + "SM_CeilingLight"))
    cdo.get_editor_property("light").set_editor_property("intensity", 4000.0)
    cdo.get_editor_property("hum").set_editor_property("sound", sound("FluorescentHum_Loop"))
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
game_mode(guard(weapons()))
enemy()
panel()
camera()
desk()
ceiling_light("BP_NightCeilingLight", False)
ceiling_light("BP_NightCeilingLight_Broken", True)
exit_sign()
emergency_light()
shift_manager()
shift_room()
unreal.log("BLUEPRINTS OK")
