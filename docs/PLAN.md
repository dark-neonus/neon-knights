# Neon Knights: plan and status

Requirements: [SPEC.md](SPEC.md). A stage is done only when its check passes; record the measured result here.

| # | Stage | Done when | Status |
|---|---|---|---|
| 0 | Spec and plan | Written | Done |
| 1 | Scale test: 1000 placeholder soldiers fight on a 2 km map | SPEC section 2 performance targets measured on the target laptop | Done |
| 2 | Asset pipeline and viewer; Human slice assets (U01 U02 U03 U05, weapons, flag, props, sounds) | User has looked at them in the viewer and accepted the style | In progress |
| 3 | Playable slice: Humans v Humans, L01, Conquest, W01, HUD, respawn | A full match can be started, played and won | - |
| 4 | All Human units, Hero, magic, mounts, in-battle skills | Each unit works for bots and player | - |
| 5 | Castles, destruction, siege, L03, M04, M05 | A wall can be breached and bots use the breach | - |
| 6 | Elf and Necropolis assets and rules | All 36 units in the viewer and in game | - |
| 7 | L02, L04, remaining modes, all weather, difficulty | Every valid mode and map pair can finish | - |
| 8 | Music, voices, menus, global progression, settings | Progress survives a restart | - |
| 9 | Balance, optimisation, licence audit, export | Performance targets met with final assets; Linux build runs | - |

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
