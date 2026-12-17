#!/usr/bin/env bash
# Take pictures of a level without opening a window. They go to Saved/NightShots/.
# Usage: Tools/screenshot.sh <level> "<view>;<view>..."
# A view is "player", "weapon1", "weapon2", "aim", "noaim", "shoulder", "look<pitch>,<yaw>", "go:x,y,z", "show:<Blueprint>,x,y,z,yaw", "break" (a breaker), "desk" (the cameras), "lost0/1/2", "shift" (change the shift rooms), "variant2", "blackout", "enemy", "boss", "pause", "resume", "die", "win", or a camera: x,y,z,pitch,yaw
# The log gets one line per picture with the milliseconds per frame. SHOT_WIDTH=1920 SHOT_HEIGHT=1080 changes the size.
cd "$(dirname "$0")/.." || exit 1
pgrep -x UnrealEditor >/dev/null && { echo "The Unreal editor is open. Close it first."; exit 1; }
mkdir -p Saved/NightShots
find Saved/NightShots -name 'shot*.png' -delete
timeout 900 ~/Unreal/5.8.1/Engine/Binaries/Linux/UnrealEditor-Cmd "$PWD/ThirdShift.uproject" "$1" -game \
  -RenderOffScreen -ResX=${SHOT_WIDTH:-1280} -ResY=${SHOT_HEIGHT:-720} -nosound -unattended -nosplash -nop4 \
  "-ShotMap=$1" "-ShotViews=$2" -ExecCmds="Automation RunTests ThirdShift.Screenshots; Quit" >/dev/null 2>&1
echo "exit $?"
ls Saved/NightShots
grep -o "SPEED shot.*frame" Saved/Logs/ThirdShift.log | sort -u
