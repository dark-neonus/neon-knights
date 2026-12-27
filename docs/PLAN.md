# Neon Knights: plan and status

Requirements: [SPEC.md](SPEC.md). A stage is done only when its check passes; record the measured result here.

**Done:** version 0.7.0, see [ROUND7.md](ROUND7.md) and [ROUND8.md](ROUND8.md).
Wishes and findings for later rounds: [BACKLOG.md](BACKLOG.md).

| # | Stage | Done when | Status |
|---|---|---|---|
| 0 | Spec and plan | Written | Done |
| 1 | Scale test: 1000 placeholder soldiers fight on a 2 km map | SPEC section 2 performance targets measured on the target laptop | Done |
| 2 | Asset pipeline and viewer; Human slice assets (U01 U02 U03 U05, weapons, flag, props, sounds) | User has looked at them in the viewer and accepted the style | Models and music accepted; emotional voices being recorded |
| 3 | Field battle: 3 races with 4 units each, L01 L02 L04, Conquest, 8 weathers, HUD, menu, respawn, results | A full match can be started, played and won | Done except the 1000-soldier test |
| 4 | All Human units, Hero, magic, mounts, in-battle skills | Each unit works for bots and player | Hero done |
| 5 | Castles (next, before stage 4): bigger tiered castles, walkable walls, archers on the battlements, destruction, siege, L03, M04, M05 | A wall can be breached and bots use the breach; archers defend from the walls | Castles, interiors, sieges done; destruction and engines open |
| 6 | Remaining Elf and Necropolis units and rules | All 36 units in the viewer and in game | 4 of 12 units per new race |
| 7 | L02, L04, remaining modes, all weather, difficulty | Every valid mode and map pair can finish | Done |
| 8 | Music, voices, menus, global progression, settings | Progress survives a restart | - |
| 9 | Balance, optimisation, licence audit, export | Performance targets met with final assets; Linux build runs | - |

## Next: the remaining units (user's plan of 2026-12-26, SPEC sections 5, 6, 9)

| Step | Content | Needs |
|---|---|---|
| 1 (done) | Sizes: knight 1.2x, hero 1.5x; reach and arrows measured to the body's outline | - |
| 2 (done) | Crossbowman, heavy knight, paladin for all races | 1 |
| 3 (done) | Horsemen, fire mages, ice mages for all races | 1 |
| 4 (done) | Ladders: place, climb, push over, use again; `-- siege <race> <folder>` checks them | - |
| 5 (done) | Breakable walls, then the three beasts with riders | 1 |
| 6 (done) | Riding and driving a beast; siege engines with crews; fire harms walls, gates and houses | 5 |
| 7 (done) | Commanders with plans on every difficulty (SPEC section 10) | 6 |
| 9 (done) | The hero's skill tree (SPEC section 11); `-- skill <race> <folder>` uses every active skill | 7 |
| 8 (done) | Race war machines, higher castles, Dracula, richer models, legs of beasts, minimap and markers | 6 |

To watch: the hero at 1.5x is 2.7 m tall, so doors and stairs inside the castles must be checked again. A beast at 7x (decided by the user) is 12.6 m tall, half as high again as the outer wall, and cannot enter a castle's streets; it opens the wall from outside.
Measured 2026-12-26 at 1920x1080 with all units: 1000 soldiers on L01 126 FPS (1 % low 65), siege of an elf castle with 400 soldiers 120 (67). `-- beast <race> <folder>` checks riding.
Later: the same in the thick of a melee, in-battle skills of common soldiers, key rebinding.

## Risks

| Risk | Answer |
|---|---|
| 1000 soldiers too slow | Stage 1 comes first; fall back to lower far-LOD and think rates |
| CC0 packs clash in style | One shared palette and material; otherwise generate everything |
| Generated music sounds weak | Judge samples in the viewer before making the full set |
| Session ends midway | Every stage leaves a runnable game; this file holds the state |

## Log

Labelled pictures of test runs: `progress/` (numbered in order, made with `scripts/progress.sh`).

**Stage 1, scale test.** GTX 1070, 1920x1080, 1000 living soldiers (plus bodies), 13k trees, shadows, SSAO, 2x MSAA. Placeholder models were above budget (5052 / 1524 / 588 triangles). 20 s per view:

| View | Average FPS | 1% low FPS | Tick avg / max ms |
|---|---|---|---|
| Inside the crowd | 81 | 40 | 1.35 / 3.69 |
| Overview | 139 | 60 | 1.03 / 3.59 |
| Whole map | 142 | 72 | 0.93 / 3.23 |

Not covered yet: weather, magic, destruction, final assets, audio. Repeat: `./build.sh && scripts/army_bench.sh 2000,5000,10000 <folder>`.
To fix in stage 3: melee fighters clump into tight blobs; ground noise shows seams.

**Stage 2, Human slice assets.** 4 units with 3 detail levels, 28 animation clips, 7 weapon models, 19 props (with the flag), 50 sounds. View them in the game: Gallery. Rebuild: `scripts/units.sh`, `assets_src/props/build_props.py`, `assets_src/audio/build_audio.py`.
Scale test repeated with the real models (U04, U06, U07 borrow a similar model), 15 s per view:

| View | Average FPS | 1% low FPS | Worst frame ms |
|---|---|---|---|
| Inside the crowd | 131 | 58 | 25.5 |
| Overview | 139 | 45 | 78.8 |
| Whole map | 147 | 50 | 92.7 |

Averages pass easily, but single frames of 80-90 ms appear and would be felt as a hitch: find the cause in stage 3.
Known faults: thighs still show through skirts while running, the legionary's fist touches his shield, scene lighting is too bright.

**Stage 2, second round after user review.** Attacks, hits and deaths now vary (4 attacks per unit, 4 directional hits, a knockdown, 4 deaths), and the simulation uses them: blows push back and stagger, heavy ones knock down. Real recordings replace the synthetic grunts, Chatterbox replaces the synthetic speech (`scripts/voices.sh`). Three battle tracks to choose from (H-T01, H-T08, H-T09).
Scale test with the new combat: 131 / 47 / 61.4 (crowd), 142 / 73 / 23.8 (overview), 142 / 77 / 57.7 (whole map) as average FPS / 1% low FPS / worst frame ms. Hitches of about 60 ms remain.

**Stage 3, field battle.** Any race fights any race with its own units, speed, health, bow range and first-person arms. No stamina (user's wish).
- Automatic check of the whole game with real clicks and keys: `tools/godot/godot --path game --resolution 1600x900 -- flow <folder>`; all 11 steps pass.
- Self-played battle with pictures and frame times: `-- bot <seconds> <folder> race=elf enemy_race=necropolis map=L02 weather=W08`.
- Endless matches fixed: archers shot into hills and swordsmen pushed against blocked ground. Now they only engage with a clear shot or path. Test `no_stand_offs`: 16 fights to the last man, before 3 never ended, now all do.
- The one-second freezes were the test saving pictures; sounds are now loaded before the battle.
- Tests: `cd native && mise x rust@1.99.0 -- cargo test --profile quick` (about 35 s after the first build; `sim::` alone 7 s).
- Siege speed with 400 soldiers on the GTX 1070, 1600x900: 140 FPS against the Necropolis, 125 against the Elves (1% low 59 and 55); one hitch of 0.12 to 0.15 s each. Measured on the way to the castle, not in a fight inside it.

**Weather look.** All 9 looks redone with one cheap pass (fog, mist, sun glow, colour) and new skies, puddles, firelight and water; values in `game/world/weather_presets.gd`. "Old weather look" in the settings brings the former look back. Fog takes the colour of the sky behind it, lies thicker near the ground and drifts in soft banks (`fog.gdshaderinc`); flames are moving tongues that shine through it (`fire.gdshaderinc`).
GPU ms at 1920x1080 on L01, old to new: sunny 5.59 to 5.31, sunny camp 4.53 to 4.23, gloomy 4.48 to 4.91, rain 4.54 to 5.21, snow 5.46 to 5.43, blizzard 4.52 to 5.04, dusk 5.19 to 5.19, autumn 5.31 to 5.16, night 5.13 to 5.02. Limit was +1.5.
Left out: clouds moving in the sky (only their shadows move), trees reflected in water.

**First-person arms.** Close-up models with closed wrists, round sleeves, new swords, shield backs with planks and grip, a bowstring that bends, and separate surfaces for skin, leather, wood and steel. Autumn trees are orange again.

**Hero (U12), player only**, and the voices of all races are done.

**Round of 2026-12-26.** Player collides with real building shapes (all maps, 0 traps), five difficulties, tactics, six modes, interiors, single preview in the setup. Checks: 23 Rust tests, walk, climb and flow tests pass. 400 soldiers on the way to and before the castle of L03 (not inside) at 1920x1080: 150 FPS on average, 1% low 73 (Necropolis).
