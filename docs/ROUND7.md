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

## Units (numbers in sim/mod.rs, `U` id = number + 1)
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

## Owners and wishes
The wishes are the user's list of 2026-12-26, shortened. First wave: engine, castles, world, creatures, magic, setup, music. Second wave, once those are merged: behaviour and balance.

**engine** (`native/src/sim/` without magic.rs, `lib.rs`, `game/battle/` without the magic files, `game/units/`, benches in `game/tests/`, `soldier.gdshader`)
- At least 30 FPS with 10000 units of different kinds on the map with two castles while some of them fight, without a noticeable loss in play or looks. If that is impossible, prove it.
- Everybody 1.5x faster, the hero too. The 16 unit kinds and counts per kind of the contract.

**castles** (`native/src/land/castle/`, `solid.rs`, `assets_src/buildings/`, `<people>/buildings/`, `game/world/castles.gd`, `castle_view.gd`)
- 4x larger in all directions, wider streets and wall walks, higher walls. Cooler: a real Gothic vampire castle, a better elf forest city, a better human castle (inspiration: Castlevania, Heroes of Might and Magic, Bloodborne, Dark Souls).
- Houses, workshops, fields and places to rest for the peasants. Several entries for the besiegers. Main magic towers for a few fire mages, who can still be hit there.

**world** (`native/src/land/world.rs`, `game/world/`, land and sky shaders, `assets_src/props/`)
- A professional, moody look; stronger light. Daylight as in the newer desert Assassin's Creed games, land in the mood of Bloodborne: look at real references.
- **Relief with clearly visible, sometimes great differences in height**: mountains, cliffs, canyons, waterfalls, **caves one can walk through**, forests, fields, high grass. Sometimes a lone watchtower that anybody can climb, enter and destroy; units do not destroy it while friends are inside.
- **Beasts with riders climb far greater steps and slopes than other units** (navigation needs its own flow field for them; the rule goes into the contract as `Terrain::steep(kind)`).
- Water slows to 0.25x instead of blocking; today's shallow crossings become bridges. Optional cycle of day and night.

**creatures** (`assets_src/units/`, `assets_src/base/`, `<people>/units/`, `<people>/arms/`, `beast_view.gd`, `ghost_horse.gd`)
- The units built on the human body are good. Those made from scratch look like deformed spheres: model them anew in Blender (beasts, horses, giants), first low poly, then once with more detail and better textures. The ghost horse too. Ghosts transparent.
- New models: generals, flyers (angel knight, elf on an eagle, vampire among bats), peasants.

**magic** (`native/src/sim/magic.rs`, `magic_view.gd`, `effects.gd`, `flames.gd`, `fireball.gd`, `game/profile/skills.gd`, `tree.gd`, `ui/art/skills/`, `game/ui/hud/`)
- Cooler magic effects. Blood. More interesting skills that do not overlap, more summoning; they cost mana, which returns slowly and a little with every kill. A spellbook to choose from: not full screen, quick. New skill pictures.
- The hero can turn into the flyer of his people and back.

**setup** (`game/ui/pages/`, `game/profile/settings.gd`, `flow_test.gd`)
- Number of units of every kind for each team, a box to switch each kind off, a box for equal armies, the heroes apart, day and night, the version number.
- The asset viewer inside the game: a page `gallery.gd` opened from the main menu that shows every model with its clips, detail levels and states of damage, and plays every sound. The browser viewer goes once this one can do the same.

**music** (`assets_src/audio/` music, `<people>/music/`, music part of `sounds.gd`)
- New, better soundtracks made with LMMS: full orchestras; some epic, some calm, some ambient.

**behaviour** (second wave)
- Generals: a weaker hero for bots with sword, bow, horse and weak fireball, each leading a group. Better hive mind; groups scatter from magic and area harm; Roman formations with shields.
- Shields used more: they stop bodies and arrows; shield bearers run with shields up. Mages stronger, faster, more aggressive, with less health.
- Flyers pass walls, dash and harm all on the way, and cannot be hurt during the dash. Peasants work and rest, and fight with fists.
- Units notice badly who is not in plain view (high on a tower), until he attacks. The enemy has a hero too.
- Soldiers start spread through the castle, some at their posts.

**balance** (second wave)
- Archery easier for the player without aiming for him. More harm and reach for shooters who stand high.
- Fair sieges: attack at several entries, engines stronger, tougher and faster and out of reach of the castle's shooters while able to hit it. All fireballs harm engines, walls and buildings.
- Bug: men on the ground see and hit the player on the human castle behind a tower wall. Look for others of its kind.

**lead**: `docs/`, `CHANGELOG.md`, `project.godot`, merging, progress pictures.
