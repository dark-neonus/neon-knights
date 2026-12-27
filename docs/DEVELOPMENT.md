# Taking over the development

State of 27 December 2026. Read this first, then [SPEC.md](SPEC.md) (what the game must be), [ARCHITECTURE.md](ARCHITECTURE.md) (where things are) and [BACKLOG.md](BACKLOG.md) (wishes).

Neon Knights is a first-person battle game: you are one soldier among hundreds, or the hero, in field battles and sieges. Three peoples: Humans, Elves, Necropolis. Godot 4.8 draws it, a Rust library (`native/`) runs the battle, Python scripts in Blender build the models. It has only been built and run on Linux.

## 1. Get it running

You need git, [mise](https://mise.jdx.dev) (it fetches Rust 1.99.0) and a graphics card with Vulkan.

1. `git clone git@github.com:dark-neonus/neon-knights.git`, then `git switch dev`. All work happens on `dev`; `main` holds released versions.
2. Put [Godot 4.8 stable](https://godotengine.org/download/archive/) for Linux at `tools/godot/godot`.
3. `./build.sh` builds the Rust library.
4. `tools/godot/godot --headless --path game --import` once, and again whenever models or pictures change.
5. `./play.sh` starts the game.

Only for making models: [Blender 5.3](https://www.blender.org/download/) with its program at `tools/blender/blender`, `ffmpeg`, and the free packs listed in [ASSETS.md](ASSETS.md): `python3 scripts/fetch_pack.py <page name> assets_src/packs/<page name>`, unzipped into the pack's `x/` folder. Finished models are in git, so you can play and change the code without this.

**Not in git, ask the owner for `neon-knights-references.zip`:** the approved drawings, texture sheets and pictures of the last trial. Section 4 needs them. Unzip it in the main folder.

## 2. Everyday commands

| What | Command |
|---|---|
| All tests of the battle (about 6 minutes) | `scripts/rust_tests.sh` |
| Tests whose name contains a word | `scripts/rust_tests.sh siege` |
| Start Godot or Blender for a test: silent, one at a time (unit builds: three at once, one in each worktree), at most 170 s | `scripts/turn.sh tools/godot/godot --path game ...` |
| Walk through menus and a battle, saving pictures | `scripts/turn.sh tools/godot/godot --path game -- flow <folder>` |
| Units side by side | `scripts/turn.sh tools/godot/godot --path game res://tests/lineup.tscn -- out.png 1.6 "H-U05,E-U05,N-U05"` |
| Rebuild one unit | `scripts/more_units.sh H-U06`, `scripts/races.sh elf E-U06` |
| Unit cards, rendered in Blender from the game's own models, no paintings (after new or changed models) | `scripts/unit_cards.sh [race] [ids\|all]` |
| Keep a labelled picture of progress | `scripts/progress.sh <picture> <name> "<label>"` |
| See where agents lose time; how to work faster: [FASTER.md](FASTER.md) | `scripts/agent_time.py [minutes]` |

Use an absolute path for `out.png`. In the running game the Gallery shows every model.

## 3. Where the project stands

- Released: 0.7.0. On `dev`, waiting to become 0.8.0: everything under "Unreleased" in [CHANGELOG.md](../CHANGELOG.md), mainly better fighting, orders of the hero, pikemen, new sieges, sandstorm and mud.
- Last full test run: 64 passed, 0 failed, 3 skipped on purpose.
- Branches `r9/humans`, `r9/elves`, `r9/undead` hold a first remake of 21 foot soldiers. **Rejected: do not merge.** `r9/knight` holds a trial (section 4). All other `r7`, `r8`, `r9` branches are old.

Known faults:
- Castle balance rests on 12 noisy test sieges: defenders held 7 (humans 3 of 4, elves 1, necropolis 3), the aim is 6 to 8.
- Single frames of 88 to 230 ms remain in big battles, cause unknown.
- Never tried by hand: riders against a wall of pikes in a real battle, the feel of parry and orders, loading an old save.

## 4. The task now: a new look for all units

The present models are too simple next to the approved drawings. What was learned:
- Bodies put together from separate simple shapes looked squat and cheap (the rejected branches).
- Cutting shape and texture out of the drawing (`r9/knight`, `assets_src/units/from_sheet.py`) gave good proportions but a noisy, broken surface. Still useful: it builds shape, skeleton and three levels of detail in about 48 seconds and accepts a finished mesh with `--mesh <file>`.
- A program that turns pictures into 3D shapes (TripoSG) was too slow on a GTX 1070.

Decided by the owner:
1. **Shape, proportions and design from the drawings; surface clean and smooth**, like the better earlier models (king, vampire, elf queen), with two or three big areas of colour and one eye-catcher for each unit.
2. **One smooth body for each kind, and a small library of parts**: hands with four fingers and a thumb, boots, knees, elbows, belts, light and heavy. Armour lies over the continuous body, so joints never open.
3. **Parts are shared only within a kind.** Skeletons, zombies and ghosts share little, nor do elves and dendroids. Helmet, shoulders, cape and weapon are unique for each unit.
4. **Textures from sheets**: one of materials and one of ornaments for each people. Cut from the drawings only faces and emblems. Wool is grey so that it can take the colour of the team.
5. Light models: at most about 9000 triangles near, 2000 farther off, 400 far away.
6. One build, one look, one round of corrections. Do not polish a single piece for long.

Order: Humans (all seven foot units together), Elves, Necropolis, then the three kings with more detail, then riders, mages, captains, flyers and peasants, giants last.

| Reference in `worktrees.local/shots/` | What |
|---|---|
| `ref2_army_<people>_1.png`, `_2.png` | Foot units U01 to U07; then U08, U09, U10, U13, U14, U15, U16 |
| `ref2_army_giants.png` | Giants |
| `ref2_hero_<people>.png` | The kings, front and back, approved |
| `sheet_H-U05.png`, `sheet_H-U05_side.png` | The knight from the front, back and side |
| `mat_human.png`, `orn_human.png` | Materials and ornaments of the Humans, 2048 x 2048. The other peoples have none yet |
| `trial_*.png`, `earlier_models.png` | The trial, and the earlier models whose finish is wanted |

First steps: make the human body, the shared parts and the seven foot units; show them beside `ref2_army_human_1.png`; let the owner judge before starting the Elves.

After that: tune the castles, look for the slow frames, release 0.8.0.

## 5. Rules of the project

- Commit small and often on a branch, merge into `dev` when the tests pass. The owner decides when `main` changes.
- `README.md` was removed by the owner on purpose.
- Every asset from outside must be free (CC0 if possible) and listed in [ASSETS.md](ASSETS.md) before use. Every change a player notices gets a line in the changelog.
- Decided, please keep: no stamina, arrows without limit, the ghost horse without waiting time, no permanent key hints during battle, skills over the whole field only for the hero, the great beasts seven times the size of a man (not the 15 times named in ROUND8.md). Menus follow the style of each people. Metal must not shine too much.

## 6. Working with Claude Code

Open the project folder and start with: "Read docs/DEVELOPMENT.md and go on with section 4." To save usage, let cheaper models (Sonnet, medium effort) do the building, one agent for each people, and check pictures yourself. Several agents at once need a git worktree each.
