# Architecture and work split

Requirements: [SPEC.md](SPEC.md). Several workers build at once, so each file has one owner. Do not edit files you do not own; ask the lead for a change.

| Owner | Files |
|---|---|
| Lead | `native/src/sim.rs`, `native/src/lib.rs`, `game/battle/`, `game/units/`, `game/bench/`, `game/project.godot`, `game/shaders/soldier.gdshader`, `docs/`, voices and sound in `assets_src/` |
| World | `native/src/world.rs`, `game/world/`, `game/shaders/terrain.gdshader` and new world shaders |
| Races | `assets_src/races/`, `game/assets/necropolis/`, `game/assets/elf/` |
| Buildings | `assets_src/buildings/`, `game/assets/buildings/`, `game/assets/siege/` |
| UI | `game/ui/` |

## Rules

- **Godot, Blender renders and browser screenshots** go through `scripts/turn.sh <command>`: one at a time, low priority, stopped after 170 s. Keep a run under a minute. The graphics card also records voices and gets hot. Only the lead runs benchmarks.
- **Processor:** at most 3 processes per worker, started with `nice`. Start nothing that outlives your work, and stop only what you started.
- **Git:** branch `dev`, no push. Commit only your own paths: `git add <paths> && git commit -m "..." -- <paths>`. If the index is locked, wait and retry. `README.md` was deleted by the user: never add or restore it.
- **Licences:** CC0 or generated only. Report every new source to the lead for ASSETS.md. No assets taken from *War the Knights* or *Heroes 3*.
- **Rust:** `mise x rust@1.99.0 -- cargo ...` in `native/`. Only the lead runs `build.sh`. The World worker edits a copy of `native/` outside the project and copies `world.rs` back once its tests pass, so the shared build never breaks.
- Do not install anything outside the project folder.
- Style: short, plain code, few files, comments only where the reason is not obvious.

## Data flow

`BattleSim` (Rust, 30 Hz) owns terrain, soldiers, arrows, flags, score and the player's body. GDScript sends input, reads state, draws and plays sound. Distances are metres, Y is up, a unit with yaw 0 faces +Z. Team 0 is the player's side.

## Map (Rust, `world.rs`)

`Map::load(id, seed) -> Map { terrain, bases: [(x, z); 2], flags: Vec<(x, z)> }` for `L01` to `L04`. Same seed, same map. Bases (30 m radius) and flags (16 m) lie on flat, dry, walkable ground and are all connected. `Terrain::trunks` holds round obstacles `(x, z, radius)` that push units out.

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

All values of a weather are in `game/world/weather_presets.gd` (`BASE` plus one entry per weather). `look_pass.gd` is one compute pass at the end of the frame: distance fog, ground mist, sun glow, filmic curve, contrast, colour, vignette, grain. Godot's fog, glow, SSAO and adjustments are off. Things drawn as transparent cards use `fog.gdshaderinc` to allow for the fog that is added after them. Photograph and time a look: `res://world/world_test.tscn -- L01 W06,W06-old 1 <folder> camp 7`.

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
`hud.update` keys: `hp, hp_max, charge (0..1), unit (name), items [{name, key, ammo (-1: none), active, on, wait (0..1 left)}], score Vector2, limit, mode, left (s, -1: no end), pool Vector2i, alive Vector2i, time (s), flags [{name, owner -1/0/1, progress -1..1, pos Vector2, contested}], yaw, pos Vector2, beast (0..1, 0: not riding), blocking, race` (`human`, `elf` or `necropolis`: picks the skin). `hud.help` is set by F1; the battle opens the controls page and clears it.
Each scene must also run alone with made-up data, for screenshots. `ui/hud_test.gd` checks and photographs the display in a real battle. Pieces of the HUD: `src/hud2.py` (Blender), then `src/openings.py`, `src/post.py`, `src/imports.sh`.

## Units

A race folder holds the same files as `game/assets/units/`: `<ID>.glb` (LOD0 to LOD2, 23-bone skeleton, CUSTOM data as made by `assets_src/build_units.py`), `atlas.png`, `clips.bin`, `clips.glb`, `meta.json`. Clip names used by the simulation are in `game/units/unit_library.gd`.

The player's own arms and gear come from `game/assets/first_person/` (run `scripts/first_person.sh` after `units.sh` or `races.sh`); surfaces are shaded in `game/battle/hands.gd`. Photograph them: `res://battle/hands_test.tscn -- <folder>`.

## Buildings

`game/assets/buildings/<ID>.glb` with nodes `intact`, `damaged`, `rubble`, plus `chunks` (separate pieces that fly off when it breaks). Pieces sit on a 4 m grid, origin at the centre of the base. `meta.json`: per ID `name, race, kind (wall, gate, tower, stairs, roof, keep, house), hp, size [x, y, z], tris, source` and `walk` (list of walkable boxes `[x, y, z, sx, sy, sz]`).
