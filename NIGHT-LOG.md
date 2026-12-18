# Night log

## Start here
**Night of 2026-12-18** (your play test and "backlog and the character"). Builds, 29 of 29 tests pass, pushed to GitHub.
- Your screenshots: soft leak stains without seams, wooden crates instead of flat cardboard, no snow in the hallways, no aurora
  in the forest sky, the SMG now sits in Jimbo's right palm (measured), and it is hidden while holstered.
- Fab packs: many more props in the rooms (break room, office shelf, meeting room, back hall, server room) and a new
  15th shift room variant, the Parlour (UnrealBucket).
- Backlog 10.1 to 10.14 all done: rain, snow room, ice, ammo crate, memos and papers, shadow speed (VSM), more POM (tile
  grout, concrete, forest ground, snow, rock), rain rings on the pines ground.
- Jimbo: footsteps (knock on floors, crunch on snow and soil), and he feels a hit (red screen edges, a jolt, a groan).
- Your jobs are unchanged: the IK nodes in `ABP_NightGuard` (feet, hands on ledges, left hand on the SMG), and new gun
  sounds. Details at the end of this log, newest last.
- Still a question for you: where do `Pistol_Shot`, `Shotgun_Fire` and `office_Sound` come from, and what is their licence?

**Night of 2026-12-17:**
Night of 2026-12-17, Phase 9 (your list from your nap), all 13 items done, 28 of 28 tests pass:
supervisor with clipboard (9.1), arctic fixes (9.2), new menus, settings, controller and your own keys (9.3 to 9.5), weight and
leaning, climbing and IK numbers (9.6, 9.7), a heavy blast door (9.8), bullet holes and things that break (9.9), an SMG, three
guns and a weapon wall that saves (9.10, 9.11), nights 1 to 7 (9.12), ten new switch rooms (9.13).
Things only you can do: the foot IK nodes in ABP_NightGuard (steps in 9.7), and playing it by hand: sounds, the SMG held up close,
the feel of the weight. Nothing of yours was changed.

## Needs from Oscar
1. **The pistol's licence.** `Content/M1911` is not on GitHub and I do not know its licence. The game needs it now.
2. **Play it** and tell me what is too hard, too easy, too dark or too slow.
3. **Keep the Fab packs on your PC.** They may not be on GitHub, because your repo is public. A fresh download of the project
   misses them until you add them again in the launcher. You do not need to download
   anything again. Correction: I wrote that the "Misc Props" pack was missing. It is there, as `Content/UnrealBucket`, and the
   fire extinguisher in the security office now comes from it.
4. **Start level.** Do you want the game to start with the menu? The steps are in 4.3.

---

## 0.1 C++ module, plugins, .gitignore (2026-12-17)
**What I did**
- The C++ module `ThirdShift` already existed. The editor target builds with no errors.
- Turned on two plugins. `PythonScriptPlugin` lets Unreal run Python scripts, and `EditorScriptingUtilities`
  gives those scripts extra editor functions.
- Added `Parked/` to .gitignore. The Unreal build folders were already there.

**Files:** `ThirdShift.uproject`, `.gitignore`

**Choices**
- Both plugins are limited to the editor, because the finished game does not need them.

**Problem found: the build hung**
- The first build compiled and linked, then stopped forever while deleting a temporary file.
- Claude Code puts a safety check around the `rm` (delete) command. Unreal Build Accelerator (UBA) adds its own
  code to every program it starts, and the two together get stuck. Your C++ code is not the cause.
- `-NoUBA` makes Unreal compile without UBA's extra code. With it, the build finished.
- Builds you start from your own terminal do not use that safety check, so they should not need the flag.

**Oscar, in the editor:**
1. Open the project. If it offers to rebuild modules, click Yes.
2. Open Edit > Plugins and search for "Python". Python Editor Script Plugin should be ticked.

## 0.2 Folders (2026-12-17)
**What I did**
- Made `Tools/Blender`, `Tools/Unreal`, `Tools/Audio`, `SourceArt/Generated/Meshes`, `SourceArt/Audio`,
  `SourceArt/ThirdParty` and this log. `CREDITS.md` already existed, so I left it alone.

**Choices**
- Git does not store empty folders, so the empty ones hold a blank `.gitkeep` file.

**Oscar, in the editor:** nothing to do.

## 0.3 Pipeline smoke test (2026-12-17)
**What I did**
- `Tools/Blender/make_test_cube.py` builds a 100 cm cube with a collision box and saves it as an FBX.
- `Tools/Unreal/import_test_cube.py` imports that FBX, then checks the size, pivot and collision.
  It stops with an error if any of them is wrong.
- Result: 100 x 100 x 100 cm, pivot at the bottom center, 1 collision shape. I ran the import twice to confirm
  that it only overwrites its own asset.

**Files:** the two scripts, `SourceArt/Generated/Meshes/SM_TestCube.fbx`,
`Content/ThirdShift/Generated/Meshes/SM_TestCube.uasset`

**Good to know**
- The script's own messages go to `Saved/Logs/ThirdShift.log`, not the terminal. Look for `SMOKE TEST OK`.
- Axis test: I imported a lopsided box without saving it. Blender +X stays Unreal +X, and Blender +Y
  becomes Unreal -Y.
- The first import waited 30 seconds for Unreal's cache server (ZenServer), which did not start. The import
  still worked.

**Oscar, in the editor:**
1. In the Content Browser, open Content > ThirdShift > Generated > Meshes.
2. Double-click `SM_TestCube`. The size shown should be about 100 x 100 x 100.
3. In the mesh editor, turn on Show > Simple Collision. You should see a box around the cube.
4. Close it without saving. This cube is only a test, and you can delete it whenever you like.

## Checks before the overnight run (2026-12-17)
- A deliberate C++ mistake made the build fail with an error, as it should. I restored the file and it built again.
- `Makefile` and `ThirdShift.code-workspace` are now in git, as Oscar asked.
- FBX, BLEND, PNG and WAV files in `SourceArt/` now use Git LFS (`.gitattributes`).
- Epic's Manny files are in `Content/Characters/Mannequins`, so Phase 2 has what it needs.

---

## 1.1 Room variants and shift room (2026-12-17)
**What I did**
- `ARoomVariant`: one version of a room. `SetVariantActive` shows it and makes it solid, or hides it and lets things
  pass through. Separate actors attached to the room (a desk, a panel) switch with it.
- `AShiftRoom` (your empty C++ class, now filled in): `Variants`, `CurrentVariantIndex`, `ShowVariant`,
  `ShiftToRandom`, `InitializeSeed` and an `OnRoomShifted` event.
- The NavMesh (the map enemies walk on) now updates while the game runs, so enemies notice moved walls.
- `Tools/build.sh` builds the project and `Tools/run_tests.sh` runs our automated tests without opening a window.

**Files:** `RoomVariant.*`, `ShiftRoom.*`, `ThirdShift.*`, `Tests/`, `ThirdShift.Build.cs` (all in `Source/ThirdShift/`),
`Config/DefaultEngine.ini`, `Tools/build.sh`, `Tools/run_tests.sh`

**Choices**
- The names match your Blueprints, so reparenting needs as little rewiring as possible.
- Each room mixes its own name into the seed. Otherwise two shift rooms would always change in the same order.

**Tested:** 60 shifts in a row always change the room, only one variant is ever visible and solid, and the same seed
gives the same order. The NavMesh update needs a real level, so I test that in 2.5.

**Oscar, in the editor:**
1. Open `BP_RoomVariant`. Under My Blueprint > Functions, delete `SetVariantActive`. C++ has it now, and two
   functions with the same name give an error.
2. File > Reparent Blueprint > choose `RoomVariant`. Compile and Save.
3. Open `BP_Variant_Normal` and `BP_Variant_WrongOffice`, and Compile and Save each one.
4. Open `BP_ShiftRoom`. Delete the variables `Variants`, `CurrentVariantIndex` and `Stream`, the functions
   `ShowVariant` and `ShiftToRandom`, and the nodes connected to Event BeginPlay. C++ does all of that now.
5. File > Reparent Blueprint > choose `ShiftRoom`. Compile and Save.
6. In your level, select the shift room. In Details > ThirdShift > Room, fill `Variants` again with the room
   variants placed in the level. The old list is lost when its variable is deleted.
7. If a node in another Blueprint shows an error, right-click it > Refresh Nodes, then Compile.

---

## 1.2 Shift manager (2026-12-17)
**What I did**
- `AShiftManager` runs the night: power, the clock (12 AM to 6 AM), the seed and when panels break. The default
  numbers are the same as in your Blueprint.
- Other objects listen to its events: `OnPowerChanged`, `OnPowerOut`, `OnClockChanged`, `OnShiftWon`, `OnPanelBroken`.
- It gives its seed to every shift room, so one number replays the whole night.

**Files:** `ShiftManager.*`, `RepairPanel.*` (finished in 1.3), `Tests/ShiftManagerTest.cpp`, `Tests/TestWorld.h`

**Choices**
- `Seed` is what you type in, and 0 still means random. `ActiveSeed` is the seed the night really uses, and it is also
  written to the log.
- If `RepairPanels` is empty, the manager uses every panel in the level.
- Panels stop breaking after the power goes out.
- Broken panels are counted fresh each time, so there is no `BrokenCount` to keep in step.

**Tested:** drain per second, power out, the clock and winning at 6 AM, and that the same seed breaks the same panels at
the same times.

**For balancing:** if nobody repairs anything, the power runs out around 2 AM.

**Oscar, in the editor:** do this together with 1.3, because the manager needs the new panels.
1. Open `BP_ShiftManager`. Delete its functions and everything in the Event Graph, then delete its variables. C++ has them
   all. The HUD is connected again in 1.5.
2. File > Reparent Blueprint > choose `ShiftManager`. Compile and Save.
3. In the level, select the shift manager. Check that Base Drain is 0.15 and Shift Length Seconds is 480.

---

## 1.3 Interaction interface and repair panel (2026-12-17)
**What I did**
- `ISecurityInteractable` has `Interact` (E pressed), `StopInteract` (E released) and `CanInteract`. The new guard can use
  any object that has it.
- `ARepairPanel`: hold E for 3 seconds to repair. Letting go keeps the progress, and walking more than 250 cm away stops it.
  Finishing the repair changes the room set in `ShiftRoomToTrigger`.

**Files:** `SecurityInteractable.h`, `RepairPanel.*`, `Tests/RepairPanelTest.cpp`

**Choices**
- Every light inside a panel Blueprint becomes a status light (green or red), so your `StatusLight` works without nodes.
- A panel only uses Tick during a repair, so it costs nothing the rest of the night.

**Tested:** breaking, holding, letting go, walking away, finishing, the light colors and the room change.

**Oscar, in the editor:** wait until the new guard works (2.1). The new panels do not work with the old `BP_Guard`.
1. Open `BP_RepairPanel`. In Class Settings > Interfaces, remove `BPI_Interactable`. The new C++ interface uses the same
   function names, so the two would clash.
2. Delete its functions, everything in the Event Graph, and its variables. Keep the components (the body and StatusLight).
3. File > Reparent Blueprint > choose `RepairPanel`. Compile and Save.
4. In the level, select the panel in the Shift room and set `Shift Room To Trigger` again.

---

## 1.4 Security cameras and desk (2026-12-17)
**What I did**
- `ASecurityCamera`: a camera with a `CameraName`. Unreal finds the Camera component in the Blueprint by itself.
- `ASecurityDesk`: E shows the cameras, A/D switches and wraps around, E again stands up. Watching costs extra power.
  A blackout kicks the player off and the desk stays dead.

**Files:** `SecurityCamera.*`, `SecurityDesk.*`, `Tests/SecurityDeskTest.cpp`, `ThirdShift.Build.cs`

**Choices**
- The desk listens to A/D itself, so the guard does not need to know about cameras.
- An empty `Cameras` list means every camera in the level, sorted by name.

**Tested:** sitting down, switching both ways, standing up, getting control back, and the blackout.

**Oscar, in the editor:** do this together with 1.3, after the new guard works.
1. `BP_SecurityCamera`: delete the variable `CameraName`. File > Reparent Blueprint > `SecurityCamera`. Compile and Save.
   Keep the components. Then type the Camera Name again on each camera in the level.
2. `BP_SecurityDesk`: in Class Settings > Interfaces, remove `BPI_Interactable`. Delete its functions, Event Graph nodes
   and variables. Keep the components.
3. File > Reparent Blueprint > `SecurityDesk`.
4. In Class Defaults > ThirdShift > Input, set Camera Mapping Context to `IMC_Cameras`, Next Camera Action to
   `IA_CameraNext` and Previous Camera Action to `IA_CameraPrev`. Compile and Save.
5. In the level, select the desk and fill `Cameras` in the order you want.

---

## 1.5 HUD widgets (2026-12-17)
**What I did**
- `UShiftHUDWidget` shows the power and the clock by listening to the shift manager. The manager creates it by itself.
- `UCameraOverlayWidget` shows the camera name and REC. The desk creates it and removes it by itself.

**Files:** `ShiftHUDWidget.*`, `CameraOverlayWidget.*`, `WidgetLayout.h`, `Tests/WidgetTest.cpp`, and small changes in
`ShiftManager.*` and `SecurityDesk.*`

**Choices**
- Both widgets draw a plain layout of their own when no Widget Blueprint is set, so every level has a working HUD.

**Tested:** the bar, the texts and the clock follow the shift manager.

**Oscar, in the editor:** after 1.2 (HUD) and 1.4 (overlay).
1. Open `WBP_ShiftHUD`. Switch to Graph, then File > Reparent Blueprint > `ShiftHUDWidget`. The widgets must be named
   exactly `PowerBar`, `PowerText` and `ClockText`. Compile and Save.
2. Open `BP_ShiftManager` > Class Defaults > ThirdShift > HUD and set HUD Class to `WBP_ShiftHUD`.
3. Open `WBP_CameraOverlay` and reparent it to `CameraOverlayWidget`. It needs a text named `CameraNameText`. Keep your
   Blink animation and the node that plays it. Compile and Save.
4. Open `BP_SecurityDesk` > Class Defaults > ThirdShift > Desk and set Overlay Class to `WBP_CameraOverlay`.

---

## 2.1 The guard in C++ (2026-12-17)
**What I did**
- `AGuardCharacter`: walk, sprint, over-the-shoulder aim, use things with E, health and dying. It copies the speeds,
  field of view and camera distances from your `BP_Guard` (400 / 650 / 150, 90 / 70, 100 / 75).
- Sprinting makes a noise every 0.4 seconds that enemies hear up to 9 meters away.
- `UGuardAnimInstance`: gives an Animation Blueprint the variables `Speed`, `Direction`, `AimPitch`, `bIsAiming`,
  `bIsSprinting`, `bAtDesk` and `bIsDead`.
- `BP_NightGuard` in `Content/ThirdShift/Generated/Blueprints`: the guard with Manny's body and Epic's basic walk.

**Files:** `GuardCharacter.*`, `GuardAnimInstance.*`, `Tests/GuardTest.cpp`, `Tools/Unreal/create_input.py`,
`Tools/Unreal/build_blueprints.py`, `Tools/Unreal/ts_common.py`, `Tools/unreal_py.sh`

**Choices**
- It uses your existing `IMC_Guard` and `IA_` assets without changing them. I only added `IA_GuardMove`, `IA_GuardLook`
  and `IMC_GuardMove`, because your walking keys came from the template.
- Being hit while watching the cameras throws you out of them, so you can fight back.
- On death the body falls with physics.
- `BP_NightGuard` is generated: running the script again resets it. Make your own child of it before changing things.

**Tested:** using a panel and the desk, aim and sprint speeds, damage and dying. Not tested: how it feels to play.

**Oscar, in the editor:** the new guard needs an Animation Blueprint for aiming poses. Until then it only walks.
1. Content Browser > right-click > Animation > Animation Blueprint. Choose the skeleton `SK_Mannequin`, and choose
   `GuardAnimInstance` as the parent class. Name it `ABP_NightGuard`.
2. Open it. In My Blueprint, click the gear and turn on Show Inherited Variables, so you can see `Speed` and the others.
3. In the AnimGraph, drag in `BS_Idle_Walk_Run`. Drag `Speed` into the graph, choose **Get Speed**, and connect it.
4. Add a Blend Poses by Bool node. Connect **Get bIsAiming** to Active Value, `MF_Pistol_Idle_ADS` to True Pose and the
   walk to False Pose. Connect the result to Output Pose. Compile and Save.
5. Make a Blueprint child of `BP_NightGuard` named `BP_MyGuard`. Select Mesh and set Anim Class to `ABP_NightGuard`.

---

## 2.2 Weapons (2026-12-17)
**What I did**
- `FWeaponData` holds the numbers of a gun. `AWeapon` shoots, spreads pellets, reloads and makes the noise of a shot.
- The guard can carry guns, switch with 1 and 2, aim, fire, reload, and puts the gun away after 30 seconds without aiming.
- `UGuardHUDWidget` shows ammo, health, the aiming cross and an [E] hint when there is something to use.
- `BP_NightPistol` and `BP_NightShotgun` have the numbers, effects and sound from your `BP_Guard`.

**Files:** `WeaponData.h`, `Weapon.*`, `GuardHUDWidget.*`, changes in `GuardCharacter.*`, `Tests/WeaponTest.cpp`,
`Tools/Unreal/build_blueprints.py`

**Choices**
- Pistol and shotgun are the same class with different numbers, so a new gun needs no new code.
- Pulling the trigger on an empty gun reloads it.
- A shot is heard up to 35 meters away. The noise has the tag `Gunfire`, so the Supervisor can ignore it later.
- The guns are invisible until 3.5 makes their models. Both use your pistol sound for now.
- The fire and reload montages are empty, because they need a Slot in an Animation Blueprint, and that is your part.

**Tested:** ammo, fire delay, hits, reloading, shell-by-shell loading, switching and holstering.

**Oscar, in the editor:** optional, once you have `ABP_NightGuard` from 2.1.
1. In its AnimGraph, add a Slot 'DefaultSlot' node just before Output Pose. Compile and Save.
2. Open your pistol Blueprint > Class Defaults > ThirdShift > Weapon and set Fire Montage to `MM_Pistol_Fire_Montage`.

---

## 2.3 Enemy and its AI (2026-12-17)
**What I did**
- `AShiftEnemy` is the body: health, headshots, a swing with a short warning, dying with physics.
- `AShiftEnemyController` is the brain. It is always in one of three states:
  - Wander: strolls near its starting place.
  - Investigate: walks to a noise, or to where it last saw the player, and searches for 4 seconds.
  - Chase: walks to the player and attacks in range.
- `BP_NightEnemy` is the enemy with Manny's body and Epic's attack animations.

**Files:** `ShiftEnemy.*`, `ShiftEnemyController.*`, `Tests/EnemyTest.cpp`, `Tools/Unreal/build_blueprints.py`

**Choices**
- Walking and chasing are both at 75, like your zombie. `ChaseSpeed` is separate, so you can make chases faster.
- 6 health: three pistol shots to the body, or one headshot. I could not read your zombie's health from the template.
- An attack hits for 20, half a second after the swing starts. Stepping back in time saves the player.
- `IgnoredNoises` makes an enemy deaf to certain noises. The Supervisor will get `Gunfire` there.
- I wrote the AI in C++ instead of a StateTree, because a StateTree is an asset that only you can edit in the editor.

**Tested:** hearing, hearing range, ignored noises, seeing, chasing, attacking, headshots, and stopping when the guard dies.

**Oscar, in the editor:** nothing needed. To tune it, make a Blueprint child of `BP_NightEnemy` and change Class Defaults.

---

## 2.4 Enemy spawner (2026-12-17)
**What I did**
- `AEnemySpawner` makes enemies appear on a timer, when the guard walks into a Trigger Box, and more of them in a blackout.

**Files:** `EnemySpawner.*`, `Tests/SpawnerTest.cpp`

**Choices**
- At most 2 living enemies per spawner, a new one every 45 seconds. In a blackout: 2 extra at once, then every 15 seconds.
- Nothing appears while the player is within 7 meters, so enemies never pop up in plain sight.

**Tested:** the timer, the limit, replacing dead enemies, and the blackout.

**Oscar, in the editor:** to place one, drag `EnemySpawner` from Place Actors (search for it) onto the floor and set
Enemy Class to `BP_NightEnemy`. For a trigger, place a Trigger Box and choose it in the spawner's `Trigger` field.

---

## 2.5 Game mode and the first playable level (2026-12-17)
**What I did**
- `AThirdShiftGameMode`: 6 AM wins, dying loses, and the night starts again after 6 seconds.
- `L_Night_Systems`: a playable level made of plain boxes, with a desk, 2 cameras, 3 panels, a shift room with 2 variants
  and an enemy spawner.
- More Blueprints in `Generated/Blueprints`: `BP_NightPanel`, `BP_NightCamera`, `BP_NightDesk`, `BP_NightGameMode`,
  `BP_NightVariant_Normal` and `BP_NightVariant_Wrong`.
- `Tools/screenshot.sh` takes pictures of a level without opening a window. I use it to check how things look.

**Files:** `ThirdShiftGameMode.*`, `Tests/LevelTest.cpp`, `Tests/ScreenshotTool.cpp`, `Tools/Unreal/build_systems_level.py`,
`Tools/screenshot.sh`, `Tools/contact_sheet.py`, `Config/DefaultEngine.ini`, `Content/ThirdShift/Maps/L_Night_Systems`

**A real bug I found this way:** enemies could not walk through doors. Unreal's NavMesh grid is too coarse for a 100 cm
doorway, so it treated every door as a wall. I made the grid finer in `Config/DefaultEngine.ini`. Your own levels get
this too, after Build > Build Paths.

**Choices**
- The camera's exposure is fixed in this level. Otherwise Unreal brightens dark rooms, and night looks like day.
- Ceiling lights have the tag `ShiftLight`, so the blackout (4.1) can find them.

**Tested:** an automated test plays the level. It repairs the panel, sees the room change, checks that the old door is a
wall and that there is still a way back, and that an enemy walks to a noise. It cannot tell whether the game is fun.

**Oscar, in the editor:**
1. Open `Content/ThirdShift/Maps/L_Night_Systems` and press Play.
2. Keys: WASD, mouse, Shift to sprint, E to use, right mouse to aim, left mouse to shoot, R, 1 and 2. At the desk: A/D.
3. To see the room change, wait until the panel in the far room turns red (up to 70 seconds), then hold E on it.

---

## 3.1 Room kit (2026-12-17)
**What I did**
- A Blender script makes the pieces of a room: `SM_Wall_100`, `_200` and `_400`, `SM_WallDoor_200`, `SM_Door`,
  `SM_DoorBlocker`, `SM_Floor_200`, `SM_Ceiling_200`, `SM_CeilingLight`, `SM_ExitLight` and `SM_Baseboard_200`.
- `Tools/Unreal/import_meshes.py` imports every model and checks its size, position, surfaces and collision.

**Files:** `Tools/Blender/ts_blender.py`, `Tools/Blender/make_room_kit.py`, `Tools/Unreal/import_meshes.py`,
`SourceArt/Generated/Meshes`, `Content/ThirdShift/Generated/Meshes`

**Choices**
- Everything fits a 100 cm grid. In the editor, set the grid snap to 100 and the pieces click together.
- The pivot is at the bottom center, with two exceptions that are easier to place: a floor's pivot is on top, and ceiling
  pieces have theirs where they touch the ceiling.
- `SM_DoorBlocker` also hides the metal door frame, so it looks as if there never was a door.
- The Blender scripts use Unreal's directions, and one shared file does the mirroring. No script has to think about it.

**Oscar, in the editor:** look at the pieces in `Content/ThirdShift/Generated/Meshes`. Their materials come in 3.3.

---

## 3.2 Props (2026-12-17)
**What I did**
- Ten models: security desk, office chair, CRT monitor, keyboard, filing cabinet, office desk, water cooler, wall clock,
  security camera and repair panel.

**Files:** `Tools/Blender/make_props.py`, and the same mesh folders as 3.1

**Choices**
- The front of every prop looks along +X. Things on a wall have their pivot where they touch the wall.
- The repair panel has a lamp that the game will turn green or red. Hang the panel with its middle at a height of 140.
- The clock has stopped at two minutes to three.

**Oscar, in the editor:** nothing to do. To change a model, edit the script, run it, then run `import_meshes.py`.

---

## 3.3 Textures and materials (2026-12-17)
**What I did**
- A Python script draws 16 textures from math: paint, concrete, carpet, ceiling tiles, metal, wood, fabric, warning
  stripes and grime. It also checks that they repeat without a visible edge.
- `M_TS_Surface` is the master material: one recipe with open settings (texture, tint, roughness, grime, glow).
  27 material instances (`MI_TS_Wall`, `MI_TS_Metal` and so on) fill in those settings.
- New C++ class `AShiftLight`: a ceiling lamp that can be switched off and can flicker. `BP_NightCeilingLight` uses it.
- The lamp on a repair panel now glows green or red itself, not only the light next to it.
- The test level `L_Night_Systems` is now built from the room kit and the props instead of grey boxes.

**Files:** `Tools/Textures/make_textures.py`, `Tools/Unreal/build_materials.py`, `Tools/Unreal/ts_kit.py`,
`Tools/Unreal/build_blueprints.py`, `Tools/Unreal/build_systems_level.py`, `Source/ThirdShift/ShiftLight.*`,
`Source/ThirdShift/SurfaceGlow.h`, `Source/ThirdShift/RepairPanel.cpp`, `SourceArt/Generated/Textures`,
`Content/ThirdShift/Generated/{Textures,Materials,Blueprints}`

**Choices**
- The textures are almost grey on purpose. The color comes from the tint, so one paint texture serves many surfaces.
- A surface named `Wall` in Blender gets `MI_TS_Wall` in Unreal automatically.
- I fixed two mistakes in my models from 3.1 and 3.2: the EXIT letters were inside out, and the clock ran backwards.

**Tested:** all 15 tests pass, and I looked at screenshots of the level.

**Oscar, in the editor:**
1. Open `Content/ThirdShift/Maps/L_Night_Systems` and press Play.
2. Too dark or too bright? Open `BP_NightCeilingLight`, click the `Light` component and change Intensity (now 4000).
3. To change a color, open an instance such as `MI_TS_Wall` and change Tint. If you run `build_materials.py` again it
   puts my values back, so copy a color you like into that script.

---

## 3.4 Sounds (2026-12-17)
**What I did**
- A Python script makes nine sounds from math: lamp hum, camera static, power-down, panel alarm, repair beep, repair done,
  6 AM chime, room rumble and door thud. All are 16-bit, 48 kHz, with the loudest point at -3 dB.
- The game plays them. The panel, desk, shift manager, shift room and ceiling lamp each have sound settings now.
- New Blueprints `BP_NightShiftManager` and `BP_NightShiftRoom` hold the sounds for those two classes.

**Files:** `Tools/Audio/make_sounds.py`, `Tools/Unreal/import_audio.py`, `Tools/Unreal/build_blueprints.py`,
`SourceArt/Audio`, `Content/ThirdShift/Generated/Audio`, and the C++ of `RepairPanel`, `SecurityDesk`, `ShiftManager`,
`ShiftRoom`, `ShiftLight`

**Choices**
- No Sound Cues. Each sound is played one way, so a cue would only add a step. How far a sound carries is set by three
  shared attenuation assets: `SA_TS_Near`, `SA_TS_Room` and `SA_TS_Far`.
- The panel alarm carries far, so you can hear from the desk which way to go.
- The door thud comes 1.8 seconds after the room changed (`DoorSoundDelay`).

**Tested:** the script checks length, loudness and clicks, and the level test checks that every sound is set.
**Not tested:** I cannot hear. Please judge the sounds and volumes by ear.

**Oscar, in the editor:**
1. Open `Content/ThirdShift/Generated/Audio` and press the play button on each `SFX_` sound.
2. Too loud or too quiet? Change the volume in the `SOUNDS` list in `Tools/Unreal/import_audio.py` and run it again.

---

## 3.5 Pistol and shotgun (2026-12-17)
**What I did**
- Two low-poly models, `SM_Pistol` and `SM_Shotgun`, with the pivot in the grip and a `Muzzle` socket at the barrel.
- `BP_NightPistol` and `BP_NightShotgun` use them.

**Files:** `Tools/Blender/make_weapons.py`, `Source/ThirdShift/GuardCharacter.*`, `Content/ThirdShift/Generated/Meshes`

**Choices**
- Our guns point along +X, but Manny's hand expects +Y. The guard has a new setting `WeaponRotation` that turns them.

**Tested:** I looked at screenshots of both guns in the hand.
**Not finished:** the arms still move as if the hand were empty. That needs your Animation Blueprint (see 2.1).

---

## 3.6 Four room versions (2026-12-17)
**What I did**
- **Normal:** a boring office. The way out is in the west wall.
- **Wrong office:** the same office upside down, with carpet above and the ceiling lamp on the floor. Way out: east.
- **Forest:** dead trees grow through the office ceiling. One desk is left, with its monitor on. Way out: north, left.
- **Plant room:** concrete, tanks, pipes, valves and steam. Way out: north, right.
- Each has its own level to look at: `L_Night_Room_Normal`, `_WrongOffice`, `_Forest` and `_PlantRoom`.

**Files:** `Tools/Blender/make_room_props.py`, `Tools/Unreal/build_rooms.py`, `Tools/Unreal/ts_level.py`,
`Tools/Unreal/build_materials.py` (steam), `Content/ThirdShift/Generated`, `Content/ThirdShift/Maps/L_Night_Room_*`

**Choices**
- Each version is now a whole room with its own floor, ceiling, walls and lights, so the forest can have soil.
- Every way out has a red EXIT light, also in the normal room. That teaches the rule before it matters.
- The way out is in a different place in every version, so it always moves.
- `SourceArt/ThirdParty` is empty, so the trees are made in Blender.
- I rebuilt `BP_NightVariant_Normal` and `BP_NightVariant_Wrong` (mine, from 2.5). Your `BP_Variant_*` are untouched.

**Oscar, in the editor:**
1. Open each `L_Night_Room_` level and press Play to walk through the room.
2. To use one in your own level: drag the `BP_NightVariant_...` Blueprints in, give all of them the same Location, drag
   in `BP_NightShiftRoom`, and add them to its `Variants` list.
3. The walls around it need openings where the doors are: the middle of the west and east walls, and on the north wall
   200 to the left and right of the middle.

---

## 4.2 Escape corridor (2026-12-17)
I did this one before 4.1, because the corridor and the doors of the rooms depend on each other.

**What I did**
- `L_Night_Systems` has a corridor around the back of the shift room. The east and north doors lead into it.
- Red signs show the way: above the door, at the corner, and at the end near the hub.
- `BP_NightExitSign` is the sign with its red light. A blackout will not switch it off.

**Files:** `Tools/Unreal/build_systems_level.py`, `Tools/Unreal/build_blueprints.py`, `Source/ThirdShift/Tests/LevelTest.cpp`

**Choices**
- The panel in the shift room now hangs on the south wall, the only wall that never has a door. While repairing, the
  player cannot see any door, so the change happens out of sight.

**Tested:** all 15 tests pass. The level test now walks from the panel back to the hub in all four rooms.

**Oscar, in the editor:** play `L_Night_Systems`, repair the panel in the shift room, then turn around.

---

## 4.1 Blackout (2026-12-17)
**What I did**
- When the power reaches zero, every actor with the tag `ShiftLight` goes dark: our lamps, normal lights and monitors.
  The desk throws the player out and its screens go black. The spawners already sent more enemies since 2.4.
- 20 seconds later the shift manager fires the event `OnSupervisorSpawn`. There is no Supervisor yet.

**Files:** `Source/ThirdShift/ShiftManager.*`, `ShiftLight.*`, `SurfaceGlow.h`, `SecurityDesk.cpp`,
`Tests/ShiftManagerTest.cpp`, `Tools/Unreal/build_blueprints.py`, `Tools/Unreal/build_systems_level.py`

**Choices**
- The red EXIT lights and the panel lights stay on, so "follow the red light" also works in the dark.
- The office was completely black without power, and you can still win then. So I added `BP_NightEmergencyLight`: a weak
  amber lamp that only comes on in a blackout.

**Tested:** a new test, 16 of 16 pass, and screenshots of the dark level.

**Oscar, in the editor:**
1. To see a blackout fast: in `L_Night_Systems`, click `ShiftManager`, set Power to 2 and press Play.
   Set it back to 100 afterwards.
2. For your own lights: click the light, search for "tags" in Details, open Actor > Tags, press + and type `ShiftLight`.
3. When you have a Supervisor: open the Level Blueprint, click `ShiftManager` in the level, then right-click in the graph
   and choose "Add On Supervisor Spawn". Connect it to Spawn Actor from Class.

---

## 4.3 Menus (2026-12-17)
**What I did**
- **Main menu** in its own level `L_Night_MainMenu`, with the guard's desk in the background. You can type a seed there.
- **Pause** with Escape or P. It shows the seed of this night.
- **Win and lose screens** with NEW NIGHT, SAME NIGHT AGAIN (the same seed) and MAIN MENU.
- They replace the plain message and the automatic restart from 2.5.

**Files:** `Source/ThirdShift/MenuWidget.*`, `MainMenuGameMode.*`, `ThirdShiftPlayerController.*`, `ThirdShiftGameMode.*`,
`ShiftManager.cpp`, the tests, `Tools/Unreal/build_menu_level.py`, `Content/ThirdShift/Maps/L_Night_MainMenu.umap`

**Choices**
- Like the HUD, each menu builds a plain layout by itself. You can replace any of them with a Widget Blueprint.
- Inside the editor, Escape stops Play. Use P there.
- I did not change which level the game starts with, because that is your setting (`L_Test` now).

**Tested:** 16 of 16 tests pass. The level test pauses, dies, and starts the same night again with the same seed.
I looked at screenshots of all four menus.
**Not tested:** clicking the buttons with a real mouse.

**Oscar, in the editor:**
1. Open `L_Night_MainMenu`, press Play and click START SHIFT. Try every button once.
2. To start the game with the menu: Edit > Project Settings > Maps & Modes, and set Game Default Map to
   `L_Night_MainMenu`.
3. For a nicer pause menu: right-click in the Content Browser > User Interface > Widget Blueprint, and choose
   `PauseMenuWidget` as the parent. Name the buttons `ResumeButton`, `RestartButton` and `MainMenuButton`, and the texts
   `TitleText` and `InfoText`. Then make a Blueprint child of `ThirdShiftPlayerController`, set your widget as its
   Pause Menu Class, and choose that controller in the game mode.

---

## Later list: Supervisor (2026-12-17)
**What I did**
- `ASupervisor`, with the Blueprint `BP_NightSupervisor`: a tall faceless figure in a dark suit. He appears 20 seconds
  after the power goes out, at the spawner farthest from the player.
- The normal enemies are now grey and dirty. Before, they looked exactly like the white guard.

**Files:** `Source/ThirdShift/Supervisor.*`, `ShiftManager.*`, `ShiftEnemy.*`, `Tests/EnemyTest.cpp`, `Tests/LevelTest.cpp`,
`Tools/Unreal/build_blueprints.py`, `Tools/Unreal/build_materials.py`

**Choices (these are my ideas, so change them as you like)**
- Bullets cannot kill him. After 14 damage he stands still for 6 seconds: three headshots or seven body shots.
- Gunfire does not attract him, as your rules say. But every 8 seconds he walks to where the player is at that moment.
- He chases at 330. The guard walks at 400, so you can escape if you keep moving.
- One hit does 45 damage.

**Tested:** 17 of 17 tests pass. In the real level he comes in the blackout and fits through a doorway.

**Not done from this list:** the mannequin and the eye-carriers, see "Needs from Oscar".

**Oscar, in the editor:** open `BP_NightSupervisor`, click Class Defaults and search for "Supervisor" to change the numbers.

---

## 5.1 The guard works like BP_Guard (2026-12-17)
**Can the game just use BP_Guard?** Not directly. It is built on the Combat template, and the new desk, panels and
enemies cannot talk to it. But everything you made inside it can be used, and now is.

**What I did**
- Read every Blueprint, Animation Blueprint and input file of yours as text (nothing was changed) and copied the logic.
- `ABP_NightGuard` is a copy of your `ABP_Guard`. Its graph is yours. Only the questions to `BP_Guard` ("are you aiming?")
  now go to the C++ class `UGuardAnimInstance`.
- Your gun models, holster sockets, fire and reload montages, empty cases, reticle and the ammo counter next to the gun.
- Your numbers: zoom in 0.2 s, shoulder offset 40, how fast the guard starts, stops and turns, and headshots that
  forgive a near miss of 15 cm.
- **Q** switches the shoulder (new: `IA_SwitchShoulder`, in `IMC_GuardMove`).

**Files:** `GuardCharacter.*`, `GuardAnimInstance.*`, `Weapon.*`, `WeaponData.h`, `GuardHUDWidget.*`,
`Tools/Unreal/build_guard_anim.py`, `Tools/Unreal/build_blueprints.py`, `Tools/Unreal/create_input.py`

**Good to know**
- Changed something in `ABP_Guard`? Close the editor and run `Tools/build_guard_anim.sh` to make the copy again.
- The pistol model is in `Content/M1911`, which git ignores. On another PC the pistol would be invisible.
- Not copied: your E key looked 150 cm ahead of the body. The C++ guard uses what is in the middle of the screen.

---

## 5.2 The zombie works like BP_Zombie (2026-12-17)
- `BP_NightEnemy` now walks with your `ABP_Zombie` and has the 5 health and speed 75 of `BP_Zombie`.
- Its brain stays in C++, because `ST_Zombie` only runs on the template's enemy.
- The zombie animations are in `Content/Mixamo`, which git ignores. On another PC the zombie would not move its legs.

---

## 5.3 to 5.10 The big update (2026-12-17)
All of it is in `L_Night_Systems`. Open it and press Play.

**The office is your safe room**
- The building is about three times as big: security office, archive, break room, meeting room and server room are new.
- You start in the security office. Its two doors have a button. Closed doors cost 0.1 power per second each (the normal
  drain is 0.15). After 5 seconds with both doors closed, every enemy forgets you and the suspicion is zero.
- If an enemy is inside with you, it does not count. In a blackout the doors open and stay open.
- The ammo box stands in the office.

**Enemies**
- Eye-carrier: does not hurt you. While it sees you the suspicion goes up by 12 per second, and 100 is full.
- Demi-boss (skull): comes when the suspicion is full and hunts you until you are safe in the office.
- Mannequin: only moves when you do not look at it. `Freezes When Watched` in `BP_NightMannequin` switches that off.

**Lost places**
- Repairing the panel in the shift room changes the room as before. Half of the time you also end up in a forest, an
  endless office or a parking garage. Find the door with the red EXIT sign. It stands in one of four spots.
- The night goes on while you are there: power drains and panels break.

**Looks**
- Your guard has a uniform and a face. The name tag says OSCAR.
- POM on the painted blocks, bricks, bark, forest floor and asphalt: depth that you can see when you walk past.
- Muzzle flashes, a flashlight (F), notes on the walls and seven new sounds.

**Choices I made**
- The wooden mannequin is our own model. Your download "Woody Boy" is **not CC0**: its licence file says CC-BY 3.0, by
  jgilhutton. You may use it if you credit that name. Its file could not be fully inspected in this session, so I did not use it.
- The skull file is 66 MB, so the .blend files are not in the project. `Tools/Blender/convert_downloads.py` reads them
  from your Downloads folder. Keep them somewhere safe.
- The uniform is made of stiff parts on Manny's bones, like an old PlayStation game. A real skinned body needs weight painting.

**Tested:** 21 of 21 tests pass. They walk to every panel and to every exit of every lost place, and check the doors.
Pictures were taken of all rooms. **Not tested:** how it feels to play, and the frame rate. The level has many lamps
now. If it is slow, tell me and I will measure it.

**Oscar, in the editor:**
1. Open `Content/ThirdShift/Maps/L_Night_Systems` and press Play.
2. To see the lost places more often: click `ShiftRoom` in the Outliner and set `Lost Chance` to 1.
3. Door cost: `BP_NightShiftManager`, Class Defaults, `Door Drain`. Seconds until safe: `SafeRoom` in the level, `Calm Time`.
4. Eye-carrier speed of suspicion: `BP_NightEyeCarrier`, `Suspicion Per Second`.
5. Want to change the level by hand? First save it under another name: running the level script again rebuilds it.

## 6.1 to 6.6 Your feedback (2026-12-17)
All of it is in `L_Night_Systems`.

**6.1 The doors**
- Why enemies stayed outside: each door has an invisible box that checks if somebody stands under it. That box also blocked
  sight and bullets, so they could not see you in the office. Eye-carriers also stopped in the doorway and blocked it.
- The bump was the camera, not your body: it hangs 40 cm over the shoulder and hit the door frame. Now it moves in behind your
  back when there is little room, and slides out again after it.
- A new test walks you and zombies through both doors and measures the camera.

**6.2 Realistic people**
- Jimbo, three kinds of zombies, the Supervisor, the skull boss and the eye-carrier are real bodies that bend with the bones.
  They come from MakeHuman (free, CC0). Cap, belt, radio and patches are ours.
- Two new materials: `M_TS_Skin` lets light shine into the skin, and `M_TS_Person` is for clothes. Both have the settings
  Dirt, Blood and Dead.
- The wooden mannequin kept its own model. It is supposed to look like wood.

**6.3 and 6.4 The screen**
- Alert at the top: BREAKER DOWN - REPAIR, with the place and the camera number. It blinks when it is new.
- The ammo counter hangs 35 pixels next to the barrel, on the side where you look past Jimbo (also after Q).

**6.5 The building**
- Suspended ceilings, cracked floor tiles, plaster, worn metal, cubicle walls and things in the corridors from your packs.
- Breaker boxes: the MAIN SUPPLY cabinet. The door hangs open while it is broken, so you see the switches and the wires.
- Servers: three kinds of racks from our own script, with drives, switches, patch cables and lamps. Cable trays above them.
- Windows between the hub, the office, the break room and the meeting room. You can see through the glass, but zombies do not,
  and it stops bullets.

**6.6 The switch**
- You repair the panel and nothing seems to happen: it is the same room. But behind the door is a forest, an endless office
  or an old factory. Zombies there walk twice as fast and keep getting your position, and the skull boss comes after 20 seconds.
- The red EXIT door brings you to the hub. It stands in one of four spots. After that the real room has changed as well.
- The factory replaces the parking garage.

**Tested:** 22 of 22 tests pass, including a walkable path to every exit. I looked at pictures of every place, and measured
8 to 10 milliseconds per frame on your PC at 1920 x 1080 (about 100 frames per second).
**Not tested:** playing it by hand, and the sound. The chase may be too hard or too easy.

**Oscar, in the editor:** (numbers you may want to change)
1. Open `Content/ThirdShift/Maps/L_Night_Systems` and press Play. The first start takes a while: Unreal prepares the materials.
2. The chase: open `BP_NightLostPlace`, Class Defaults, `Boss Delay`, `Hurry Factor` and `Hunt Interval`.
3. Not every time a lost place: click `ShiftRoom` in the Outliner and set `Lost Chance` to 0.5.
4. The counter at the gun: `BP_NightGuard`, Class Defaults, `Ammo Counter Offset`.
5. More or less blood: `Content/ThirdShift/Generated/People/Materials`, open a `MI_P_Zombie...` and change `Blood`.

## 7.1 to 7.6 Your second feedback (2026-12-17)
**What I did**
- **7.1 Breaker.** A broken breaker makes an electric buzz with crackles. You hear it from about 27 metres, and it gets louder as you
  come closer. Its lamp flickers until you repair it.
- **7.2 Flashlight.** Much brighter, wider and further. It dims itself close to a wall, or the wall would turn pure white.
- **7.3 New lost places.** Arctic: snowfall, northern lights, a frozen lake and a small station. Pines: a dark spruce forest in the
  rain with thunder, lightning and a camp. Both have an ammo box. The forest, the endless office and the factory are still there, so
  there are five. Every place has several spots for the EXIT door.
- **7.4 Angrier mobs.** In a lost place they move 2.8 times as fast, attack sooner again and notice you every 3 seconds. A new one
  arrives every 9 seconds, up to 16 at once. The demi-boss comes after 15 seconds instead of 20.
- **7.5 Office things.** Two vending machines with a glass front, lit signs and real products on the shelves (cans, bottles, chips, bars,
  all with invented brands), a keypad and price tags. A water cooler with a see-through bottle, taps and cups. New desks, chair,
  cabinets, monitors with a readable screen, keyboard, phone, mug, paper tray and bin. The machines light the room, and go dark in a blackout.
- **7.6 Jimbo.** An older, rougher face with stubble, pores and wrinkles. A duty vest with a zip, pouches and a radio with a microphone and
  an earpiece. A proper cap with seams, gloves, boots, cargo pockets and a belt with pouches. The zombies got pores and wrinkles too.

**Files:** `RepairPanel`, `GuardCharacter`, `LostPlace`, `Scatter` and `SurfaceGlow` in `Source/ThirdShift/`. New scripts: `Tools/terrain.py`,
`Tools/Textures/make_nature.py` and `make_products.py`, `Tools/Blender/make_nature.py` and `make_office.py`,
`Tools/Unreal/build_nature_materials.py`. Jimbo is in `Tools/Blender/make_people.py`.

**Choices**
- All models keep their old names and sizes, so every level got the new ones by itself.
- Only shirt that you can see is kept. Under the vest it is cut away, so it cannot poke through when he moves.
- Models with glass do not use Nanite (Unreal's automatic detail system), because it cannot draw glass.

**Tested:** the project builds, all 22 automatic tests pass, and I looked at screenshots. A picture takes 5 to 11 ms at 1280 x 720 or a bit larger,
so about 90 to 180 per second on your PC. **Not tested:** playing by hand, how the sounds sound, and how the lightning looks.

**Oscar, in the editor:**
1. Open `L_Night_MainMenu`, press Play and wait for a breaker to fail. Walk toward it with your sound on.
2. Too loud or too quiet? Open `Content/ThirdShift/Generated/Audio/SA_TS_Breaker` and change the distances.
3. Flashlight: open `BP_NightGuard`, click Class Defaults and change Flashlight Brightness.
4. Lost places too hard? Open `BP_NightLostPlace`, click Class Defaults and change Reinforce Interval, Max Enemies, Hurry Factor
   and Boss Delay. Higher Reinforce Interval and Boss Delay make it easier.


## 8.1 to 8.11 Your third play test (2026-12-17)
**What I did**
- **8.1 Power and the hum.** The power now drains super slowly by itself: 0.02 per second, so a whole night costs about 10%.
  Cameras cost 0.05 per second. What really empties it: each broken breaker (0.35 per second) and each closed office door
  (0.2 per second). The fluorescent hum of the ceiling lamps is gone. The crackle of a broken breaker stays, but its hum is much
  softer.
- **8.2 The moving room.** Its breaker breaks at least 3 times a night, spread over the shift. When the shift manager picks a breaker,
  the moving room's breaker is also 3 times as likely as any other.
- **8.3 Chest lamp.** Jimbo has a small lamp clipped to his right vest strap. The light comes from there and points where his body
  faces, turned up to 70 degrees toward where you look. It starts 75 cm in front of him, so his hands, his gun and his own chest can
  no longer block it. It also works right away while you aim. The lamp's glass glows when it is on, and you see a soft cone of
  light in the air (it fades when the camera is inside the cone).
- **8.4 Jump and vault.** Space jumps. In front of something between 30 and 140 cm high (a crate, a desk, a fence), Space vaults over
  it, or climbs on top if there is no room behind it. He also walks up steeper hills now (52 degrees instead of 45) and steps over
  things up to 50 cm. The snow drifts in the arctic are now solid: you walk over them instead of through them.
- **8.5 Winning.** At 6 AM the screen fades to black, stays black for 2 seconds, then shows "6 AM", then "YOU WON", then the buttons.
- **8.6 Heart monitor.** Top left, like Resident Evil: a green beating line (FINE). After enough hits it turns yellow (CAUTION) and beats
  faster, then red (DANGER). When you die it goes flat with a long beep.
- **8.7 Sounds.** All made from math like the others: a sharp pistol shot and a heavy shotgun blast with a pump, each with the echo of
  the room. Panting when you sprint for more than 5 seconds. A jump and a landing. Monsters moan while they walk, growl when they
  see you, snarl when they bite, grunt when hit, and rattle when they die. The bosses use the same voices deeper, and roar.
  Your `SW_PistolShot` is still in the project, just no longer used.
- **8.8 Bosses.** A headshot no longer kills the supervisor or the demi-boss. It dazes him: he staggers, holds his head and groans
  for a while, and you can run.
- **8.9 Jump scare.** When something kills you, the camera flies into its face and shakes, there is a scream, then black and the
  flat line. Then the end screen.
- **8.10 Ammo.** The ammo box in the office is now a steel locker on the wall, its door open, with boxes of .45 rounds and shotgun
  shells on its shelves, a warning sticker and a sign-out sheet on the door (read the last line). In the lost places it is an army
  ammo can with its lid open.
- **8.11 Hair.** Jimbo's hair has about 2000 small see-through strips on top of it, each a bunch of single hairs. It is no longer a
  smooth helmet.

**Files:** `GuardCharacter`, `GuardHUDWidget`, `MenuWidget`, `ShiftEnemy`, `ShiftManager`, `Supervisor` and `ThirdShiftGameMode` in
`Source/ThirdShift/`, and three tests. Sounds: `Tools/Audio/make_sounds.py`. Models: `make_office.py` (locker, can, light cone) and
`make_people.py` (lamp, hair). Textures: `make_products.py` (ammo labels), `make_patches.py` (hair strands).
Unreal: `build_blueprints.py`, `build_materials.py`, `build_nature_materials.py`, `create_input.py`, `import_audio.py`,
`import_meshes.py`, `import_people.py`, `build_systems_level.py`, `lost_places.py`.

**Choices**
- Three tests checked the old numbers (power drain, the lamp hum, and when a blackout starts). I changed them to the new numbers you asked for.
- The vault uses Manny's jump animation, so it looks like a jump over the thing, not a real vault. A real vault animation needs one from you.
- One commit for all of 8.1 to 8.11, because most of them change the same files.

**Tested:** the project builds, all 22 automatic tests pass, and I looked at screenshots of the chest lamp, the locker, the hair, the
heart monitor, the black win screen and the flat line. A picture takes 6 to 13 ms. **Not tested:** the jump and vault by hand, the jump
scare (it needs a real monster to kill you), the daze, and how the sounds sound.

**Oscar, in the editor:**
1. Jump too high or too low? Open `BP_NightGuard`, click Class Defaults, find Character Movement and change Jump Z Velocity (450).
2. The vault heights are under ThirdShift|Vault in the same Class Defaults: Vault Min Height, Vault Max Height, Vault Time.
3. Light cone too strong? Open `Content/ThirdShift/Generated/Materials/MI_TS_LightBeam` and lower Bright (0.35).
4. Monster voices too loud? Open `Content/ThirdShift/Generated/Audio/` and change the Volume of the `SFX_Zombie_` sounds.
5. Power: `BP_NightShiftManager`, Class Defaults: Base Drain, Camera Drain, Broken Panel Drain. Doors: `BP_NightSafeDoor`, Power Drain.


## 9.1 The supervisor and his clipboard (2026-12-17)
**What I did**
- The supervisor (the old man in the suit) holds a clipboard in his left hand and a click pen in his right, both up in front of
  his face.
- **Hands up (writing):** every click of the pen (you hear it from far away) he takes one quick step toward you, and then stands
  still. The clicks slowly come faster, like Baldi. If he reaches you, he hits you.
- **Shoot him while his hands are up** and he roars and runs at you at full speed (540, faster than your walk, slower than your sprint).
  Shut yourself in the office with both doors closed: he waits 10 seconds at the door, then he is gone, as if he went around a
  corner. After 25 seconds he is back where he came from, writing again.
- **Every 16 to 28 seconds he lowers the clipboard** (a slap of board and paper). Now you have 10 seconds to shoot him in the head:
  he is dazed, and then he starts writing again. Body shots do nothing then. Miss the 10 seconds and he comes running.
- While he runs at you, a headshot dazes him too, and afterwards he writes again.
- He is now also the boss in the lost places (before, that was the skull man, the demi-boss). The demi-boss still comes when the
  eye-carriers' suspicion is full, and walks slower now too (160, chasing 260, was 220 and 330).

**Files:** `Supervisor.h/.cpp`, `ShiftEnemyController.h` (StartChase can now be used by the supervisor's brain), a new test
`ThirdShift.Enemy.Clipboard`. Models `SM_Clipboard` and `SM_Pen` in `make_office.py`, sounds `SFX_PenClick` and `SFX_ClipboardDown`.

**Choices**
- There is no animation of a man holding a clipboard, so he uses Manny's "aim a pistol" pose: both hands up in front of him.
  While he steps he slides a little in that pose, which fits the Baldi idea. A real animation from you would look better.
- His sheet is the ammo sign-out sheet from the locker.

**Tested:** builds, all 23 tests pass (the new one checks every rule above except the door), and a screenshot of him with the clipboard.
**Not tested:** how it feels to play against him.

**Oscar, in the editor:**
1. Open `BP_NightSupervisor`, click Class Defaults, and find ThirdShift|Clipboard: Click Interval, Step Distance, Writing Time,
   Lowered Time, Furious Speed, Door Wait Time, Gone Time.
2. Clipboard or pen in the wrong place in his hand? In the Components list click Clipboard or Pen and change Location and Rotation.
3. To turn the rules off (back to the old hunter): untick Clipboard Rules.


## 9.2 Hills and the tree in the arctic sky (2026-12-17)
**What I did**
- The tree in the sky: the arctic stood only 300 m from the dark forest, and that forest's tall trees showed above the snow hills.
  The arctic and the pines are now more than a kilometre from everything else.
- Hills: Jimbo walks up slopes to 52 degrees (was 45) and steps over things up to 50 cm high (was 45). The snow drifts are solid
  now (see 8.4). Anything steeper or higher: jump or vault with Space.

**Files:** `Tools/Unreal/lost_places.py`, `GuardCharacter.cpp`.
**Tested:** builds, 23 of 23 tests pass, screenshots of the arctic from four sides. **Not tested:** walking up the hills by hand.

**Oscar, in the editor:**
1. Still too steep somewhere? Open `BP_NightGuard`, Class Defaults, Character Movement: Walkable Floor Angle and Max Step Height.


## 9.3 to 9.5 Nicer menus, settings, controller and your own keys (2026-12-17)
**What I did**
- **9.3 Menus.** No more boxes. The menus are now big words: the title in wide bold letters, and the things you click in large
  letters that light up and slide a little to the right with a red mark when you point at them. Same for the pause menu and the
  end screen.
- **9.4 Settings.** A new SETTINGS item in the main menu and the pause menu. Volume, look speed, field of view, invert look,
  picture quality (low, medium, high, epic) and window (fullscreen, borderless, windowed). Changes work at once and are saved
  for next time (in `Saved/SaveGames/Settings.sav`; picture and window in Unreal's own settings file).
- **9.5 Keys and controller.** In the settings, under KEYS, click a line and press the new key (or a mouse button). Esc cancels,
  RESET KEYS puts them all back. A controller works everywhere: left stick walk, right stick look, LT aim, RT shoot, A jump,
  X use, B reload, L3 sprint, R3 shoulder, d-pad up flashlight, d-pad left/right pistol/shotgun, LB/RB cameras at the desk,
  Start pause. In menus the stick moves between the words, A clicks, B goes back.

**Files:** new `ThirdShiftSettings.h/.cpp`; `MenuWidget`, `GuardCharacter`, `SecurityDesk`, `ThirdShiftPlayerController`, a new
test `ThirdShift.UI.SettingsKeys`, and a `settings` view in the screenshot tool. `create_input.py` now also makes `IMC_GuardPad` and
`IMC_CamerasPad`.

**Choices**
- Your `IMC_Guard` and `IMC_Cameras` are not changed. Your own keys work through a copy made while the game runs, and the
  controller has contexts of its own.
- Controller buttons cannot be changed in the menu yet, only keyboard and mouse.

**Tested:** builds, 24 of 24 tests pass, screenshots of the main menu, pause menu and settings. **Not tested:** a real
controller (I have none), clicking through the menus by hand.

**Oscar, in the editor:**
1. Press Play in `L_Night_MainMenu` and click SETTINGS. Try the keys: click "Jump / vault" and press C.
2. Stick too fast or slow? Open `Content/ThirdShift/Input/IMC_GuardPad`, open the Gamepad Right 2D line and change the Scalar
   (180 left-right, 120 up-down, in degrees per second). Or use Look speed in the settings.


## 9.6 and 9.7 Weight, feet on the ground, and climbing (2026-12-17)
**What I did**
- **9.6 Weight.** Jimbo needs a moment to get going (acceleration 750, was 900). The faster he runs, the slower his body turns
  (220 degrees a second walking, 110 at full sprint), so he runs a curve instead of turning on the spot. He leans into turns like a
  runner (up to 10 degrees), leans forward when he speeds up, and leans back when he brakes. Braking stays as in your BP_Guard:
  softer braking made him scrape along door frames.
- **9.7 Climbing.** Space in front of something higher than 140 cm, up to 220 cm (a container, a high wall, a stack of crates):
  he climbs it. Straight up with his hands on the edge, then forward onto it. Lower things he vaults as before.
- **9.7 Feet and hands (IK).** The C++ now works out, every frame, how far each foot must go up or down to stand on the ground
  under it (stairs, slopes, snow), how to tilt the foot, how far the hips must go down, and where the hands grab a ledge. These
  are variables of `UGuardAnimInstance`. Unreal only uses them once the animation graph has the nodes for it, and that graph is
  yours (see below). Until then nothing changes in how he looks.

**Files:** `GuardCharacter.h/.cpp`, `GuardAnimInstance.h/.cpp`, a new test `ThirdShift.Guard.VaultAndClimb`, and the doorway test
(it now gives the guard full speed at once, because it checks the doorways, not his weight).

**Choices**
- "Motion warping" (Unreal's plugin) needs animations with warp windows, which we do not have. The vault and climb move the body
  along a path in C++ instead, which does the same thing: it fits the jump to the exact height of the obstacle.
- No "brushing past crowds": there are no crowds in this game, only monsters.

**Tested:** builds, 25 of 25 tests pass (the new one vaults a 90 cm wall and climbs a 180 cm ledge in a test world).
**Not tested:** how the weight feels in your hands, and the IK (it needs your graph).

**Oscar, in the editor (feet on the ground, about 10 minutes):**
1. Open `Content/ThirdShift/Generated/Animation/ABP_NightGuard` and go to the AnimGraph. Find the last node before Output Pose.
2. Between them, add "Local To Component" (right click, type it).
3. Add "Transform (Modify) Bone": Bone to Modify `pelvis`, Translation Mode "Add to Existing", Translation Space "Component Space",
   Rotation Mode "Ignore", Scale Mode "Ignore". Drag the variable **Get Pelvis Shift** into its Translation pin, and **Get Foot IK Alpha**
   into its Alpha pin.
4. Add two more "Transform (Modify) Bone" nodes, for `ik_foot_l` and `ik_foot_r`: Translation "Add to Existing" in Component Space with
   **Get Foot Shift L** and **Get Foot Shift R**, and Rotation "Add to Existing" in World Space with **Get Foot Rotation L** and **R**. Alpha: **Get Foot IK Alpha**.
5. Add two "Two Bone IK" nodes: IK Bone `foot_l` (then `foot_r`). In Details: Effector Location Space "Bone Space", Effector Target `ik_foot_l`
   (then `ik_foot_r`), Joint Target Location Space "Parent Bone Space", Joint Target `calf_l` (then `calf_r`), tick "Take Rotation from Effector Space".
   Alpha: **Get Foot IK Alpha**.
6. Hands on ledges (optional): two more "Two Bone IK" nodes for `hand_l` and `hand_r`, Effector Location Space "Component Space",
   Effector Location **Get Hand Target L** / **R**, Joint Target `lowerarm_l` / `lowerarm_r`, Alpha **Get Hand IK Alpha**.
7. Add "Component To Local" and connect it to Output Pose. Compile, Save. Walk up the stairs or a snow slope: his feet should touch it.
8. Weight too much or too little? Open `BP_NightGuard`, Class Defaults, ThirdShift|Movement: Walk Turn Rate, Sprint Turn Rate,
   Turn Lean, Speed Lean, Max Lean, and Character Movement: Max Acceleration.


## 9.8 A heavy safe door (2026-12-17)
**What I did**
- **New model.** `SM_SafeDoor` is now a blast door: a 12 cm steel slab with a raised frame of thick plates, three heavy ribs,
  an X brace, rows of rivets, a small window of wired glass, lifting handles, a rubber seal and hazard paint with KEEP CLEAR.
- **It moves like something heavy.** Closing: the brake lets go and the slab falls, faster and faster, in 0.28 s (was 0.45),
  lands with a slam and bounces 3 cm on its seal. Opening: the motor lifts it slowly at first, 0.8 s in all.
- **Three new sounds** instead of one: `SafeDoorOpen` (a straining geared motor and a latch), `SafeDoorClose` (the brake lets go
  with a hiss of air and a rattle in the rail) and `SafeDoorSlam` (a deep boom of steel on concrete that rings on). The slam
  carries far through the building.

**Files:** `SafeDoor.h/.cpp`, `make_places.py`, `make_sounds.py`, `import_audio.py`, `build_blueprints.py`.

**Choices**
- The door still waits while something stands in the doorway, so it never crushes you or a monster. A heavy door that crushes
  things would be fun, but it would make the safe room too strong.
- No camera shake: Unreal needs a camera shake asset for it, and none of our own exists yet.

**Tested:** builds, 25 of 25 tests pass, screenshots of the closed door from both sides. **Not tested:** how the sounds sound in
the game (I only looked at their spectrograms).

**Oscar, in the editor:**
1. Play `L_Night_Systems`, walk to the office door and press E on the red button. Listen to the slam.
2. Too fast or too slow? Open `BP_NightSafeDoor`, Class Defaults, ThirdShift|Door: Close Time, Move Time (opening), Slam Bounce.


## 9.9 Bullet holes, computers that break, windows that shatter (2026-12-17)
**What I did**
- **Bullet holes.** Every shot leaves a hole on walls, floors, doors and furniture (not on people). The pistol makes a
  7 cm hole with a torn rim, cracks and soot; each shotgun pellet makes a small 3.5 cm chip. Two looks of each, turned at
  random. They are decals (a picture projected onto the surface, with a normal map so they look dented). A hole in a door goes
  up with the door. They fade away after 90 seconds, so there are never too many.
- **Computers break.** The two monitors on the hub desks are now `BP_NightComputer`. One shot: the screen bursts with a pop,
  blue sparks light up the desk for a second, and a black hole with sharp bits of glass is left.
- **Windows shatter.** The glass of every window in the office walls is now its own actor, `BP_NightWindowPane`. One shot:
  it shatters with a loud crash, 18 shards fall to the floor (and are cleaned up after 10 s), and jagged teeth of glass stay in
  the frame. Monsters hear it from 22 m away. You see and shoot through the broken window, but nobody climbs through it.

**Files:** new `ShootableProp.h/.cpp` (the C++ for anything that breaks) and test `ThirdShift.Props.Shootable`; `Weapon.h/.cpp`,
`WeaponData.h` (`HoleDecals`, `HoleSize`, `HoleLifeSpan`); `make_products.py` (T_TS_BulletHoles and its normal map),
`build_nature_materials.py` (M_TS_BulletHole and four instances), `make_room_kit.py` (SM_WallWindowFrame_200, SM_WindowPane,
SM_WindowPane_Broken, three shards), `make_office.py` (SM_CRTMonitor_Broken), `make_sounds.py` (GlassShatter, ScreenBurst),
`ts_level.py` (window walls get a pane), `build_systems_level.py`, `build_blueprints.py`, and a `shootat:x,y,z` view in the screenshot tool.

**Choices**
- Only the monitors on the hub desks break. The ones inside the shift room's variants stay whole: those rooms swap in and out,
  and a broken screen would come back whole when the room returns.
- A window breaks as one piece (both halves), because one actor holds both.
- Holes do not show on glass (Unreal cannot paint decals on see-through surfaces).

**Tested:** builds, 26 of 26 tests pass. In the game level I shot a window, a monitor and a wall (with both guns) and
looked at the pictures: the glass shatters, the screen goes black, the holes show. **Not tested:** the sounds in the game.

**Oscar, in the editor:**
1. Any other thing can break too: make a Blueprint with parent class `ShootableProp`, set its Mesh, Broken Mesh, Break Sound,
   and Health in Class Defaults. For glass, also fill Shard Meshes with `SM_GlassShard_A/B/C`.
2. Holes too big or small: open `BP_NightPistol` or `BP_NightShotgun`, Class Defaults, Data, Hole Size.


## 9.10 and 9.11 An SMG, a third weapon slot, and a weapon wall that keeps guns (2026-12-17)
**What I did**
- **9.10 The SMG.** Our own model of a 9 mm submachine gun like an MP5 (`SM_SMG`: steel tube receiver, curved 30-round
  magazine, handguard, drum sight, pushed-in stock). Hold the fire button and it keeps shooting, 13 shots a second. 30 in a
  magazine, 60 spare (up to 120 from the ammo locker), 1 damage a bullet (the pistol does 2), a little spread. Held with both
  hands like the shotgun. Its own sharp, rattling shot sound. It lies on a crate in the **server room**.
- **9.11 Three guns.** Key **3** (controller: d-pad down) takes out the third gun. Picking up the SMG puts it in slot 3.
- **9.11 The weapon wall.** A steel rack with hooks on the west wall of the security office (`BP_NightWeaponWall`). Press E:
  if the rack holds a gun you do not have and you have room, you take it; otherwise you hang up the gun in your hand. You
  always keep at least one gun. **Guns on the wall stay there for the next nights**, also after you die or quit
  (saved in `Saved/SaveGames/Armory.sav`). Guns you only carry are gone when the night ends, so bring the SMG home.

**Files:** new `WeaponWall.h/.cpp` (the rack, its save, and `AWeaponPickup`), new test `ThirdShift.Guard.ThirdWeaponAndWall`;
`Weapon.h/.cpp` (a gun can now be a plain model, `Body`, with its own sockets), `WeaponData.h` (`bAutomatic`, `PoseIndex`,
`HolsterOffset`), `GuardCharacter.h/.cpp` (`GiveWeapon`, `TakeEquippedWeapon`, 3 slots, holding fire), `GuardAnimInstance.cpp`
(the arm pose comes from the gun, not from its slot), `make_weapons.py`, `make_office.py` (`SM_WeaponRack`), `make_sounds.py`,
`create_input.py` (new `IA_Weapon3` on key 3, in our `IMC_GuardMove`), `build_blueprints.py`, `build_systems_level.py`.

**Choices**
- Your `IA_Weapon1` and `IA_Weapon2` and `IMC_Guard` are unchanged. The third key is a new action of ours.
- The SMG uses the pistol's fire and reload animations (there is no rifle animation in the project).
- On its holster it hangs on the shotgun's back socket, 14 cm lower.
- The settings menu lists the new key as "Third weapon", so it can be changed there.

**Tested:** builds, 27 of 27 tests pass (the new one picks up the SMG, hangs it on the wall, checks the save, takes it back,
and checks you keep one gun). Pictures: Jimbo aiming the SMG, the rack with pistol, shotgun and SMG on it, the SMG on its crate.
**Not tested:** holding the fire button by hand, and how the SMG sits in his hands up close.

**Oscar, in the editor:**
1. Play `L_Night_Systems`, go to the server room, press E on the SMG. Aim and hold the left mouse button.
2. Walk back to the security office and press E at the rack on the west wall. Quit and play again: it is still there.
3. If the SMG sits wrong in his hands: open `BP_NightSMG`, select the Body component, and move or turn it (Details > Transform).
4. To empty the rack: delete `Saved/SaveGames/Armory.sav`.


## 9.12 Nights 1 to 7 (2026-12-17)
**What I did**
- The game now has **7 nights**. The main menu says START NIGHT 1 (2, 3 ...). Survive until 6 AM and the next start is the
  next night; die and you try the same night again. After night 7 the end screen says YOU SURVIVED THE WEEK and the next start
  is night 1 again. From night 2 on the menu also has BACK TO NIGHT 1. Where you are is saved in `Saved/SaveGames/Progress.sav`.
- Each night is harder than the one before. Night 1 plays exactly as before. By night 7, breakers break and monsters come
  about twice as often, power drains 36 % faster, and one more monster at a time can be out (from nights 3, 5 and 7).
- At the start of a shift Jimbo's screen says NIGHT 3 OF 7. The end screen says NIGHT 3 OF 7 SURVIVED and its button says
  NIGHT 4 (or TRY NIGHT 3 AGAIN after dying). SAME NIGHT AGAIN replays the same night with the same seed.
- The weapon wall (9.11) belongs to the whole week: its guns stay when you go back to night 1.

**Files:** new `NightProgress.h/.cpp`; `ShiftManager.h/.cpp` (`Night`, `ApplyNight`, `HarderPerNight`, `DrainPerNight`),
`ThirdShiftGameMode.h/.cpp`, `MainMenuGameMode.cpp`, `MenuWidget.h/.cpp`, a new test `ThirdShift.ShiftManager.Nights`.

**Choices**
- The night number travels to the level as an option ("Night=3"), like the seed. Without it, a level is night 1, so playing
  `L_Night_Systems` straight from the editor is always night 1, and the tests never read your save.
- How much harder each night gets is set on the shift manager (`HarderPerNight` 0.08, `DrainPerNight` 0.06).

**Tested:** builds, 28 of 28 tests pass, and a picture of the win screen fading in. **Not tested:** playing through two nights
from the menu (the screenshot tool starts the level directly, so it is always night 1).

**Oscar, in the editor:**
1. Play from `L_Night_MainMenu`: the button says START NIGHT 1. Win (or set Shift Length Seconds very short on
   `BP_NightShiftManager` to test), go back to the menu: START NIGHT 2.
2. Too hard or too easy later in the week: `BP_NightShiftManager`, Class Defaults, ThirdShift|Night.
3. To start the week again by hand: delete `Saved/SaveGames/Progress.sav`, or use BACK TO NIGHT 1 in the menu.


## 9.13 Ten new switch rooms (2026-12-17)
**What I did**
The shift room now has 14 versions instead of 4. After a repair it changes into one of them:
1. **Archive**: rows of shelves full of boxes, boxes on the floor, a flickering lamp.
2. **Break room**: two lit snack machines, the water cooler, a long table with mugs and chairs pushed back.
3. **Servers**: two rows of blinking server racks, cable trays, an AC unit, cold blue light, concrete floor.
4. **Flooded**: black water over the whole floor, chairs lying in it, the desk leaning.
5. **Snowed in**: snow on the floor, drifts against the walls, snow falling inside.
6. **Meeting**: six chairs around a table with a phone, a clock on the wall.
7. **Storage**: shelves, crates, barrels and a trolley, concrete floor.
8. **Shaken**: the office after a quake: desk upside down, cabinets fallen, the monitor smashed on the floor.
9. **Blackout**: no ceiling light, only a lantern on the desk and the red exit sign.
10. **Overgrown**: soil instead of carpet, ferns, a fallen trunk through the room.
Each has a test level `L_Night_Room_<Name>` like the first four.

**Files:** `build_rooms.py` (ten new functions), `build_systems_level.py` (14 variants), `LevelTest.cpp` (expects 14).

**Choices**
- Only models we already had (ours and the allowed Fab packs). The four ways out are the same as before (west, east, two north).
- The floor in front of the panel stays empty in every room, as in the first four.
- In Storage I used our archive shelves: the pack's warehouse shelves are too big for an 8 m room.

**Tested:** builds, 28 of 28 tests pass, a picture of each new room from the panel. **Not tested:** walking through each one
(the furniture has collision, so check that nothing blocks the way to the door).

**Oscar, in the editor:**
1. Open `L_Night_Room_Archive` (and the other nine) and press Play to walk around one room.
2. To take a room out of the game: open `L_Night_Systems`, select `ShiftRoom`, and remove it from Variants.


## Phase 11.1 to 11.7 and 10.6: Oscar's sounds, painkillers and medkits, SMG ammo (2026-12-18)
**What I did**
1. **Sounds** (`Tools/Audio/prepare_oscar_sounds.py` trims them, cuts loops that do not click, and makes them the same loudness):
   - bass boom: plays everywhere the moment the supervisor appears (`ASupervisor::AppearSound`). The lost places no longer
     play "it knows" for him, so the two do not pile up;
   - heart beat: starts below 40 health (`HeartbeatBelow`), gets louder and faster the lower you go, fades in and out;
   - heavy breathing: replaces the old panting. It now takes about 9 seconds of sprinting to be fully out of breath, and the volume
     follows slowly (`BreathFadeSpeed`), so a one second sprint gives almost nothing and it swells in and fades out;
   - your pistol shot for the pistol and the SMG, your shotgun shot for the shotgun;
   - the new pen click for the supervisor;
   - the office sound fills the open office (a box exactly over the hub, fading out in the doorways, and it does not move from
     ear to ear when you turn).
2. **Painkillers and medkits** (new C++ `AHealthPickup`, `BP_NightPills` +25 health, `BP_NightMedkit` +60). Press E to use them.
   They are only offered when you are hurt, so you cannot waste one. Each night only some are there (70% and 45% chance), and a
   used one comes back after 150 seconds. Where: break room table, meeting table, archive, server room, and in the forest,
   arctic and pines lost places. New models `SM_Pills` (pharmacy bottle and blister strip) and `SM_Medkit` (hard first aid case),
   printed labels in `T_TS_MedLabels`.
3. **SMG** spare ammo 120 → 240.

**Licences:** the four Freesound files are CC0 or CC-BY and are in `SourceArt/ThirdParty/Freesound/` with a LICENSE.txt, and
in CREDITS.md. Your pistol, shotgun and office files have no source, so I treat them like the M1911: they are only on this PC
(`SourceArt/Private/`, `Content/ThirdShiftPrivate/`, both git-ignored). On a PC without them the game uses its own sounds.

**Tested:** builds, 29 of 29 tests pass (new: `ThirdShift.Guard.HealthPickups`), pictures of both pickups.
**Not tested:** listening in the game. The SMG fires 13 shots a second with a 1.5 second pistol recording, so the shots overlap;
if it sounds muddy, tell me and I'll make a short version for the SMG.

**Oscar, in the editor:**
1. Play, sprint for a few seconds and stop: the breathing should swell in and fade out.
2. Get hurt below 40 health to hear the heart beat, then walk to the break room table and press E on the painkillers.
3. To change how much they heal: open `BP_NightPills` or `BP_NightMedkit`, Class Defaults, Heal Amount (and Spawn Chance, Respawn Time).
4. Where do Pistol_Shot, Shotgun_Fire and office_Sound come from? If they are CC0 or CC-BY, tell me and I'll put them on GitHub too.


## 10.5 and 11.8: the SMG rebuilt from your Firearms kit (2026-12-18)
**What I did:** `SM_SMG` is now put together from parts of `Firearms_kit_1.0.blend` (CC0, kept in
`SourceArt/ThirdParty/FirearmsKit/` with a LICENSE.txt and in CREDITS.md) by the new script `Tools/Blender/make_kit_guns.py`.
MP5A3 parts: the H&K trigger group and grip (`grip.007`), the slotted receiver (`body`), a curved 30-round magazine
(`magazine.007`), the A3 sliding stock (`stock.002`), the ribbed handguard (`hand_guard.006`), the barrel with flash hider
(`barrel`), the drum rear sight (`irons.001`), the hooded front sight (`irons.009`) and the cocking lever (`charge_handle`).
The old hand-made SMG is gone from `make_weapons.py`.

**Choices**
- The kit is not one scale (one magazine is 1.4 units thick, another 4), so each part is sized to the real gun in cm and placed
  against the parts it touches. The script prints where every part ended up.
- Only the shapes come from the kit. The surfaces get our materials: black steel (`GunMetal`) and black polymer (`Plastic`),
  so it matches the rest of the game in the dark.
- The pivot (middle of the grip) and the sockets Muzzle, LeftHandGrip and ShellEject keep their meaning, so the Blueprint did not change.
- For new guns: add a function to `make_kit_guns.py`, pick parts by name, and use `scale()` and `put()` the same way.

**Tested:** builds, 29 of 29 tests pass, pictures from four sides in Blender and in Jimbo's hands (aim and fire).
**Not tested:** how it sits in his hands up close. That is still on your list (see Oscar's jobs in BACKLOG.md).

**Oscar, in the editor:**
1. Open `SM_SMG` (Content/ThirdShift/Generated/Meshes) to look at it.
2. Then open `BP_NightSMG`, select the Body component, and move or rotate it until it sits right in his hands.


## 10.8 (first part): more from the Fab packs (2026-12-18)
**What I did**
- **Water damage** (`stains()` in `build_systems_level.py`): water leaks hanging from the ceiling along whole stretches of wall
  (main office, corridor, archive, back hall), dents beside doors, and oil stains on the floors, from the factory pack's decals
  (`MI_DecalLeak_01/02`, `MI_Dent_01`, `MI_OilLeak_Decal`).
- **The flooded room** now has real water: the landscape pack's `MI_Adv_MM_Water_Single_Layer_Island` on a surface 12 cm above
  a concrete floor. It reflects the monitor and the lamp, and Jimbo wades through it.

**What the packs already gave the game** (so you know where things come from): concrete walls, tile floors, metal, rust,
factory roof, cardboard, bark (`T_ConcreteGrunge`, `T_TileGround`, `T_PlainMetal`, `T_OldRust`, `T_FactoryRoof`,
`T_cardboard`, `T_OakBark`, see `PHOTO` in `build_materials.py`); mud, granite and snow from Advanced_Auto_Material; office
walls, desks and dividers from BUILDINGS; dirty glass from AdvancedGlassPack; shrubs from GV_FreeShrubsPack; and many props
from the factory pack (crates, barrels, AC units, containers, the generator, the exit doors).

**Choices**
- `MI_GroundPuddle_01` is not a decal but a whole ground material, so it cannot lie on our floors as a puddle. Not used.
- The leak picture is a wide strip with hard ends, made to hang from the top of a wall. Each one runs from a corner or door frame
  to the next, so the ends do not show. Close up in the bright corridor it looks a bit even; in the darker rooms it looks right.

**Tested:** builds, 29 of 29 tests pass, pictures of the leaks and the water.
**Still open in 10.8:** the ceiling photo (`T_BuildingCeiling`), more decals (moss in the overgrown room).

**Oscar, in the editor:** open `L_Night_Systems`, folder Props, the actors named `Stain_...`. Move one, or change its Decal
Material, to try other decals from `OvergrownFactoryENV/Material`.


## 10.2, 10.8 and 10.12: Oscar's play-test pictures, and more from the Fab packs (2026-12-18)
**What I did**
- **Snow in the hallways (10.2).** The moving room used the lost places' snow: rings of falling flakes up to 14 m wide, so it
  went straight through the walls. New `SM_SnowfallRoom` (`weather_room()` in `make_nature.py`): three rings that all fit inside
  the 8 x 8 m room, with smaller, denser flakes (the old ones looked like blurry blobs up close).
- **Northern lights in the forest sky.** The lost places are all in one level, about 1 km apart, and Unreal draws everything
  however far away it is. The arctic's aurora now has a maximum draw distance of 400 m (`lost_places.py`).
- **Leak stains (10.8).** The pack's leak decal has hard edges, and two long ones met with a seam (your corridor picture). New
  `M_TS_Leak` (`leak()` in `build_nature_materials.py`) uses the pack's leak picture (only pointed to, not copied) but fades out on
  all four sides. Eight shorter stains, 3 m wide, with bare wall between them.
- **Flat cardboard is gone.** `SM_DebrisCardBoard` looked fake: in the hub it is now a pallet and a crate, in the archive room a
  closed box, and in the lost places planks and bottles. The archive room's boxes also sat half in the floor (their pivot is in
  their middle): fixed.
- **More pack props in the hub (10.12, `pack_props()` in `build_systems_level.py`):** kettle, moka pot and coffee grinder in the
  break room; a metal shelf with a canteen and a drill in the security office; a sideboard and a globe in the meeting room; a
  pallet jack, a pallet and a water tank in the back hall; a fuse board and a pipe along the ceiling in the server room.
  Small things on tables have no collision.
- **New moving-room version: the Parlour** (`parlour()` in `build_rooms.py`, now 15 versions). A Victorian living room where
  an office should be: grandfather clock, piano, sofa, armchair, phonograph, mirror, globe, vase, and presents nobody opened.
  All from UnrealBucket.
- New screenshot command `weapon1` to `weapon3`: takes that gun in hand, and logs where every gun hangs.

**Your SMG on the floor (picture 38):** I could not make it happen. In my tests the SMG hangs on his back when another gun is in
hand, in the hub and after a lost place. Next time it happens, please note where you were and what you did just before
(picked it up, hung a gun on the wall, came back from a lost place, died...).

**SMG in his hands (picture 37):** on your list. The quick fix: open `BP_NightSMG`, select **Body**, and change its
Location (try Z -8, X -5) until the grip sits in the right hand. That moves only the SMG, not the shotgun.

**Tested:** builds, 29 of 29 tests pass (the level test now expects 15 room versions), pictures of everything above.

**Oscar, in the editor:**
1. Play `L_Night_Room_Parlour` and `L_Night_Room_Snowed` to see the two rooms on their own.
2. In `L_Night_Systems` the new props are in folder Props, named `Pack_...`. Move or delete any you do not like (the script puts
   them back when it runs again, so also tell me).


## 10.4 and 10.13: the SMG crate, and the SMG off his back (2026-12-18)
- **10.4:** the plain red and brown cubes on the SMG crate are gone. `SM_AmmoBox` is now made in `make_office.py` (it was in
  `make_places.py`), with the same printed cartons as the ammo locker, stacked on the floor beside the crate (the lid is for the
  gun). The crate also got board ribs and better edges.
- **10.13, your answer:** a holstered SMG is no longer drawn on Jimbo. New setting `bHiddenWhenHolstered` on a weapon
  (`WeaponData.h`), switched on for `BP_NightSMG` only. It comes back as soon as he takes it in hand; bullets and slots work as
  before. The Armory test checks it. If you ever want it on his back again: open `BP_NightSMG`, Data, untick
  **Hidden When Holstered**.


## 10.9: real paper and a real conference phone (2026-12-18)
- New texture `T_TS_Memos` (`memos()` in `make_products.py`): a typed company memo, a red NOTICE for security staff, a yellow
  sticky note ("dont look at the mannequins when they move") and a night roster. Material surfaces `Memos` and `Tape`.
- `SM_Note` (the wall notes you read with E) is a taped memo now, not a grey sheet with black bars. New `SM_StickyNote` and
  `SM_Roster` hang in the security office, the break room and on a filing cabinet.
- `SM_MeetingTable`: the black wedge is now a three-armed conference phone with microphones, a speaker grille, a small screen and
  a cable. Two printed papers lie on the table. Table and note moved from `make_places.py` to `make_office.py`.
- Looked for more things like these: the SMG crate's cubes (10.4, done) and the flat cardboard (done earlier today).

**Oscar, in the editor:** nothing to do. The words on the memos are made up; tell me if you want other text.


## 10.10: the "[VSM] Non-Nanite Marking Job Queue overflow" message (2026-12-18)
**The cause:** Unreal's shadows (virtual shadow maps) handle Nanite models cheaply. Models that are not Nanite go through a small
queue, and big ones that throw shadows over a large area overflow it. I listed every non-Nanite shadow caster in
`L_Night_Systems`, biggest first. The top two were Fab pack models, which we may not change (so I can't switch them to Nanite):
- the factory pack's oak trees in the forest (46 trees, 16 m high, under the moon);
- the BUILDINGS drop-ceiling tiles (well over 400 of them, in the hub, the endless office and every room).

**The fix (not hiding the message):**
- The oaks no longer cast shadows. Our own invisible Nanite stand-in, `SM_OakShadow` (`oak_shadow()` in `make_nature.py`:
  trunk, branches and a crown of 70 balls, so moonlight still falls through in spots), casts them instead, at the same places
  and sizes. `AScatter::AddCopies` has a new `bShadowOnly` setting for this (hidden in game, Cast Hidden Shadow on).
- Ceiling tiles no longer cast shadows. Every lamp hangs below them, so their shadow fell on nothing anyway (`piece()` in
  `ts_level.py`, `Room.add()` in `build_rooms.py`).
- The aurora no longer casts shadows (earlier today).
What is left are walls and beams, whose shadows we need.

**Tested:** builds, 29 of 29 tests pass, forest pictures (shadows still there, no stand-in visible). I can't see the on-screen
message from the screenshot tool, so tell me if it still shows up, and where.


## 10.3: the arctic ice (2026-12-18)
- `ice()` in `Tools/Textures/make_nature.py` is rewritten. Real ice on a deep lake at night is nearly black and glossy, so the
  texture is now: dark blue-black water colour, thin cracks that are only a little lighter and fade in and out along their
  length (some with a soft grey band where the crack runs deep), small trapped bubbles, and frost and snow dust blown over it
  in long streaks. The bright white crack lines are gone. The material (glossy, roughness 0.12) is unchanged.
- Tested: picture of the lake in the arctic lost place. It now reads as black ice beside the snow banks, with reflections.


## 10.1: the rain (2026-12-18)
- New streak texture (`rain()` in `Tools/Textures/make_nature.py`): 1400 very thin streaks, mostly short and faint, a few long
  bright ones that catch the light, soft at both ends, half a pixel of blur so they are not hard pixel lines.
- `SM_Rainfall` has four rings instead of three (1.2, 2.4, 4.2 and 8 m around the camera). The near ones cross the screen faster
  than the far ones, which gives depth.
- **Tried and dropped:** ripples where drops hit the ground, as a decal that follows the player. The decal painted everything
  inside its box pale (trees, Jimbo, the room), and masking it to upward-facing ground had no effect in this project (probably
  because the project converts materials to Substrate). I removed all of it rather than leave half a feature. The pines' ground
  is already wet and shiny (`WetGround` material). The ripples are now backlog item 10.14.
- **Tested:** builds, 29 of 29 tests pass, pictures in the rain place.


## 10.7: more POM (2026-12-18)
POM (parallax occlusion mapping) makes a flat surface look deep: for every pixel the material follows your line of sight into
a height map. Until now only our own bricks, blocks and asphalt had it. Now:
- **Tile floors** (the pack photo `T_TileGround`): the grout between the tiles lies 1.2 cm deeper.
- **Concrete walls and concrete:** a slight relief (0.6 and 1 cm), from the dark pits in the photo.
- **Forest floor, soil, wet ground, snow, rock:** with the packs' own height maps (mud, snow, granite), 2.5 to 4 cm.
How: `PHOTO_DEPTH` in `build_materials.py`. The packs' height pictures are colour textures and ours are plain numbers, and one
texture input in a material takes only one kind, so the master material `M_TS_Surface` has two height inputs (`HeightMap`,
`HeightPhoto`) and a switch `HeightFromPhoto`. I also fixed a hidden bug: the height was read without the surface's tiling,
so on a tiled photo it would not have lined up with the picture.
Without the packs (a fresh clone from GitHub) these surfaces keep our own textures without POM.
**Tested:** pictures of floors, walls and the forest floor at a low angle.


## Character: the SMG sits in Jimbo's hand (2026-12-18)
- Measured instead of guessed: the screenshot command `weapon1` to `weapon3` now also logs where Jimbo's right palm (between
  `hand_r` and `middle_01_r`) and left hand are, seen from the gun's grip. While aiming, the palm was 7.3 cm behind and 5.9 cm
  under the SMG's grip, which is the "too high and too far forward" in your picture 37. (Old duplicate commands `weapon1`
  and `weapon3` in `ScreenshotTool.cpp` hid the new one; removed.)
- `BP_NightSMG`'s Body is moved by that much (`body_offset` in `smg()`, `build_blueprints.py`). Now the palm is within 0.1 cm
  of the grip, aiming and not aiming. The muzzle flash moves along, because it hangs on the Body.
- Your job list keeps the left hand: it reaches the handguard but is not pinned to it. That needs hand IK in `ABP_NightGuard`
  on the `LeftHandGrip` socket, which is your part (Animation Blueprint graphs).
**Tested:** builds, 29 of 29 tests pass, pictures aiming from the side.


## Character: footsteps (2026-12-18)
Jimbo had no footsteps you could hear: only an invisible "noise" for the zombies when he sprints. Now his boots sound.
- **Sounds:** `footsteps()` in `Tools/Audio/make_sounds.py` makes `SFX_Step_Hard_1..4` (heel and toe knocking on tiles, in a
  small room) and `SFX_Step_Soft_1..4` (a dull press and a crunch, for snow and soil). Four of each, so they never repeat
  exactly. The new code runs last, so every old sound stays exactly the same (the random numbers come in the same order).
- **When:** `AGuardCharacter::UpdateFootsteps` adds up how far he walks on the ground. After one stride (`StepLength`: 70 cm
  slow, 130 cm sprinting) a step plays at his feet, a bit louder when faster (`StepVolume` 0.18 to 0.55), with a tiny random
  pitch change. Standing still or in the air plays nothing.
- **Which:** `IsOnSoftGround()` (Blueprint can Get it too) looks straight down. If the floor's material name holds a word
  from `SoftGroundWords` (Snow, Ground, Soil, Forest, Mud, Grass, Terrain, Moss), steps crunch; otherwise they knock.
  Checked in all places: hub floor hard; forest, arctic and pines soft; the forest version of the shift room soft (its floor
  is forest ground). Ice counts as hard.
- **Also fixed:** `make_sounds.py` stopped at its own loudness check on your `SFX_BassBoom.wav` (made from your recording by
  `prepare_oscar_sounds.py`). That check now skips the four files of that script.
- Tests: the level test checks hard/soft in every lost place. The screenshot command `ground` logs what is under his feet.
**Oscar, in the editor:**
1. Play and walk around the hub, then sprint. If the steps are too loud or soft: open `BP_NightGuard`, Class Defaults,
   ThirdShift|Sound, change `Step Volume` (X = walking, Y = sprinting). Tell me, so I put it into `build_blueprints.py`
   too (that script would otherwise set it back).
2. If you later want steps to follow the animation exactly (each foot touching down), that needs Anim Notifies in the walk
   animations: a job for both of us, not needed now.


## Character: he feels a hit (2026-12-18)
Before, a zombie's hit only moved the heart monitor. Now, when Jimbo is hit and lives:
- **Red at the screen's edges** that fades in 0.6 s (`HurtFlashTime`). The HUD draws it (`GuardHUDWidget::NativePaint`), from
  `AGuardCharacter::GetHurtFlash()` (Blueprint can Get it too).
- **A jolt:** the view is knocked up by `HitJolt` (3 degrees) and a bit to a random side, spread over `HitJoltTime` (0.12 s).
- **A groan:** `HurtSounds` = `SFX_Hurt_1..3`, made by `hurt_sounds()` in `make_sounds.py` with the same voice maker as the
  zombies, but lower, shorter and human ("ugh", "agh").
- The killing hit skips all of this: the jump scare takes over.
- Screenshot command `hurt` (a hit of 10, time nearly stopped). The health test checks the red flash.
**Oscar, in the editor:**
1. Play, let a zombie hit you once. If the red is too much or too little, or the jolt annoys you: `BP_NightGuard`, Class
   Defaults, ThirdShift|Health: `Hurt Flash Time`, `Hit Jolt` (0 = no jolt). Tell me the values you like.
2. If the groans sound robotic, drop real recordings into `SourceArt/Private/` as you did for the guns, and I will use them.


## 10.14: rain rings on the ground (2026-12-18)
The decal from 10.1 painted everything pale, so this time the rings are inside the ground's own material.
- `M_TS_Surface` has a new switch `UseRain` (off everywhere, so no other surface changes or costs anything). When on, a small
  shader (`RIPPLES` in `build_materials.py`) cuts the ground into 25 cm cells; in each a drop lands at a random place and
  moment, and a ring runs outward and fades, again and again. A second, shifted grid makes it look less regular.
  The rings tilt the surface (its "normal"), so they only show where light shines off the ground: in the lantern light at the
  camp, in your flashlight. In the dark you hardly see them, like real puddles.
- Only on surfaces that face up (not on walls), and only on `WetGround`, which is the ground of the pines (the rain place).
- Tuning in `MI_TS_WetGround` (or `RAIN` in `build_materials.py`): `RippleStrength` 3, `RippleSize` 25 cm, `RippleSpeed` 1.1.
- Splashes (little drops jumping up) are not in: that is a Niagara system, made in the editor. Left in the backlog for later.
**Tested:** pictures at the pines camp in the lantern light, at strength 1.8, 3 and 4 (4 was too strong).
**Oscar, in the editor:**
1. Open lost place 4 (pines) in play, stand near the lantern at the camp and look at the ground: the rings move.
2. Too much or too little: open `Content/ThirdShift/Generated/Materials/MI_TS_WetGround`, change `RippleStrength`. Tell me the value.
