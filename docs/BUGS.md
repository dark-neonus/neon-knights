# Reports of bugs

**F2**, anywhere in the game: the picture is taken at once, the game stops, a page shows the picture and a field for words. The cross in the corner throws the report away (Esc too, while nothing is written). "Save the report" (or Ctrl+Enter) writes it down and the game goes on where it was.

Nothing is sent anywhere. Reports go to `analytics.local/bugs` if that folder exists in or above the project (never in git), else to `bugs` in the game's user folder. Tests write to `bugs_test`.

## What is in a report

A folder `BUG-0001`, `BUG-0002` and so on. A number is never given twice (`last.txt` remembers it).

| File | What |
|---|---|
| `report.json` | `status` (`open`, `fixed`, `known`, `not-a-bug`, `duplicate`), `text` (the player's words), `notes`, page, version and commit, computer, settings; in a battle also its second, all its choices, the player's unit, place and look, and the name of the battle's record (docs/FOOTPRINTS.md) |
| `screenshot.png` | the screen at the moment of the key |
| `state_00.sav` | the whole battle at that moment |
| `state_03.sav` ... `state_12.sav` | the whole battle so many seconds before, about every three seconds (numbers vary); the oldest is at least ten seconds old once the battle has run that long |
| `trace.jsonl.gz` | the last 13 seconds, lines of JSON; `s` is the second before the report (negative). `me`, 10 times a second: the player's whole state, his eyes (place and direction), length of every picture in ms, time spent by part. `men`, every second: every soldier, as `units` in docs/FOOTPRINTS.md. `events`: six numbers each, kind (enum in `game/battle/battle.gd`), x, y, z, a, b |
| `log.txt` | the end of the game's log, with warnings and errors |

The trace is made by `game/battle/trace.gd`, the copies of the battle by `native/src/sim/spare.rs` (`recall`), the report by `game/profile/bugs.gd`, the page by `game/ui/pages/bug.gd`.

## Working through the reports

1. `scripts/bugs.py`: the open ones. `scripts/bugs.py 7`: one of them. `--men 40`: who stood around the player.
2. Look at `screenshot.png` before anything else, then read the words again.
3. See it for yourself. A picture from a saved moment:
   `scripts/turn.sh tools/godot/godot --path game --resolution 1920x1080 -s tests/report_test.gd -- OUT state=/path/to/BUG-0007/state_12.sav`
   writes `OUT/state.png` and `OUT/state_map.png`. To play on from it: `tools/godot/godot --path game -- state /path/to/BUG-0007/state_12.sav`. The simulation is deterministic, but the player's keys are not recorded: soldiers do the same again only as long as he does not matter.
   A save needs the same land: after a change of the map use the commit in `code`.
4. Find the cause, not the sign of it. Several reports may have one cause: fix it once, close the others `--as duplicate` with the number.
5. Write a test that fails before the fix where that is possible. Show the player the repaired place in a picture.
6. Close: `scripts/bugs.py 7 --close "what was done"`. Not a bug, or something that stays: `--as not-a-bug`, `--as known`, with the reason. Something to ask: `--note "..."` and leave it open.
7. Never delete a report; the player does that.
