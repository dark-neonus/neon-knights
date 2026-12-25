# Neon Knights: plan and status

Requirements: [SPEC.md](SPEC.md). A stage is done only when its check passes; record the measured result here.

| # | Stage | Done when | Status |
|---|---|---|---|
| 0 | Spec and plan | Written | Done |
| 1 | Scale test: 1000 placeholder soldiers fight on a 2 km map | SPEC section 2 performance targets measured on the target laptop | Done |
| 2 | Asset pipeline and viewer; Human slice assets (U01 U02 U03 U05, weapons, flag, props, sounds) | User has looked at them in the viewer and accepted the style | Models and music accepted; emotional voices being recorded |
| 3 | Field battle: 3 races with 4 units each, L01 L02 L04, Conquest, 8 weathers, HUD, menu, respawn, results | A full match can be started, played and won | Plays from menu to results; left: voices, Elf and Necropolis interface art, 1000-soldier test |
| 4 | All Human units, Hero, magic, mounts, in-battle skills | Each unit works for bots and player | - |
| 5 | Castles (next, before stage 4): bigger tiered castles, walkable walls, archers on the battlements, destruction, siege, L03, M04, M05 | A wall can be breached and bots use the breach; archers defend from the walls | Planned in SPEC section 9; first set of pieces built |
| 6 | Remaining Elf and Necropolis units and rules | All 36 units in the viewer and in game | 4 of 12 units per new race |
| 7 | L02, L04, remaining modes, all weather, difficulty | Every valid mode and map pair can finish | - |
| 8 | Music, voices, menus, global progression, settings | Progress survives a restart | - |
| 9 | Balance, optimisation, licence audit, export | Performance targets met with final assets; Linux build runs | - |

## Status of the race plan

Outlines accepted in words by the user, drawn to scale (`assets_src/buildings/outlines.py`, progress 034). Ghost horse done (progress 035). Music and effects for Elf and Necropolis done; their voices (6 speakers, 90 lines) are being recorded. Open: castles per race, hero.

## Next: races that differ (planned 2026-12-25)

User's review: the three castles look alike and do not stand for their factions; Elf and Necropolis need their own sound and music; the hero must be playable.
Kept: wall walking, stairs, gates, archers' posts, routes and tests in `native/src/castle.rs`; they work for any layout made of cells.

1. **Castles: done** (progress 037). Human cathedral city, Elf city of giant trees, Necropolis vampire's castle; own plan, pieces, ground and light each. Walls, stairs, bridges, archers' posts and gates work in all three; sieges tested for every race. Left for later: breakable walls, engines, ladders.
2. **Hero (U12), player only.** One model per race (king in plate, elf lord with antlers, lich king), sword, bow, hammer with shockwave, fireball; keys 1, 2, 4, 5. Crossbow follows with the crossbowmen.
3. **Music.** Battle, march, sneaking and ambient for each new race. Elf: harp, flute, light drums, choir. Necropolis: organ, low choir, bells, slow heavy drums.
4. **Voices and effects.** Elf: own light, clear speakers. Necropolis: hollow whispers, rattle and groans instead of human speech. Own steps, hits and deaths for bone and bark, own horn.

Until their voices are recorded both races borrow human ones.

**Next, in order:** 1. finish the recording (`assets_src/voice_takes.py`, then `build_voices.py ... EN`), import, commit; 2. hero (U12); 3. speed test with 1000 soldiers.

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

Not covered yet: weather, magic, destruction, final assets, audio. Repeat: `./build.sh && tools/godot/godot --path game --fullscreen res://bench/scale_test.tscn -- 1000`.
To fix in stage 3: melee fighters clump into tight blobs; ground noise shows seams.

**Stage 2, Human slice assets.** 4 units with 3 detail levels, 28 animation clips, 7 weapon models, 19 props (with the flag), 50 sounds. View them with `./viewer.sh`. Rebuild: `scripts/units.sh`, `assets_src/build_props.py`, `assets_src/build_audio.py`.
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

**Weather look.** All 9 looks redone with one cheap pass (fog, mist, sun glow, colour) and new skies, puddles, firelight and water; values in `game/world/weather_presets.gd`. "Old weather look" in the settings brings the former look back.
GPU ms at 1920x1080 on L01, old to new: sunny 5.59 to 5.31, sunny camp 4.53 to 4.23, gloomy 4.48 to 4.91, rain 4.54 to 5.21, snow 5.46 to 5.43, blizzard 4.52 to 5.04, dusk 5.19 to 5.19, autumn 5.31 to 5.16, night 5.13 to 5.02. Limit was +1.5.
Left out: clouds moving in the sky (only their shadows move), trees reflected in water.

**First-person arms.** Close-up models with closed wrists, round sleeves, new swords, shield backs with planks and grip, a bowstring that bends, and separate surfaces for skin, leather, wood and steel. Autumn trees are orange again.

**Hero (U12) built, player only.** Known faults: the king's beard and crown need a second look. Voices: recording continues with `TAKES=2 assets_src/voice_takes.py tools/voice/takes`, then `build_voices.py game/assets/audio tools/voice/takes EN`, import, commit.
