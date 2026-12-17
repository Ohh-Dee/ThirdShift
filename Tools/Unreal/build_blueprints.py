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
UNARMED = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"


def manny(character):
    """Give a character Manny's body and Epic's basic walking animation."""
    mesh = character.get_editor_property("mesh")
    ts.set_all(
        mesh,
        skeletal_mesh_asset=ts.load(MANNY),
        anim_class=ts.load(UNARMED).generated_class(),
        relative_location=unreal.Vector(0, 0, -90),       # The capsule's center is 90 cm above the feet.
        relative_rotation=unreal.Rotator(roll=0, pitch=0, yaw=-90),  # Manny's mesh faces sideways.
    )


def weapon(name, **data):
    """A gun. The model is added in build 3.5; until then the gun works but is invisible."""
    bp, cdo = ts.blueprint(name, unreal.Weapon)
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
    """The numbers come from Oscar's BP_Guard."""
    return [
        weapon("BP_NightPistol", weapon_name="M1911", magazine_size=7, start_reserve=28, max_reserve=42,
               reload_time=2.0, loads_one_at_a_time=False, pellet_count=1, spread_degrees=0.0,
               damage_per_pellet=2.0, fire_delay=0.15),
        weapon("BP_NightShotgun", weapon_name="Shotgun", magazine_size=6, start_reserve=12, max_reserve=24,
               reload_time=0.85, loads_one_at_a_time=True, pellet_count=8, spread_degrees=4.0,
               damage_per_pellet=1.0, fire_delay=0.9),
    ]


def guard(weapon_classes):
    bp, cdo = ts.blueprint("BP_NightGuard", unreal.GuardCharacter)
    manny(cdo)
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
        weapon_actions=[ts.load(ts.INPUT + "/IA_Weapon1"), ts.load(ts.INPUT + "/IA_Weapon2")],
        weapon_classes=weapon_classes,
    )
    ts.finish(bp)


def enemy():
    bp, cdo = ts.blueprint("BP_NightEnemy", unreal.ShiftEnemy)
    manny(cdo)
    attacks = "/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_0"
    cdo.set_editor_property("attack_animations", [ts.load(attacks + str(i)) for i in (1, 2, 3)])
    ts.finish(bp)
    return bp.generated_class()


guard(weapons())
enemy()
unreal.log("BLUEPRINTS OK")
