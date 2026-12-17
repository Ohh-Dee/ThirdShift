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
    if len(saved) != 8:
        ts.fail("expected 8 key mappings")


main()
unreal.log("INPUT OK")
