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


def guard():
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
    )
    ts.finish(bp)


guard()
unreal.log("BLUEPRINTS OK")
