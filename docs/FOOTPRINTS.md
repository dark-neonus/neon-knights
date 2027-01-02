# Records of battles

The game can write down how a battle went, to look at it later: how long fights last, where the player dies, which units, spells and orders are used, which plans win, where the frame rate drops.

- **Off by default.** Settings, "Record battles". The files go to `battles` in the game's user folder.
- **Always on** when a folder `analytics.local` lies in or above the folder of the project or the program. The files go to `analytics.local/battles`. Git leaves out every `*.local` folder, so the records never get into the repository.
- **Nothing is sent anywhere.** A record holds no names and no paths; it does hold the kind of processor and graphics card.
- Tests do not record, unless `NK_RECORD=FOLDER` is set.

About 1 MB for twenty minutes with 800 men. Packing and writing happen beside the game, every 20 seconds.

## Reading them

```
scripts/footprints.py                 every battle in a line, and sums
scripts/footprints.py FILE            one battle
scripts/footprints.py FILE --map OUT  picture: where men stood (blue ours, red theirs), the player's way (yellow), his deaths (crosses)
scripts/footprints.py --json          one line of JSON for each battle
```

`--map` needs PIL: `tools/voice/env/bin/python scripts/footprints.py ...`. In Python, `read(path)` gives all lines `men(line)` the soldiers of a snapshot, `fallen(line)` the dead of a second.

## What is in a file

`DATE_MAP_OURS_THEIRS.nkb`: gzip parts in a row (`zcat` reads it), lines of JSON. `k` is the kind of line, `t` the second of the battle.

| `k` | When | What |
|---|---|---|
| `head` | at the start | version, all choices of the battle, settings, size of the land, flags, computer |
| `me` | 4 times a second | place, speed, look, health, unit, weapon, kills, deaths, blows, enemies and friends within 22 and 60 m, riding, flying, frozen; `dead` while waiting to return |
| `do` | when it happens | `enter` (unit, place, seconds waited), `order` (which, how many heard it), `spell` (which, where), `refused` (skill and why: 1 not now, 2 no mana, 3 still waiting, 4 nobody there), `followed` (men who still follow an order 10 s later) |
| `ev` | when it happens | hits, harm, deaths, flags, gates, walls, blasts, skills, orders of the commanders |
| `state` | every 5 s | score, men alive and waiting, kills, every flag (holder, progress, contested), plans of both commanders, frames a second, longest frame in ms |
| `units` | every 10 s | every soldier in 8 bytes, base64; see `footprint` in `native/src/lib.rs` |
| `fallen` | every second | everyone who fell, wherever it was, in 8 bytes, base64: killer, victim, place, by what, whether the player did it; see `take_fallen` in `native/src/lib.rs` |
| `sums` | every 30 s and at the end | `mine`: the player's hits, harm, kills, average and greatest distance by kind of unit and by weapon or spell (numbers in `native/src/sim/deeds.rs`); `sides`: for each side the harm, then the kills, of every kind of soldier. Counted from the beginning, or from where a saved battle was loaded |
| `died` | when the player falls | the killer's kind (-1 nobody), by what, metres to him, place, friends and enemies within 22 m |
| `page` | after the battle | what the page after it told: result, score, kills, deaths, weapons and spells, what felled the player, the tip. The page itself lies beside the record as a picture with the same name, `.jpg` |
| `verdict` | after the battle, if the player answers | `marks`, 1 to 10, only those he gave: `liked`, `hard` (10: far too hard), `foes` and `friends` (how well they fought), `use` (how much he mattered), `length` (1 too short, 10 too long), `smooth`. In records up to 2 January 2027 only `fun`: 0 no, 1 so so, 2 yes |
| `end` | at the end | won, lost, draw or left, kills, deaths |

`format` in the head goes up when the meaning of a line changes. 2 (after 0.10.1): `fallen` and `sums` are new, `kill` is gone from `ev`, which had only the kills near the player and one in 16 of the others.
