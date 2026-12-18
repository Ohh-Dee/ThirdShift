"""Make the input assets the C++ guard needs and that did not exist yet: moving, looking and switching shoulders.

Aim, Fire, Interact, Reload, Sprint and the weapon keys are Oscar's own assets. They are used as they are.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts


def action(name, value_type=unreal.InputActionValueType.AXIS2D):
    asset = ts.create(ts.INPUT + "/" + name, unreal.InputAction, unreal.InputAction_Factory())
    asset.set_editor_property("value_type", value_type)
    ts.save(asset)
    return asset


def key(name):
    value = unreal.Key()
    value.import_text(name)
    return value


def main():
    move, look = action("IA_GuardMove"), action("IA_GuardLook")
    flashlight = action("IA_Flashlight", unreal.InputActionValueType.BOOLEAN)
    shoulder = action("IA_SwitchShoulder", unreal.InputActionValueType.BOOLEAN)
    jump = action("IA_GuardJump", unreal.InputActionValueType.BOOLEAN)
    third = action("IA_Weapon3", unreal.InputActionValueType.BOOLEAN)        # 9.11: Oscar's IA_Weapon1 and 2 are in IMC_Guard.
    context = ts.create(ts.INPUT + "/IMC_GuardMove", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    context.unmap_all()

    def swizzle():  # A key gives a value on X. Swizzle moves it to Y, which means forward.
        return unreal.new_object(unreal.InputModifierSwizzleAxis, context)

    def negate(x=True, y=True):
        modifier = unreal.new_object(unreal.InputModifierNegate, context)
        ts.set_all(modifier, x=x, y=y)
        return modifier

    mappings = []
    for input_action, key_name, modifiers in (
        (move, "W", [swizzle()]),
        (move, "S", [swizzle(), negate()]),
        (move, "A", [negate()]),
        (move, "D", []),
        (look, "Mouse2D", [negate(x=False)]),  # Moving the mouse up must look up.
        (shoulder, "Q", []),
        (flashlight, "F", []),
        (jump, "SpaceBar", []),
        (third, "Three", []),
    ):
        mapping = unreal.EnhancedActionKeyMapping()
        ts.set_all(mapping, action=input_action, key=key(key_name), modifiers=modifiers)
        mappings.append(mapping)

    data = context.get_editor_property("default_key_mappings")
    data.set_editor_property("mappings", mappings)
    context.set_editor_property("default_key_mappings", data)
    ts.save(context)

    saved = context.get_editor_property("default_key_mappings").get_editor_property("mappings")
    unreal.log("INPUT %s" % [(m.action.get_name(), m.key.export_text(), len(m.modifiers)) for m in saved])
    if len(saved) != 9:
        ts.fail("expected 9 key mappings")


def pad():
    """Controller buttons in contexts of our own: IMC_GuardPad for walking, IMC_CamerasPad for the desk.
    Oscar's IMC_Guard and IMC_Cameras stay as they are; we only point to his input actions."""
    def ia(name):
        return ts.load(ts.INPUT + "/" + name)
    context = ts.create(ts.INPUT + "/IMC_GuardPad", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    context.unmap_all()

    def modifier(kind, **values):
        made = unreal.new_object(kind, context)
        ts.set_all(made, **values)
        return made
    # Sticks: a little dead zone, so a worn stick does not drift. Looking: 180 degrees a second at full tilt, up = up.
    zone = lambda: modifier(unreal.InputModifierDeadZone, lower_threshold=0.18)
    lines = [("IA_GuardMove", "Gamepad_Left2D", [zone()]),
             ("IA_GuardLook", "Gamepad_Right2D", [zone(), modifier(unreal.InputModifierNegate, x=False, y=True),
                                                  modifier(unreal.InputModifierScalar, scalar=unreal.Vector(180, 120, 1)),
                                                  modifier(unreal.InputModifierScaleByDeltaTime)]),
             ("IA_GuardJump", "Gamepad_FaceButton_Bottom", []), ("IA_Interact", "Gamepad_FaceButton_Left", []),
             ("IA_Reload", "Gamepad_FaceButton_Right", []), ("IA_Aim", "Gamepad_LeftTriggerAxis", []), ("IA_Fire", "Gamepad_RightTriggerAxis", []),
             ("IA_Sprint", "Gamepad_LeftThumbstick", []), ("IA_SwitchShoulder", "Gamepad_RightThumbstick", []),
             ("IA_Flashlight", "Gamepad_DPad_Up", []), ("IA_Weapon1", "Gamepad_DPad_Left", []), ("IA_Weapon2", "Gamepad_DPad_Right", []),
             ("IA_Weapon3", "Gamepad_DPad_Down", [])]
    mappings = []
    for action_name, key_name, modifiers in lines:
        mapping = unreal.EnhancedActionKeyMapping()
        ts.set_all(mapping, action=ia(action_name), key=key(key_name), modifiers=modifiers)
        mappings.append(mapping)
    data = context.get_editor_property("default_key_mappings")
    data.set_editor_property("mappings", mappings)
    context.set_editor_property("default_key_mappings", data)
    ts.save(context)

    cameras = ts.create(ts.INPUT + "/IMC_CamerasPad", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    cameras.unmap_all()
    mappings = []
    for action_name, key_name in (("IA_CameraNext", "Gamepad_RightShoulder"), ("IA_CameraPrev", "Gamepad_LeftShoulder")):
        mapping = unreal.EnhancedActionKeyMapping()
        ts.set_all(mapping, action=ia(action_name), key=key(key_name))
        mappings.append(mapping)
    data = cameras.get_editor_property("default_key_mappings")
    data.set_editor_property("mappings", mappings)
    cameras.set_editor_property("default_key_mappings", data)
    ts.save(cameras)
    for made, count in ((context, len(lines)), (cameras, 2)):
        if len(made.get_editor_property("default_key_mappings").get_editor_property("mappings")) != count:
            ts.fail("%s: expected %d mappings" % (made.get_name(), count))


main()
pad()
unreal.log("INPUT OK")
