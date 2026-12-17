#!/usr/bin/env bash
# Make ABP_NightGuard again from Oscar's ABP_Guard. Use this after changing ABP_Guard.
cd "$(dirname "$0")/.." || exit 1
# Unreal does not let go of an asset's name while it runs, so remove our old copy before it starts.
rm -f Content/ThirdShift/Generated/Animation/ABP_NightGuard.uasset
exec Tools/unreal_py.sh Tools/Unreal/build_guard_anim.py
