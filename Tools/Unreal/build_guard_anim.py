"""Make ABP_NightGuard: a copy of Oscar's ABP_Guard that works with our C++ guard. ABP_Guard itself is only read.

ABP_Guard asks BP_Guard whether it is aiming, reloading and so on. BP_Guard belongs to the Combat template, so the
copy gets those answers from the C++ class UGuardAnimInstance instead. Its variables have the same names, and the
graph that blends the poses stays exactly as Oscar made it. Run Tools/build_guard_anim.sh after changing ABP_Guard.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ts_common as ts

SOURCE = "/Game/ThirdShift/Animation/ABP_Guard"
COPY = ts.GENERATED + "/Animation/ABP_NightGuard"
edit = unreal.BlueprintEditorLibrary

# Variable in ABP_Guard: the C++ variable that takes its place.
FROM_CPP = {
    "AimPitch": "GuardAimPitch",
    "AimWeight": "GuardAimWeight",
    "ReloadWeight": "GuardReloadWeight",
    "WeaponIndex": "GuardWeaponIndex",
    "ShotgunLeftHandOffset": "PumpHandOffset",
    "ShotgunLeftHandRotation": "PumpHandRotation",
}
# The two functions that asked BP_Guard. Yes, the first name starts with a space.
OLD_FUNCTIONS = (" UpdateAimState", "UpdateShotgunHandOffset")


def main():
    if ts.assets.does_asset_exist(COPY):
        ts.fail("the old copy still exists: start this with Tools/build_guard_anim.sh")
    copy = ts.assets.duplicate_asset(SOURCE, COPY)
    if not copy:
        ts.fail("could not copy ABP_Guard")

    # 1. Cut the link: the cast to BP_Guard, the call behind it, and the two functions.
    graph = unreal.BlueprintGraphEditor.get_graph_editor(edit.find_event_graph(copy))
    asks_guard = [n for n in graph.list_all_nodes()
                  if "UpdateAimState" in str(edit.get_node_title(n)).replace(" ", "") or "BP_Guard" in str(edit.get_node_title(n)).replace(" ", "_")]
    if len(asks_guard) != 2:
        ts.fail("expected 2 nodes that use BP_Guard, found %s" % [str(edit.get_node_title(n)) for n in asks_guard])
    graph.remove_nodes(asks_guard)
    for name in OLD_FUNCTIONS:
        edit.remove_function_graph(copy, name)

    # 2. Let C++ provide the answers.
    edit.reparent_blueprint(copy, unreal.GuardAnimInstance)
    for old, new in FROM_CPP.items():
        edit.replace_variable_references(copy, old, new)
    edit.remove_unused_variables(copy)

    ts.finish(copy)
    left = [str(v) for v in edit.list_member_variable_names(copy)]
    if any(name in left for name in FROM_CPP):
        ts.fail("these should come from C++: %s" % left)
    options = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_modified_asset_files([unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + COPY[6:] + ".uasset"])
    bad = [str(d) for d in registry.get_dependencies(COPY, options) if "BP_Guard" in str(d) or "Variant_Combat" in str(d)]
    if bad:
        ts.fail("still linked to %s" % bad)
    unreal.log("GUARD ANIM OK, variables: %s" % left)


main()
