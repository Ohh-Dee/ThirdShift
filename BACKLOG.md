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
- [x] 9.12 Nights 1 to 7.
- [x] 9.13 Ten new switch rooms.

## Phase 10 — Oscar's quality check (2026-12-17), from their screenshots
- [x] 10.1 Rain looks low poly (straight grey lines). Make it look real: thin fast streaks of different lengths, splashes and
      ripples on the ground, a wet shine on surfaces.
- [x] 10.2 Snow looks cheap (big round blobs). Smaller flakes of different sizes that drift. In the moving room's snow version the
      snow also falls outside the room and through the hub office: keep it inside the room's walls.
- [x] 10.3 The arctic ice looks cartoony (bright white crack lines). Make it look like real ice.
- [x] 10.4 The ammo boxes on the SMG crate in the server room look cartoony (plain red and brown cubes). Make them realistic,
      like the boxes in the office ammo locker.
- [x] 10.5 The SMG model needs more detail.
- [x] 10.6 SMG max reserve ammo from 120 to 240 (`smg()` in `build_blueprints.py`).
- [x] 10.7 More POM, so the place looks more detailed: floors, walls, ceilings.
- [x] 10.8 Use the allowed Fab packs as well as possible (`OvergrownFactoryENV`, `BUILDINGS`, `AdvancedGlassPack`,
      `GV_FreeShrubsPack`, `Advanced_Auto_Material`). Go through everything in them and write down what is used and where.
      For example: the OvergrownFactoryENV materials (concrete, bricks, cardboard, asphalt, leak decals), and the water material
      `Advanced_Auto_Material/Material_Water/MI_Adv_MM_Water_Single_Layer_Island` for the flooded room. Point to them only, as always.
- [x] 10.9 Other things that do not match the style: the phone on the meeting table (a black wedge), the notice on the wall
      (a grey sheet with black lines). Look for more like these.
- [x] 10.10 On screen: "[VSM] Non-Nanite Marking Job Queue overflow. Performance may be affected." Fix the cause (big meshes
      without Nanite in the shadow map), don't just hide the message.
- [x] 10.11 New sounds from Oscar (waiting for their files): pistol, shotgun and breathing sound silly. When they play is good,
      so only the sound files change. (Done in 11.4.)
- [x] 10.12 Oscar's play test (2026-12-18): leak stains with hard edges, flat cardboard, snow in the hallways, the aurora in the
      forest sky, more pack props in the rooms, a parlour room from UnrealBucket.
- [x] 10.14 Rain ripples (in the WetGround material, `UseRain`). Splashes (Niagara) are left for later.
      Was: rain ripples and splashes on the ground. A following decal did not work (painted everything pale, see 10.1 in
      NIGHT-LOG.md). Try instead: ripples inside the WetGround surface material, or a Niagara splash system made in the editor.
- [x] 10.13 The holstered SMG went through the floor. Oscar: rather not show it on the guard when holstered.

## Phase 11 — Oscar's sounds and wishes (2026-12-17)
Oscar's files are in ~/Downloads. Freesound ones: 431492 pen click (CC0), 160688 bass boom (CC-BY 3.0, CosmicEmbers),
29715 heart beat (CC-BY 4.0, Glaneur de sons), 235519 heavy breathing (CC-BY 3.0, ceberation). Pistol_Shot, Shotgun_Fire and
office_Sound: source unknown, so git-ignored until Oscar says where they come from.
- [x] 11.1 Bass boom when the supervisor (mini boss) appears.
- [x] 11.2 Heart beat when health is low.
- [x] 11.3 Heavy breathing when running, fading in and out smoothly (not panting after one second of running).
- [x] 11.4 Pistol_Shot for the pistol and the SMG, Shotgun_Fire for the shotgun.
- [x] 11.5 The new pen click for the supervisor's pen.
- [x] 11.6 office_Sound as the background sound of the main office, so it is not dead silent.
- [x] 11.7 Pills and medkits that spawn during a run and heal.
- [x] 11.8 Firearms_kit_1.0.blend (CC0, Britdawgmasterfunk) as the base for weapon models: first a better SMG (see 10.5).

## Oscar's jobs (Claude cannot do these; when Oscar asks about them, help them do them in the editor)
- [ ] Feet on uneven ground: the foot IK nodes in `ABP_NightGuard` (steps in 9.7 of NIGHT-LOG.md).
- [ ] Hands on ledges when climbing: the hand IK nodes in `ABP_NightGuard` (also 9.7).
- [ ] The SMG in Jimbo's hands: the grip is now in his right palm (Claude, 2026-12-18). Left: pin the left hand to the SMG's
      `LeftHandGrip` socket with hand IK in `ABP_NightGuard`.
- [ ] Find new sounds for the pistol, the shotgun and the breathing, and give them to Claude (10.11).

## Later (do not start overnight unless everything above is done)
- Wooden mannequin enemy (needs the CC-BY .blend in SourceArt/ThirdParty, binding to Manny). Still waiting for the file;
  `AMannequin` already works with our own body parts (2026-12-18).
- [x] Supervisor boss (first version).
- [x] Eye-carriers + suspicion meter (`AEyeCarrier`, `USuspicionComponent`, done in phase 5/6).
