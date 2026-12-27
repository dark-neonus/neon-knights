# Architecture and work split

Requirements: [SPEC.md](SPEC.md). Several workers may build at once, each in an own git worktree; who owns what in the current round: [ROUND7.md](ROUND7.md).

## Where things are

```
game/                      the Godot project
  assets/assets.gd         where the file of an ID lies (class Assets)
  assets/<people>/         human, elf, necropolis: everything that belongs to one people
    units/                 models of soldiers and weapons, atlas, clips, meta.json
    arms/                  close-ups for the player's own hands
    buildings/ machines/   castle pieces, war machines, their textures
    music/ voices/ effects/
  assets/shared/           what belongs to nobody (X-...): props, plain engines, arrows, sounds;
                           lists of all: buildings.json, machines.json, audio.json; layouts/
  battle/                  battle.gd, player.gd, sounds.gd;  view/ draws what the simulation does
  world/                   land, sky, weather, castles;  shaders/  units/unit_library.gd
  profile/                 what is kept for the player: settings, skills, saves
  ui/pages/ ui/hud/        menus; display in battle;  ui/kit/ common parts, fonts, icons, shaders
  ui/art/                  skins of the peoples, pictures of maps and skills
  tests/                   everything run by `-- flow`, `-- siege` ..., benches, previews
native/src/lib.rs          what Godot may call
native/src/land/           world.rs (terrain), castle/ (plans of the castles), solid.rs (exact shapes)
native/src/sim/            mod.rs (state and tick), rules, player, combat, beasts, siege, engines, mind, magic, save, tests
assets_src/                generators: base/ (shared tools, places.py), units/, buildings/, props/, audio/, ui/; packs/ is not in git
scripts/                   rebuild and test commands;  progress/ labelled pictures;  docs/
```

An ID names its file: first letter the people (H, E, N, X shared), then the kind (U unit, W weapon, B building, D decor, S siege machine, P prop, T music, V voice, F effect). `H-B01` is `human/buildings/H-B01.glb`. Never write such a path by hand: use `Assets.model(id)`, `Assets.sound(id)`, `Assets.arms(id)`, in Python `places.place(id, "glb")`.

## Rules

- **Godot, Blender renders and browser screenshots** go through `scripts/turn.sh <command>`: one at a time (unit builds use only the processor and have three lanes), low priority, stopped after 170 s. Keep a run under a minute. The graphics card also records voices and gets hot. Only the lead runs benchmarks.
- **Processor:** at most 3 processes per worker, started with `nice`. Start nothing that outlives your work, and stop only what you started.
- **Git:** branch `dev`, no push. Commit only your own paths: `git add <paths> && git commit -m "..." -- <paths>`. If the index is locked, wait and retry. `README.md` was deleted by the user: never add or restore it.
- **Licences:** CC0 or generated only. Report every new source to the lead for ASSETS.md. No assets taken from *War the Knights* or *Heroes 3*.
- **Rust:** `mise x rust@1.99.0 -- cargo ...` in `native/`; `build.sh` copies the library into the game.
- Do not install anything outside the project folder.
- Style: short, plain code, few files, comments only where the reason is not obvious.

## Data flow

`BattleSim` (Rust, 30 Hz) owns terrain, soldiers, arrows, flags, score and the player's body. GDScript sends input, reads state, draws and plays sound. Distances are metres, Y is up, a unit with yaw 0 faces +Z. Team 0 is the player's side.

## Commanders (Rust, `sim/mind.rs`, `sim/eyes.rs`)

Every second each side looks through the eyes of its living men (`Eyes`: enemies seen by plots of 48 m, joined to hordes, forgotten after a while) and gives every squad one task that lasts until it is done or lost: attack, meet a horde, guard, garrison, scout, fetch a place, reserve. `Squad::to` is a way of its own (`Sim::way_to`, searched beside the battle and opened after a fixed number of ticks), `Squad::entry` the gate or breach it attacks or guards. Closed gates cost a detour (`Works::tolls`). The people of the castles (`sim/people.rs`) are `civil`: they count for no flag and no victory. To watch a battle as text: `MAP=L04 MODE=6 SECONDS=300 cargo test --profile quick march_log -- --ignored --nocapture`; `SHOT=<file>.ppm` draws its end.

## Map (Rust, `land/world.rs`)

`Map::load(id, seed) -> Map { terrain, bases: [(x, z); 2], flags: Vec<(x, z)> }` for `L01` to `L04`. Same seed, same map. Bases (30 m radius) and flags (16 m) lie on flat, dry, walkable ground and are all connected. `Terrain::trunks` holds round obstacles `(x, z, radius)` that push units out.

## Places, sight and lives

`sim/places.rs`: 5 to 8 places per map (camp, shrine, watchtower, relic), chosen by `lay_places` from the land; `sim.sites()` in Godot, drawn by `battle/view/sites_view.gd`, event `Place`. Relics are for the player only. `sim/sight.rs`: `set_sight(share)` from weather (`sight` in the presets, 1 if missing) and hour; `sees` and `barrier` stop eyes and arrows at the exact buildings, which exist only inside Godot (tests without it fall back to outlines). Castle Defence and Assault have lives instead of a clock: N for the defender, 3 N for the attacker (`battle.gd`); balance numbers `SIEGE_WAIT` and `HOME` stand at the top of `sim/rules.rs`, measured by the ignored test `castles_are_hard_to_hold`.

## World view (`game/world/world_view.gd`)

```
class_name WorldView extends Node3D
func build(sim: BattleSim, opts: Dictionary) -> void   # opts: map "L01", weather "W01", seed int, quality 0..2
func set_quality(q: int) -> void
func set_weather(id: String) -> void  # blends all values, see weather_presets.gd
func set_classic(on: bool) -> void  # the look from before December 2026 (Settings.old_weather)
var sun: DirectionalLight3D
```
Reads `sim.heights()` (row by row, `(n+1)^2`, 4 m cells), `sim.map_size()`, `sim.height(x, z)`, `sim.blocked(x, z)`, `sim.places()` (`{bases: [Vector3], flags: [Vector3]}`). Calls `sim.add_obstacle(x, z, radius)` for each trunk and boulder it places, before the first step.

## Weather look

All values of a weather are in `game/world/weather_presets.gd` (`BASE` plus one entry per weather). `look_pass.gd` is one compute pass at the end of the frame: distance fog, ground mist, sun glow, filmic curve, contrast, colour, vignette, grain. Godot's fog, glow, SSAO and adjustments are off. Things drawn as transparent cards use `fog.gdshaderinc` to allow for the fog that is added after them. Photograph and time a look: `res://tests/world_test.tscn -- L01 W06,W06-old 1 <folder> camp 7`.

## Interface (`game/ui/`)

```
menu.tscn     signal start(options: Dictionary)
              options: map, weather, mode "M01", army int (20..1000), balance 0..1, limit int, race, enemy_race, unit "U01", seed
hud.tscn      func update(s: Dictionary)  # every frame
              func feed(killer: String, victim: String, team: int)
              func hit(kill: bool)        # hit marker
              func hurt(angle: float)     # radians, 0 = from the front, positive = from the left
              func announce(text: String, team: int)
              func order(text: String, side: int) # one line under the compass
              func learn(about: Dictionary)       # once: race, heights, size, bases, castles, pieces, as the simulation gives them
              func survey(own, enemies)           # ten times a second: places of the soldiers
              func crowd(sim, part, step)         # every frame: signs above the soldiers (marks.gd), one draw call, places in a texture
respawn.tscn  func open(units: Array, points: Array, wait: float, race := "human"); signal chosen(unit: String, point: int)
              units: [{id, name}], points: [{name, owner}]
results.tscn  func open(r: Dictionary); signal again; signal menu   # won, reason, score, kills, deaths, time, race
pause.tscn    func open(race := "human"); signal resume; signal menu   # includes settings and controls
settings.gd   autoload-free static class Settings: sensitivity, fov, master, music, effects, voices, quality, difficulty, fullscreen, old_weather, map, marks; load() and save() to user://settings.cfg
```
`hud.update` keys: `hp, hp_max, charge (0..1), unit (name), items [{name, key, ammo (-1: none), active, on, wait (0..1 left)}], score Vector2, limit, mode, left (s, -1: no end), pool Vector2i, alive Vector2i, time (s), flags [{name, owner -1/0/1, progress -1..1, pos Vector2, contested}], yaw, pos Vector2, beast (0..1, 0: not riding), blocking, mana, mana_most, flying, waits, race` (`human`, `elf` or `necropolis`: picks the skin). `hud.help` is set by F1; the battle opens the controls page and clears it.
Each scene must also run alone with made-up data, for screenshots. `tests/hud_test.gd` checks and photographs the display in a real battle. Pieces of the HUD: `src/hud2.py` (Blender), then `src/openings.py`, `src/post.py`, `src/imports.sh`.

## Units

Every `game/assets/<people>/units/` holds the same files: `<ID>.glb` (LOD0 to LOD2, 23-bone skeleton, CUSTOM data as made by `assets_src/units/human.py`), `atlas.png`, `clips.bin`, `clips.glb`, `meta.json`. Clip names used by the simulation are in `game/units/unit_library.gd`.

The player's own arms and gear come from `game/assets/<people>/arms/` (run `scripts/first_person.sh` after `units.sh` or `races.sh`); surfaces are shaded in `game/battle/view/hands.gd`. Photograph them: `res://tests/hands_test.tscn -- <folder>`.

## Buildings

`game/assets/<people>/buildings/<ID>.glb` with nodes `intact`, `damaged`, `rubble`, plus `chunks` (separate pieces that fly off when it breaks). Pieces sit on a 4 m grid, origin at the centre of the base. `shared/buildings.json`: per ID `name, race, kind (wall, gate, tower, stairs, roof, keep, house), hp, size [x, y, z], tris, source` and `walk` (list of walkable boxes `[x, y, z, sx, sy, sz]`).

**Creatures:** great beasts are posed by `BeastBones` (`native/src/beast_bones.rs`), drawn by `game/battle/view/beast_view.gd`. Beasts, giants and horses with skins of their own share `<people>/units/beasts.png`. `UnitLibrary.look(id)` gives the material of a unit (see-through for ghosts). `U13r` is the mounted captain, `<L>-G01` the hero's ghost horse. Peasants' work clips are listed under `work` in `meta.json`.
