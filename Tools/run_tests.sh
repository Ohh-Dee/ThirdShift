#!/usr/bin/env bash
# Run our automated tests without opening a window. Usage: Tools/run_tests.sh [filter]
# Example filter: ThirdShift.Room
cd "$(dirname "$0")/.." || exit 1
pgrep -x UnrealEditor >/dev/null && { echo "The Unreal editor is open. Close it first."; exit 1; }
timeout 900 ~/Unreal/5.8.1/Engine/Binaries/Linux/UnrealEditor-Cmd "$PWD/ThirdShift.uproject" \
  -ExecCmds="Automation RunTests ${1:-ThirdShift}; Quit" -unattended -nullrhi -nosplash -nosound -nop4 >/dev/null 2>&1
LOG=Saved/Logs/ThirdShift.log
grep -hE 'Test Completed|LogAutomationController: Error|LogThirdShift|Fatal error|Assertion failed|Found [0-9]+ [Aa]utomation' "$LOG" | sed 's/^\[[^]]*\]\[ *[0-9]*\]//' | head -80
PASSED=$(grep -c 'Test Completed. Result={Success}' "$LOG"); ALL=$(grep -c 'Test Completed' "$LOG")
echo "PASSED $PASSED of $ALL"
[ "$ALL" -gt 0 ] && [ "$PASSED" = "$ALL" ]
