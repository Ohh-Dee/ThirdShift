#!/usr/bin/env bash
# Run a Python script inside Unreal without opening the editor.
# Usage: Tools/unreal_py.sh Tools/Unreal/<script>.py
cd "$(dirname "$0")/.." || exit 1
pgrep -x UnrealEditor >/dev/null && { echo "The Unreal editor is open. Close it first."; exit 1; }
timeout 1500 ~/Unreal/5.8.1/Engine/Binaries/Linux/UnrealEditor-Cmd "$PWD/ThirdShift.uproject" \
  -run=pythonscript -script="$(realpath "$1")" -unattended -nosplash -nop4 >/dev/null 2>&1
CODE=$?
grep -hE 'LogPython: |LogPythonScriptCommandlet|Fatal error|Assertion failed|LogBlueprint: (Error|Warning)' Saved/Logs/ThirdShift.log \
  | grep -vE 'start-up script|pip-enabled|registering <class|Python enabled via|Using Python|externally referenced|LogInit' | sed -E 's/^\[[^]]*\]\[ *[0-9]*\]//' | cut -c1-900
echo "exit $CODE"
exit $CODE
