# Backlog

Wishes and findings that wait for a round. Move an item to the round's plan when work on it starts.

## Wishes of the player (2026-12-27)

### 1. Fighting by hand must feel like a skill, not like luck and clicking
"When I play as hero (maybe the same with units) and fight with the sword it is not convenient. Hitting and dealing damage feels like random and click spam, not like balanced actions with feedback on how good they were. Same, but less, with arrows."

What the code does today (`native/src/sim/player.rs` `step_player`, `game/battle/player.gd` `press`):
- The blow goes to the *nearest* enemy in a cone of about 44 degrees to each side, not to the one under the crosshair. Looking up or down does not count.
- A blow is let go when the button is released. Holding it 0.65 s raises the harm from 0.9 to 2.3 times and hits three men instead of one, but nothing on the screen says so.
- A quick click while the last blow still cools down (0.9 s for the hero) is lost without a sign.
- The four swings follow each other by themselves: their direction means nothing.
- A weak hit, a strong hit and a hit on armour have the same mark, sound and stop of the hand. Only a kill and a head shot by arrow differ.
- Bow: harm runs from 0.5 to 1.8 times with the draw, a head shot counts 5 times; the full draw has no clear mark.

Idea for the fix: the man at the crosshair comes first; a click too early is remembered for 0.25 s; quick blows chain into a combo with a strong third one; a held blow has a clear moment of full strength (mark, sound, glint); a well-timed block opens the enemy; three clear answers for weak, good and perfect hits and one for armour or shield; the same for bows with the full draw and hits on head, body and shield.

### 2. Order and groups in the choice of units
On the respawn page, in the armies and wherever units are chosen (`KINDS` in `battle.gd`, `AVAILABLE` in `menu.gd`):
- groups with headings, in order of strength inside each: **People** (peasants), **Foot**, **Bows and crossbows**, **Mages**, **Riders and flyers**, **Giants**, and the **Hero** alone at the end.
- Order only for the eye: the numbers of the kinds stay as they are, saves and the simulation use them.

## Found while playing (2026-12-27)
- Blood moon in the castles of L04: so dark that soldiers cannot be told from the wall.
- The first minutes of a siege are a long ride through empty land: 100 s without an enemy.
- Marks of flags and castles lie over each other on the compass on maps with many flags.
- The view of a fallen player ends up inside the bodies around him.
- Pale smooth patches without texture beside cave mouths on L02.
- Single frames of 75 to 140 ms in a field battle of 800 (three of four in the drawing of the army, `spent[3]` in `battle.gd`), single ticks of 100 ms at castles.
- Small models: the elf captain's second bow, the skirt of the elf peasant woman when she sits, horses through their cloth; mages have no posts in castles.

## Decided for the next round (player, 2026-12-27)
Yes: fighting by hand (1) with camera shake when hitting and being hit; order of units (2); fallen player's view; marks on the compass; short freezes; besiegers start close to the castle but split over several places, defenders split inside it; the hero commands groups near him (follow, hold the line, charge, volley); **pikemen**: better spearmen who stop cavalry, with shields as tall as a man like Roman soldiers; weather: sandstorm, and rain that makes mud and slows riders.
Models: build only the finest mesh by hand, a script makes the coarser ones.
Stays as it is: the dark blood moon. Not now: open plain map, campaign (good idea, later). No: war cry and duel skills.
