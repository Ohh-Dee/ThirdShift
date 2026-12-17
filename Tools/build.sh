#!/usr/bin/env bash
# Build the editor target. Prints only the useful lines; the full output is in Saved/Logs/night-build.log.
cd "$(dirname "$0")/.." || exit 1
LOG=Saved/Logs/night-build.log
~/Unreal/5.8.1/Engine/Build/BatchFiles/Linux/Build.sh ThirdShiftEditor Linux Development \
  -Project="$PWD/ThirdShift.uproject" -WaitMutex -NoUBA > "$LOG" 2>&1
CODE=$?
grep -E 'error:|warning:|^Result' "$LOG" | sort -u | head -40
exit $CODE
