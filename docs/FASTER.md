# Working faster

How to get work with several agents done sooner without losing quality. Read it before starting agents or a long build,
and add a line to the log at the end when you find something new, also when it did not help.

## Measure first

1. `scripts/agent_time.py 30` shows how long each agent waited for commands in the last 30 minutes, and on what.
2. `uptime`, `nvidia-smi`, `ps`: is the processor (12 threads) or the graphics card really busy? A long queue on an idle computer means a wrong lock.
3. For a slow script use `cProfile`, sorted by cumulative time. Change only what is at the top of the list.

## Rules for the one who hands out work

- One agent for each race, each in its own git worktree. A free agent takes the next open piece, even of another race, in a new file.
- Say in the order: what to keep, what to change, upper limit of triangles, one build, **one round of corrections**, which few tests, a short report.
- Give the next task together with the present one, so that nobody waits for a check. Merge finished parts while the agent goes on.
- Settle the style on **one** example in a lineup with finished units before the others are made. A wrong style costs more than any slow build.
- Work needed by several (animal heads, shared parts) goes to one agent, which commits each piece at once.
- Unit cards and the big battle test are made once, at the end or when merging, not after each change.

## Rules for the one who does the work

- Heavy commands go through `scripts/turn.sh`. It knows two kinds: the graphics card takes one at a time, unit builds have three lanes (one build in each worktree).
- Build by name: `scripts/kit_units.sh elf E-U02 E-U07`. Without names, a change in shared code (`assets_src/units/kit/*.py`, `common.py`) builds the whole race again; so collect changes to shared code and make them together.
- Name up to three units in one call: they are built side by side.
- Wait for a file or a line in a log with a check every 2 s, never with `sleep 150`. Do other work meanwhile.
- `scripts/unit_cards.sh` takes its turn by itself. Never call it through `turn.sh`: it would wait for itself.
- One lineup for each unit (standing, attack, death) is enough; do not repeat a test when nothing changed.

## Log

| Date | Tried | Result |
|---|---|---|
| 2026-12-27 | Agents measured while four worked at once | 25 to 28 of 30 minutes went by waiting; processor load 2 of 12, graphics card 1 % |
| 2026-12-27 | Unit builds taken out of the graphics card's queue, three lanes | Several builds at once, load 7 to 9. The gain in minutes was not measured |
| 2026-12-27 | One unit measured (H-U01) | 40 s; with the profiler 54 s, of which shade baking 19, movements 9.5, loading modules 9 (it builds horse and giant clips every time) |
| 2026-12-27 | Blender with 6 threads instead of 2 | **No.** Not finished after 170 s with other builds running, against 40 s with 2 threads. More builds at once, not more threads for each |
| 2026-12-28 | Battle tests (`rust_tests.sh`) beside running builds | **No.** Load 38 of 12, everything slows down. Run them when no build is running |
| 2026-12-28 | Unit cards of finished units made while the last units were still being built | Good: they use the graphics card, builds use the processor |
| 2026-12-27 | Closing Chrome | Not needed: 7 % of one thread |
| 2026-12-31 | 14 agents at once, started without looking at the token limit | **No.** 6 to 50 % of a session in 24 minutes, three agents paused half done. Read the usage first, start 5 to 6, keep 15 % for merging (dikt: "Mistake of round 15") |
| 2027-01-01 | Whole battle suite: quicker route maps, lands shared between tests, one thread for each battle | 705 to 647 s (154 tests), only 8 %. What is left are single long battles: summoned_fighters_climb 549 s, sieges_use_ladders 530 s. After a small change run only the tests named like it; the whole suite once at the end |

Not tried yet: baking shade on the graphics card; loading horse and giants only for units that need them; keeping finished movements on disk for all builds.
