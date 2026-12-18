# Third Shift — notes for Claude Code

Night-shift security horror game (started for GitHub Game Off 2026, theme SHIFT; the jam is over, development continues).
Engine: Unreal Engine 5.8.1 on Arch Linux (Hyprland/Wayland). Repo: github.com/Ohh-Dee/ThirdShift.
Oscar is new to game dev and C++. Explain what you change and why, in plain words, in NIGHT-LOG.md.

Direction: move the game to C++ and to assets we make ourselves, and phase out Epic's
Combat template (`Content/Variant_Combat/`). It stays in the project until nothing uses it;
Oscar deletes it at the end. The work queue is BACKLOG.md.

## Hard rules
- Fab packs: Oscar allowed the five that are in the project since 2026-12-17 (`Content/OvergrownFactoryENV`, `BUILDINGS`,
  `AdvancedGlassPack`, `GV_FreeShrubsPack`, `Advanced_Auto_Material`). Like the pistol `M1911` (licence unknown) they are git-ignored, because the GitHub repo is
  public and their licence forbids sharing the files. Point to them from levels, Blueprints and materials. Never commit
  them, never copy or duplicate them into `Content/ThirdShift/`, and never change them.
- The Fab "Resident Horror V1" template is not used in this game. Never add it or reference it.
- "The template" in these notes means Epic's `Content/Variant_Combat/`. Never modify it, and do not
  reference its assets from new C++ or new assets. Build replacements instead.
- Never read or edit `Content/Mixamo/` (git-ignored, not ours to redistribute).
- Never run `git reset --hard`, `git clean`, a force push, or delete branches.
  Run `git push` only when an overnight run ends (see "Ending the night").
- Make one local `git commit` after each finished backlog item, so Oscar can go back to any step.
  Only commit when the project builds. Stage files by name, and never amend or rewrite old commits.
- Never run `sudo`, `pacman`, `poweroff`, `reboot`, or `systemctl` power commands.
  Run `shutdown` only as the last step of "Ending the night". If a tool is missing,
  write it under "Needs from Oscar" in NIGHT-LOG.md and move on.
- Never edit `L_Demo` or any existing level. Make new test levels named `L_Night_<Thing>`.
- Never delete anything Oscar made. If something should go, list it in NIGHT-LOG.md.
- Never reparent or rename Oscar's existing Blueprints. Write the morning steps for him instead.
- Our work goes in `Source/ThirdShift/` (C++), `Content/ThirdShift/` (assets),
  `SourceArt/` (Blender/texture/audio sources) and `Tools/` (scripts).
- `.uasset` / `.umap` are binary: you cannot read Blueprints. This file describes them.
- Keep tuning defaults: BreakIntervalMin/Max 40/70, ShiftLengthSeconds 480. Power (Oscar, 2026-12-17): BaseDrain 0.02,
  CameraDrain 0.05, BrokenPanelDrain 0.35, each closed safe door 0.2. Only broken breakers and doors should empty it.

## Overnight mode (Oscar is asleep, nobody can answer questions)
- Work through BACKLOG.md top to bottom, one item at a time. Do not ask questions. Pick the
  most reasonable option, and write the choice in NIGHT-LOG.md.
- An item is DONE only when: the editor target builds with no errors, any asset script ran
  without errors, and NIGHT-LOG.md has its entry. Mark it `[x]` in BACKLOG.md.
- If an item still fails after 3 honest fix attempts: move its unfinished files out of
  `Source/` into `Parked/<item>/` so the project still builds, mark it `[!] BLOCKED` with the
  reason, and go to the next item. Never leave the project in a non-building state.
- Before running anything that opens the Unreal editor (commandlets), check `pgrep -f UnrealEditor`.
  If Oscar's editor is open, do only C++/script work, not asset imports.
- Work in small steps so a power-off at any moment loses little. Finish writing a file before
  starting the next one.
- NIGHT-LOG.md entry for each item: what you made, files touched, design choices you made,
  and a numbered "Oscar, in the editor:" list with click-by-click steps (say Get or Set
  explicitly for Blueprint nodes). Put a short "Start here" summary at the top for the morning.

- If Oscar gives you a specific task for the night, do it first. If it is done and usage is still
  under the limit, keep going with BACKLOG.md.
- Before each new item, and between the steps of a long one, run `cat ~/.claude/overnight-usage`.
  `wrap_up=YES` means usage is at 90% or more: finish the current item, start nothing new, then end
  the night. Going a little past 90% is fine. If the item is too big to finish soon, stop at a point
  that builds and write what is left in NIGHT-LOG.md. At 98% the status line script powers the PC off.

### Ending the night
Do this when usage says `wrap_up=YES`, or when every backlog item is `[x]` or `[!] BLOCKED`:
1. Make sure the project builds, NIGHT-LOG.md is up to date, and the work is committed.
2. Run `git push origin main`. If it is rejected, never force it.
3. If the push failed, try once more, then write the reason in NIGHT-LOG.md and commit that.
   If it still has not worked, leave the PC on.
4. If the push worked and `~/.claude/overnight-armed` exists, remove that file and run `shutdown -h +2`.
   If the file does not exist, Oscar did not ask for a power-off: leave the PC on.

## Code conventions
- C++ base class holds logic; a Blueprint child holds meshes, materials, sounds and tuning.
- Tunables: `UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="ThirdShift|<Area>")`.
- Expose events Blueprint may want as `BlueprintAssignable` delegates or `BlueprintImplementableEvent`.
- Prefer collision presets over Custom collision.
- Comment the "why" for a beginner reader, not every line.
- Build: `~/Unreal/5.8.1/Engine/Build/BatchFiles/Linux/Build.sh ThirdShiftEditor Linux Development -Project="$PWD/ThirdShift.uproject" -WaitMutex -NoUBA`
  Keep `-NoUBA`: without it, builds started by Claude Code hang forever (see 0.1 in NIGHT-LOG.md).
  (engine path: adjust if different; Oscar fills in below)
  Engine path on this PC: ~/Unreal/5.8.1

## Making assets (you are allowed and expected to)
Pipeline: script → source file in `SourceArt/` → import script → `Content/ThirdShift/Generated/`.
- Meshes: Blender in the background, `blender -b -P Tools/Blender/<script>.py -- <args>`.
  Scripts build the mesh from code and export FBX to `SourceArt/Generated/Meshes/`.
  1 Unreal unit = 1 cm. Pivot at bottom center, facing +X. Add simple box collision
  (`UCX_<MeshName>` objects). Walls 300 tall, doors 100 x 210, desk 75 tall.
- Textures: Python (Pillow/numpy) procedural PNGs to `SourceArt/Generated/Textures/`
  (grime, concrete, carpet, ceiling tile, metal panel, noise masks). 1024 or 2048 px, tileable.
- Sounds: Python (numpy) synthesized 16-bit 48 kHz WAVs to `SourceArt/Audio/`: fluorescent hum,
  camera-switch static, power-down, panel-break alarm, repair beeps, 6 AM chime, room-shift
  rumble, door thud. Keep each short and loopable where it makes sense; normalize to -3 dB.
- Import into Unreal with Python commandlets (needs PythonScriptPlugin + EditorScriptingUtilities
  enabled in ThirdShift.uproject):
  `~/Unreal/5.8.1/Engine/Binaries/Linux/UnrealEditor-Cmd "$PWD/ThirdShift.uproject" -run=pythonscript -script="$PWD/Tools/Unreal/<script>.py" -unattended -nosplash -nop4`
  Import scripts must be safe to re-run (overwrite their own assets, never others).
- Materials: one master material `M_TS_Surface` (base color texture, tint, roughness, grime mask,
  emissive) built with Python `MaterialEditingLibrary`, then material instances per surface.
- Names: `SM_`, `SK_`, `M_`, `MI_`, `T_`, `SFX_`, `BP_`, `WBP_`, `L_`. Folders under
  `Content/ThirdShift/Generated/{Meshes,Materials,Textures,Audio}`.
- Look (changed 2026-12-17): realistic, like a modern game, no low-poly. A dim 1990s office/security building at night, fluorescent green-white light,
  red emergency light for the "follow the red light" rule. Keep things readable in the dark.
- Third-party art: only from `SourceArt/ThirdParty/<name>/`, which Oscar fills with CC0 or CC-BY
  files plus a LICENSE.txt. Add every CC-BY asset to CREDITS.md. From Fab only the packs named under "Hard rules". Nothing from Mixamo.
- You cannot make good character animation. For characters use Epic's Third Person content pack
  (Manny and its animations) that Oscar adds to the project. Animation Blueprint graphs are
  Oscar's job: give him C++ `UAnimInstance` variables and the steps in NIGHT-LOG.md.

## Game loop
1. Sit at the security desk, flip through cameras (A/D), E to leave.
2. Power drains over the shift; cameras and broken panels drain faster.
3. Panels break on a timer; walk there (zombies/mannequins on the way), hold E 3 s to repair.
4. Signature moment: after the repair in the Shift room the player stands in the same room, but behind the door is another
   world (forest, endless office, factory). Run from the mobs and the mini boss and find the red EXIT door. It leads back
   to the hub, and by then the Shift room has changed to another variant. There is always a way back.
5. Survive until 6 AM to win. Power out = blackout (no cameras, lights off, zombies roam,
   Supervisor spawns) but you can still win. Lose only on death.
Noise rules: gunfire and sprinting alert nearby enemies (they walk toward the sound). Gunfire does
NOT alert the Supervisor. Camera: third-person, over the shoulder when aiming (like the old guard).

## The game since 2026-12-17 (details: 5.1 to 6.6 in NIGHT-LOG.md)
- The player is `BP_NightGuard` (C++ `AGuardCharacter`). Its `ABP_NightGuard` is a copy of Oscar's `ABP_Guard`, made by
  `Tools/build_guard_anim.sh`. Keys: Q shoulder, F flashlight.
- People are real skinned bodies on Manny's skeleton: `make_people.py` (MakeHuman, CC0) → `make_patches.py` → `import_people.py`.
  The player is called Jimbo. `AShiftEnemy::Bodies` is the list of zombie bodies.
- `UBodyPartsComponent` hangs stiff models on bones (eye, skull, mannequin). Model them on Manny's standard pose.
- Safe room = security office: two `ASafeDoor` (0.2 power per second each), `ASafeRoom` calms all enemies after 5 s.
- `USuspicionComponent` on the shift manager: eye-carriers fill it, full = demi-boss, the safe room sends it away.
- `AMannequin` only moves while the player does not look at it.
- Lost places (`ALostPlace`): repairing the shift room's panel always leads there (`LostChance` 1). A copy of the room comes
  along, so only the world behind its door is different: forest, endless office, factory, arctic, pines. Mobs are 2.8 times as fast, a new one comes
  every 9 s (at most 16), and the demi-boss comes after 15 s. `Tools/Unreal/lost_places.py`. `AScatter` draws many copies; the materials of `BUILDINGS` do not work with it.
- Hills, snow, trees and weather: `Tools/terrain.py` (heights, shared by Blender and Unreal), both `make_nature.py`, `build_nature_materials.py`.
- Office furniture: `Tools/Blender/make_office.py`; labels, signs and screens: `Tools/Textures/make_products.py`.
- `Content/UnrealBucket` is a Fab pack too, with the same rules. Only its fire extinguisher is used so far.
- Models with see-through surfaces must not use Nanite (`SEE_THROUGH` in `import_meshes.py`).
- Surfaces with a photo from a pack: `PHOTO` in `build_materials.py`. Without the packs they fall back to our own textures.
- Sensors (`PawnSensor.h`) only overlap pawns. The preset OverlapOnlyPawn blocks sight and bullets, so do not use it.
- POM: surfaces in `DEPTH` in `build_materials.py`.
- Phase 8 (details in 8.1 to 8.11 of NIGHT-LOG.md): Space = jump or vault (`JumpOrVault`). The flashlight comes from a lamp on
  Jimbo's chest (`ChestLampPosition`, printed by `make_people.py` as "LAMP AT"), with a visible cone `SM_LightBeam`/`M_TS_LightBeam`.
  Health is an ECG in `GuardHUDWidget`. Bosses are dazed by headshots (`bHeadshotDazes`). Enemies have voice lists (`IdleSounds` etc.).
  Death by a monster = jump scare (`JumpScareTime`). The moving room's breaker breaks at least `MinRoomPanelBreaks` times.
  Jimbo's hair = `hair_cards()` in `make_people.py` with `T_P_HairStrands`. Snow drifts use complex collision.

- Phase 9 (details in 9.1 to 9.13 of NIGHT-LOG.md): the Supervisor follows clipboard rules (`ESupervisorMood`). Settings are a
  `USaveGame` (`UThirdShiftSettings`, slot Settings); own keys work through runtime copies of the IMCs, the controller has
  `IMC_GuardPad`/`IMC_CamerasPad`. Menus are box-free (`MakeButton`, `SetButtonText`). `UpdateLean` gives the guard weight;
  `TryVault` also climbs (up to `ClimbMaxHeight`); `UGuardAnimInstance` has foot/hand IK variables (graph is Oscar's job).
  `ASafeDoor` falls and slams (`CloseTime`). `AWeapon::LeaveHole` = bullet hole decals; `AShootableProp` = things that break
  (`BP_NightComputer`, `BP_NightWindowPane`; window walls are `SM_WallWindowFrame_200` + a pane, via `ts_level.piece`).
  A gun can be a plain model (`AWeapon::Body`, `GetModel()`): the SMG. Three slots (`GiveWeapon`, `TakeEquippedWeapon`),
  `AWeaponWall` saves to slot Armory, `AWeaponPickup`. Nights 1-7: `UNightProgress` (slot Progress), the level gets "Night=N"
  as an option, `AShiftManager::ApplyNight`. 14 shift room variants in `build_rooms.py`.
- Tests that touch save slots must put back what was there (see ArmoryTest). Delete save files that screenshots create.

## Existing Blueprints (what to port, and how they work)
- **BP_Guard** (player, child of the template's `BP_CombatCharacter`): pistol + shotgun (`S_WeaponData` array: mag, reserve,
  reload time, pellets, spread, damage, fire delay, montages), aim/sprint/holster, headshots
  (`HeadshotBones`, `CheckHeadshot`), `TryInteract` sphere trace → `BPI_Interactable::Interact`.
  Stores `CurrentInteractable` (sends `StopInteract` on E release) and `CurrentDesk`.
  `CanFire` = ammo > 0 AND not reloading AND aiming AND not at desk AND not cycling.
  Replace with C++ `AGuardCharacter` (see BACKLOG.md); do not touch the old one.
- **BPI_Interactable**: `Interact(Interactor)`, `StopInteract(Interactor)`.
- **BP_SecurityCamera**: CameraBody mesh + `View` camera, `CameraName` (Text, instance editable).
- **BP_SecurityDesk** (interactable): `Cameras` array, `CurrentCameraIndex`, `bIsViewing`,
  `ViewingGuard`, `CameraOverlay`. EnterCameras: ignore move/look input, add `IMC_Cameras`
  (priority 10), create `WBP_CameraOverlay`, ShowCamera(index) via Set View Target with Blend.
  Next/Previous wrap with modulo. ExitCameras reverses all of it. Blocked while power is out.
- **BP_ShiftManager** (one per level): Power/MaxPower 100, BaseDrain 0.15, CameraDrain 0.35,
  BrokenPanelDrain 0.3 per panel, ShiftLengthSeconds 480 (12 AM→6 AM), ElapsedTime,
  bShiftOver, bPowerOut, Seed (0 = random, else replay that run), `RepairPanels` array,
  BreakIntervalMin/Max 40/70. Tick: drain power, advance clock, update `WBP_ShiftHUD`
  (PowerBar, PowerText, ClockText). PowerOut runs once (kick player off desk; TODO lights,
  blackout spawners, Supervisor). WinShift at 6 AM. Timer breaks a random non-broken panel.
- **BP_RepairPanel** (interactable): StatusLight green/red, bIsBroken, bIsRepairing,
  RepairProgress, RepairTime 3 s; progress kept if E released, cancels beyond 250 units.
  FinishRepair → `ShiftRoomToTrigger->ShiftToRandom()` if set.
- **BP_RoomVariant** (parent): `SetVariantActive(bool)` = hidden + collision off/on.
  Children: `BP_Variant_Normal`, `BP_Variant_WrongOffice` (door sealed by DoorBlocker,
  new east door + red ExitLight, furniture on the ceiling). All variants share one transform.
- **BP_ShiftRoom** (was mid-build): `Variants` array, `CurrentVariantIndex`, `FRandomStream Stream`
  seeded from ShiftManager. ShowVariant(i): only variant i active. ShiftToRandom: pick
  random in [0, N-2], +1 if >= current (always changes), ShowVariant, then rebuild NavMesh.
- **BP_Zombie**: child of the template's combat enemy, StateTree, walk speed 75.
  Spawners: the template's spawner. Both get C++ replacements (see BACKLOG.md).
- Widgets: `WBP_ShiftHUD` (PowerBar/PowerText top-left, ClockText top-right),
  `WBP_CameraOverlay` (CameraNameText, blinking RecText).
