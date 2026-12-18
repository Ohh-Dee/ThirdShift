# Third Shift — backlog

Work top to bottom. `[ ]` todo, `[x]` done, `[!] BLOCKED: reason`. Rules are in CLAUDE.md.
Oscar may reorder or add items. Don't skip ahead unless an item is blocked.

## Phase 0 — setup
- [x] 0.1 Check the C++ module exists and the editor target builds. Enable `PythonScriptPlugin` and
      `EditorScriptingUtilities` in ThirdShift.uproject. Add `Parked/` and Unreal build folders
      (Binaries, Intermediate, Saved, DerivedDataCache) to .gitignore if missing.
- [x] 0.2 Create folders: `Tools/Blender`, `Tools/Unreal`, `Tools/Audio`, `SourceArt/Generated`,
      `SourceArt/Audio`, `SourceArt/ThirdParty`, and `NIGHT-LOG.md` and `CREDITS.md` if missing.
- [x] 0.3 Smoke test the pipeline: one Blender script that makes a 100 cm cube, one import
      commandlet that imports it to `Content/ThirdShift/Generated/Meshes/SM_TestCube`.

## Phase 1 — our own systems in C++
- [x] 1.1 `ARoomVariant` (SetVariantActive) and `AShiftRoom` (Variants, ShowVariant, ShiftToRandom
      with FRandomStream, rebuild navigation after a shift). Set the NavMesh to dynamic generation
      in Config/DefaultEngine.ini. Morning steps: reparent BP_RoomVariant / BP_ShiftRoom.
- [x] 1.2 `AShiftManager`: power, clock, seed, panel breaking, HUD updates.
      Delegates: OnPowerChanged, OnPowerOut, OnShiftWon, OnPanelBroken. Same defaults as the BP.
- [x] 1.3 `ISecurityInteractable` (C++ interface: Interact, StopInteract, CanInteract) and
      `ARepairPanel` (hold to repair, keeps progress, cancel by distance, triggers ShiftRoom).
- [x] 1.4 `ASecurityCamera`, `ASecurityDesk` (camera view switching, input context, blocked at power out).
- [x] 1.5 C++ HUD widgets: `UShiftHUDWidget`, `UCameraOverlayWidget` with `BindWidget`
      (Oscar keeps the WBP layouts and reparents them).

## Phase 2 — replace Epic's Combat template, `Content/Variant_Combat/` (guard, weapons, enemies)
Needs Epic's Third Person content pack in the project (Oscar adds it once).
- [x] 2.1 `AGuardCharacter`: Enhanced Input in C++ (input actions/contexts created by an import script
      in `Content/ThirdShift/Input/`), walk, sprint (makes noise), third-person camera with
      over-shoulder aim, interact trace using ISecurityInteractable, health, death → lose.
      `UGuardAnimInstance` exposes Speed, bIsAiming, bIsSprinting, bAtDesk, bIsDead.
- [x] 2.2 `FWeaponData` struct + `AWeapon` (pistol and shotgun): hitscan, pellets/spread, magazine,
      reserve, reload time, fire delay, headshot bones, gunfire noise event. Uses `CanFire` rule.
- [x] 2.3 `AShiftEnemy` + `AShiftEnemyController`: C++ AI (idle/wander, hear noise → investigate,
      see player → chase, attack in range), AI Perception sight + hearing, health,
      headshot multiplier, death. Walk speed 75. Uses Manny for now (mannequin look comes later).
- [x] 2.4 `AEnemySpawner`: spawns on timer or trigger, max alive count, extra spawns at power out.
- [x] 2.5 `AThirdShiftGameMode`: default pawn = guard, win at 6 AM, lose on death, restart.
      Test level `L_Night_Systems` built by script with floor, walls, desk, 2 cameras, 3 panels,
      a shift room with 2 variants, 1 spawner.

## Phase 3 — make the assets
- [x] 3.1 Room kit (Blender scripts): floor tile, wall 100/200/400 cm, wall with door frame,
      door, door blocker, ceiling tile, ceiling light panel, red exit light, baseboard.
- [x] 3.2 Props: security desk, office chair, CRT monitor, keyboard, filing cabinet, office desk,
      water cooler, wall clock, security camera (body + mount), repair panel (with status light).
- [x] 3.3 Textures + `M_TS_Surface` master material + instances for every kit piece and prop.
- [x] 3.4 Sounds (list in CLAUDE.md) + import + Sound Cues/attenuation where useful.
- [x] 3.5 Low-poly pistol and shotgun meshes with a `Muzzle` socket and grip at the origin.
- [x] 3.6 Variant rooms built from the kit: Normal, Wrong Office (furniture on ceiling, door moved),
      Forest (only if CC0 foliage is in SourceArt/ThirdParty, else dead-tree shapes made in Blender),
      Plant Room (pipes, tanks, valves, steam spots). Each as its own level `L_Night_Room_<Name>`
      plus a BP child of ARoomVariant that Oscar can place.

## Phase 4 — game flow
- [x] 4.1 Blackout at power out: lights off (light actors tagged `ShiftLight`), cameras disabled,
      spawners boosted, Supervisor spawn hook (event only for now).
- [x] 4.2 Escape corridor after a shift (east door + red light leads back to the hub).
- [x] 4.3 Menus in C++/UMG: main menu, pause (shows the seed), win screen, lose screen.

## Phase 5 — Oscar's requests (2026-12-17)
Baseline: Oscar's own Blueprints, Animation Blueprints and input files. Copy their numbers and behavior exactly.
- [x] 5.1 Guard like `BP_Guard`: his Animation Blueprint (a copy without the link to `BP_Guard`), montages, gun models,
      holster sockets, floating ammo counter, reticle, zoom curve and movement numbers. Q switches the shoulder.
- [x] 5.2 Zombie like `BP_Zombie`: his `ABP_Zombie` and numbers, on our own C++ brain.
- [x] 5.3 Safe room: doors that close with a button and cost a little power. After a few seconds behind closed
      doors, enemies forget the player. A blackout opens the doors.
- [x] 5.4 Eye-carriers fill a suspicion meter. When it is full the demi-boss comes, until the player is back in the
      safe room with the doors closed.
- [x] 5.5 Wooden mannequin enemy. Our own model: Oscar's downloaded file is CC-BY and is not used (see NIGHT-LOG.md).
- [x] 5.6 Bigger building, with the safe room as the security office and an ammo box in it.
- [x] 5.7 Lost places: repairing the panel in the shift room can drop the player in a large strange place, such as a
      forest. Find the door with the EXIT sign to get back to the office. Which place and where the door is are random.
- [x] 5.8 POM (parallax occlusion mapping): depth in walls, floors and bark.
- [x] 5.9 Security guard model for the player.
- [x] 5.10 Use Oscar's other CC0 files: the eye (eye-carriers), the skull (demi-boss) and the muzzle flashes.

## Phase 6 — Oscar's feedback after playing (2026-12-17)
- [x] 6.1 Enemies can enter the security office, and no bump when you walk through its doors.
- [x] 6.2 Realistic people instead of low-poly ones. The guard is called Jimbo.
- [x] 6.3 Alert on the screen: which breaker is down and on which camera, while walking and on the cameras.
- [x] 6.4 Ammo counter right next to the gun.
- [x] 6.5 The imported Fab packs in the building and the lost places. Detailed servers and breaker boxes.
- [x] 6.6 The switch happens in the same room: only the world behind the door is different. Chased by mobs and the mini boss.

## Phase 7 — Oscar's second feedback (2026-12-17)
- [x] 7.1 A broken breaker buzzes and flickers: louder when you are closer.
- [x] 7.2 Brighter flashlight.
- [x] 7.3 Two new lost places, arctic and pines. The forest, maze and factory stay.
- [x] 7.4 More and more aggressive mobs in the lost places.
- [x] 7.5 Realistic vending machines, water cooler, desks, chair, monitors and small office things.
- [x] 7.6 A more realistic Jimbo.

## Phase 8 — Oscar's third play test (2026-12-17)
- [x] 8.1 Power: base drain super slow; only broken breakers and closed doors empty it. No more fluorescent hum.
- [x] 8.2 The moving room's breaker breaks at least 3 times a night, and more often than the others.
- [x] 8.3 Flashlight: a lamp on Jimbo's chest strap with a visible beam; hands, gun and body no longer block it (also while aiming).
- [x] 8.4 Jump, and vault over / climb onto low obstacles. Snow drifts get collision.
- [x] 8.5 Win: fade to black, a pause, then "6 AM / YOU WON".
- [x] 8.6 Health as a heart monitor: green FINE, yellow CAUTION, red DANGER, flat line at death.
- [x] 8.7 Sounds: panting when sprinting, new pistol and shotgun shots, enemy voices, jump and landing, flatline.
- [x] 8.8 Bosses: a headshot dazes them instead of killing.
- [x] 8.9 Jump scare: the camera flies into the killer's face.
- [x] 8.10 Ammo: a wall locker in the office, a detailed ammo can in the lost places.
- [x] 8.11 Jimbo's hair: real strands instead of a blob.

## Phase 9 — Oscar's list from his nap (2026-12-17), in this order
- [x] 9.1 The supervisor (mini boss): slower. Holds a clipboard and a pen. Hands up: every pen click he steps closer (like Baldi).
      Shot while his hands are up: he charges at full speed; close a door and he waits 10 s, then vanishes. Clipboard down: 10 s to
      shoot him in the head, or he chases you.
- [x] 9.2 Walk up small snow and dirt hills. The tree in the arctic sky must go.
- [x] 9.3 Menus nicer: no boxes, bigger text and bigger things to click.
- [x] 9.4 Settings menu (volume, mouse, graphics, field of view).
- [x] 9.5 Controller support and key remapping.
- [x] 9.6 Weighty movement: plant feet, lean into turns, slow down naturally.
- [x] 9.7 Feet and hands on uneven ground (IK), and climbing up ledges by context (parkour).
- [x] 9.8 Heavier metal safe doors: more detail, closes faster, sounds heavier.
- [x] 9.9 New bullet holes for pistol and shotgun. Shooting things: computers break, glass shatters.
- [x] 9.10 An SMG (like an MP5).
- [x] 9.11 A third weapon slot, a weapon wall/locker in the main room that keeps weapons for later nights.
- [ ] 9.12 Nights 1 to 7.
- [ ] 9.13 Ten new switch rooms.

## Later (do not start overnight unless everything above is done)
- Wooden mannequin enemy (needs the CC-BY .blend in SourceArt/ThirdParty, binding to Manny).
- [x] Supervisor boss (first version).
- Eye-carriers + suspicion meter (needs a description from Oscar, see NIGHT-LOG.md).
