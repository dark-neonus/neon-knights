# Version 0.7.0: work split and contract

The user's wishes are in the section of each worker. Rules of [ARCHITECTURE.md](ARCHITECTURE.md) still hold unless changed here.

## How we work
- Each worker has an own git worktree `worktrees.local/<name>` on branch `r7/<name>`, made from `dev`. Edit and commit only there. Never touch the main folder's files, `dev`, `main`, or push. The lead merges.
- Edit only files you own (table). Need something elsewhere: put it in your final report as an exact request.
- 12 threads and one GTX 1070 are shared by all: at most 2 processes per worker, `nice`d (`cargo -j 4`). Everything that uses the graphics card or Blender runs through `scripts/turn.sh` (one at a time for all worktrees, 170 s). Batch your renders. Never run two test suites at once.
- Judge your own pictures critically with the Read tool, against real references. One pass plus at most two rounds of correction.
- Labelled pictures: `scripts/progress.sh <image> <name> <label>` (numbers are shared by all worktrees; files land in your worktree). At least one early draft and one final before/after.
- Licences: CC0 or own work only in the game. References from films and games may be looked at (keep them in your scratch folder, never commit), not copied or traced.
- Commit often. End messages with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Never restore or commit `README.md`.
- Add lines for the changelog to your final report, not to the file.
- Final report under 40 lines: what is done, measured, what is NOT done, requests, changelog lines.

## Units (numbers in sim.rs, `U` id = number + 1)
0 to 11 as before. New for every race:

| No | Id | Human | Elf | Necropolis |
|---|---|---|---|---|
| 12 | U13 general | Captain | Warden | Death knight captain |
| 13 | U14 flyer | Angel knight, feathered wings | Elf on an eagle | Vampire among bats |
| 14 | U15 peasant | Man | Elf man | Skeleton |
| 15 | U16 peasant | Woman | Elf woman | Ghost |

General: weaker hero for bots with sword, bow, horse and weak fireball, one per group. Flyer: medium speed, passes walls, dash through the air that harms all it touches and during which it cannot be hurt. Peasants: unarmed, fists, very weak, live in castles. The HERO (11) may now also be led by a bot on the enemy's side: one per team.
Models: same files as other units (`<ID>.glb`, LOD0 to LOD2, 23 bones, clips, meta). Flyers need states idle (hover), run (fly), attack (dash). Until models exist, `UnitLibrary.SLOTS` lends another.

## Options from the setup page to the battle
`options.counts`: `[own, enemy]`, each a PackedInt32Array of 16 (index = unit number; 0 = switched off; 11 stays 0). `options.equal: bool` (page only). `options.heroes: [bool, bool]` own hero allowed, enemy hero present. `options.day_cycle: bool`. `army` and `balance` are gone. Limit: 10000 soldiers in all. If `counts` is missing, a default mix of 400.

## Simulation interface for drawing (owner: engine)
Stays as in lib.rs; new functions are additive. `sim.start_counts(own: PackedInt32Array, enemy: PackedInt32Array, pool: Vector2i, limit: float)`.

## Land interface (owner: world)
Water no longer blocks: it is shallow enough to wade at 0.25x speed (`Terrain::wading(x, z) -> bool`). Bridges replace fords on the main roads. Lone watchtowers: climbable, breakable, open to both sides, placed as castle pieces with team none.

## Castles (owner: castles)
Footprint 4x in both directions, landmark towers up to 4x their height. Streets, stairs and wall walks at least 3x as wide. Walls clearly higher but still climbable with ladders. Public places are published as `works.places: Vec<Place { x, y, z, yaw, kind: u8, castle: u32 }>`; kinds: 0 field, 1 workshop, 2 market, 3 bench, 4 tavern, 5 well, 6 chapel, 7 bed, 8 guard post, 9 magic tower.

## Owners
| Worker | Files |
|---|---|
| engine | `native/src/sim.rs`, `lib.rs`, `mind.rs`, `siege.rs`, `engines.rs`, new Rust files for the crowd; `game/battle/army.gd`, `battle.gd`, `player.gd`, `game/units/`, `game/bench/`, `game/shaders/soldier*.gdshader` |
| castles | `native/src/castle.rs`, `cities.rs`, `solid.rs`; `assets_src/buildings/`, `game/assets/buildings/`, `game/world/castles.gd` |
| world | `native/src/world.rs`; `game/world/` without `castles.gd`; terrain, water, sky and weather shaders; `assets_src/build_props.py` |
| creatures | `assets_src/races/`, `assets_src/build_units.py`, `forms.py`, `rig.py`, `cast.py`; `game/assets/units/`, `elf/`, `necropolis/`; `game/battle/beast_view.gd`, `ghost_horse.gd` |
| magic | `native/src/magic.rs`; `game/battle/magic_view.gd`, `effects.gd`, `flames.gd`, `fireball.gd`, `skill_test.gd`; `game/ui/skills.gd`, `tree.gd`, `skills/`, `src/skills.py`, `hud.gd`, new `spellbook.gd` |
| setup | `game/ui/menu.gd`, `tune.gd`, `veil.gd`, `settings.gd`, `respawn.gd`, `flow_test.gd` |
| music | `assets_src/build_music.py`, `orchestra.py`, new LMMS sources; `game/assets/audio/` music files, the music part of `sounds.gd` |
| lead | `docs/`, `CHANGELOG.md`, `game/project.godot` |
