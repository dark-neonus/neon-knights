# Frame rate with 4000 men

GTX 1070, 6 cores / 12 threads, 1920x1080, map L01, a frozen fight seen from eye height.
Tool: `ALONE=1 scripts/speed_bench.sh 4000 <folder> [only=...]`. Each part is switched off and on again in one run.
Single runs differ (other giants in view, card clocks): compare inside one run only. Costs are good to about 1 ms.

## Changes (2026-12-31)

| Change | Before | After | Conditions |
|---|---|---|---|
| Shadows cast by meshes one level coarser | 7.38 Mtris, GPU 10.99 ms | 5.73 Mtris, GPU 10.26 ms | one run A/B/A, load 22; a second run gave 7.34 to 5.72 Mtris, 0.66 ms. The close-up look was not compared |
| After a hitch at most 2 ticks are made up (was 4) | up to 4 ticks in one frame | up to 2 | by the code; effect on the worst frame not measured |

## Where a frame goes

GPU, ms (idle computer, before the shadow change, whole picture 10.97): soldiers 4.3, rest of the world 4.2,
particles and effects 1.9, sun shadows 1.8, MSAA 2x 1.2, grass 1.0, soldiers' shadows 0.8, look pass 0.6, ground 0.6.
Half render scale saves 3.7. The parts overlap, so they do not add up.

Processor: render CPU 7.1 ms and scripts that draw 5.3 ms (soldiers 1.8) on an idle computer.
Main thread at load 22: scripts 10.1 + drawing 7.2 + waiting 1.9 = frame 19.2 ms.
A later run at lower load: scripts 4.4 + drawing 6.2 + waiting 0.4, frame 10.9 ms (91 FPS, frozen fight, GPU 10.6):
so the 26.5 ms frame measured before is not fixed by the code, it varies with the computer's state.
The simulation step runs beside the drawing on other threads (`native/src/hold.rs`).

## Stutter

Frames of 65 to 160 ms were seen with `NK_SPIKES=35 scripts/army_bench.sh 4000` at processor load 60 to 70.
In them the main thread waited up to 80 ms for ticks, several of them made up at once, and waited for a free core.
The rise of the worst frame from 26 to 60 ms after the merges was not traced: the computer was never idle.

## Is 5 times the frame rate possible?

No, not with this renderer and this look. From 55 FPS it means 3.6 ms a frame.
- The card alone: without any soldier it still needs about 6.7 ms (10.97 - 4.3).
- The processor alone: render CPU is 7.1 ms on the main thread.
- At half render scale the card still needs about 7.2 ms.
Reaching it would need another renderer or a much emptier picture; low quality settings were not measured.

## What helped on 1 January 2027

A frozen fight of 3000 at noon, 1920x1080 (`ALONE=1 scripts/speed_bench.sh 3000 out only=none`): 70 to 93 FPS, GPU 13.7 to 10.1 ms.
- Soldiers: 350 men within 25 m had 8500 triangles each, at 55 dots of height. First mesh now up to 12 m, then 45 and 110 m
  (was 25, 80, 150), scaled by picture height and zoom: 5.0 to 3.5 million triangles, -1.9 ms. No difference seen in the pictures.
  8, 35 and 90 m would save .5 ms more, but the third row of the comparison showed small changes in the men.
- Fire lights: ten without shadows cost 1.66 ms. By day three are enough; by night still ten.
- Flames of men, grass and arrows are written in Rust (`native/src/fires.rs`), engines far away move every third or eighth picture:
  drawing scripts 3.4 to 1.8 ms in a running battle.
At midnight the same fight: 71 FPS, GPU 13.5 ms (not measured before the change).
`deep=1` measures each kind of effect and scenery by itself. The largest left: sun shadows 1.3, ground 1.3, MSAA 1.3, grass .8, props .7 ms.

## A quiet computer, later on 1 January 2027

Bot battles on L04, 1920x1080, `NK_SPIKES=90`, skip 170: the audit's numbers (78 FPS, 1 % low 28) were taken with other work running.
- First picture of a battle 3.1 s -> 0.75 s: the small map was painted in GDScript (2.3 s on L04). Now chart.rs (52 ms) and a thread.
  The Rust library answers only to the main thread; only the work on the Image may leave it.
- Distant trees: 4 by 4 groups in one (visibility_parent), 2036 -> 1221 draws in the frozen fight. Measured in turns, twice each:
  day 3000 men 102, 103 -> 110, 109 FPS, 1 % low 30, 37 -> 43, 48; night 2000 men 98, 94 -> 101, 100.
- Slow frames (over 13 ms) are mostly drawing on the processor's main thread: 11 of 16 ms. The graphics card is not the limit there.
- `--render-thread separate`: 113 FPS in one day battle, but it crashed on leaving, and Godot calls it experimental. Not used.
- Freezes of 900 ms in a bot run are its own screenshots.

## Next

Particles and smoke overdraw; instance upload off the main thread;
measure the live fight at the frame limit (`live=1 limit=60`), not done yet.

## Small beauties, 2027-01-01

GTX 1070, 1920x1080, each part switched off and on in a frozen picture. Differences below .1 ms are within the noise.

| Part | Battle of 4000 on L01, whole picture 10.9 ms | Castle wall on L04, whole picture 7.7 ms |
|---|---|---|
| dark spots under the men | .03 to .13 | .03 |
| small things round boulders | .08 to .11 | 0 |
| dust in the air | 0 to .09 | 0 |
| earth and moss on walls | 0 | 0 |

`wall=1` puts the eye of speed_bench at a castle's wall, `mown=1` takes the grass away.
