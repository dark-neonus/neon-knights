# Neon Knights: specification

Source vision: `Context.local/README.md`. Build order and status: [PLAN.md](PLAN.md). Asset IDs and licences: [ASSETS.md](ASSETS.md).
Numbers are starting values; tune them in data files, not in code. Items marked **(D)** are defaults chosen by Claude, not stated in the vision.

## 1. Pillars

1. One soldier among many: first person, inside a huge battle that goes on without you.
2. Scale: 10000 active soldiers at 30 FPS or more, whole map visible.
3. Overpowered fun: magic, shockwaves, siege engines, breakable castles.
4. Readable, stylized look close to *War the Knights*: low-poly, painted colours, strong team tint. No assets copied from it or from Heroes 3.

## 2. Technical requirements

| Topic | Requirement |
|---|---|
| Engine | Godot 4, desktop Linux, Forward+ renderer |
| Battle simulation | Native Rust extension, data-oriented, fixed 30 Hz, render interpolates |
| Glue, UI, tools | GDScript |
| Target machine | i7-8750H, GTX 1070 8 GB, 1920x1080 |
| Performance | 1000 living soldiers fighting on the 2 km map: average >= 30 FPS and 1% low >= 25 FPS. Sim tick <= 10 ms average, <= 20 ms worst |
| Players | Single player, offline |
| Determinism | Same seed gives the same map |
| Settings | Resolution, quality preset, volumes, mouse sensitivity, FOV, key rebinding |

**Soldier rendering:** one MultiMesh per unit type and LOD; animation in the vertex shader from baked textures; per-instance animation, phase, team colour, hit flash and frozen state. LOD0 < 25 m, LOD1 < 80 m, LOD2 beyond. Only near soldiers cast real-time shadows. Bodies stay 20 s, max 300. Meshes may carry baked shade and worn edges in the vertex colour (white = none).
**AI cost control:** squad brain at 2 Hz, soldier target search at 5 Hz (staggered), neighbours from a spatial grid, paths from shared flow fields per objective. Far soldiers think less often but still fight properly.

## 3. Core loop

Menu > choose race, banner, mode, map, weather, difficulty, army size > choose unit > fight > die > respawn screen > win or lose > global XP > global skill tree.

- **Quick death:** R kills the player at once, to choose another unit or place.
- **Respawn:** choose the same unit, the Hero, or any other unit type, then a spawn point (base or owned flag). Delay 5 s, configurable 3-60. Each team has a shared reinforcement pool.
- Bots use the same pool and the same rules as the player.
- Army size 20-1000 in total, with a balance slider.

## 4. Controls

| Input | Action |
|---|---|
| WASD / arrows | Move |
| Shift / Ctrl / Space **(D)** | Run / crouch / jump |
| Left mouse | Attack; hold to draw a bow or charge a heavy hit |
| Right mouse | Block with shield or weapon; aim with ranged weapons |
| 1-5 | Select item |
| Q | Hero only. Hold: spellbook, flick or 1-9, release to cast. Tap: last spell |
| Z X V B G T H N, Y | Hero only. Spells of the book by letter; wings |
| E **(D)** | Interact: siege engine, gate, mount, healing pack |
| F **(D)** | Active skill |
| F2 | Report a bug: picture at once, the game stops, a field for words (docs/BUGS.md) |
| F3 | Frames per second, shown or hidden |
| Tab / Esc **(D)** | Scoreboard and skill tree / pause |

## 5. Units

Damage taken = damage x (1 - armour). Frontal shield block stops 80% of melee and 100% of arrows. There is no stamina: running, striking, jumping and blocking are free **(D)**; a raised shield slows walking. Speeds are run speeds; since 0.7.0 everybody moves 1.5 times as fast as the tables say; walking is 50%.

| ID | Unit | Size | HP | Armour | Speed m/s | Damage | Interval s | Range m | Special |
|---|---|---|---|---|---|---|---|---|---|
| U01 | Swordsman | 1x | 100 | 15% | 4.0 | 25 | 1.0 | 2.0 | - |
| U02 | Spearman | 1x | 110 | 25% | 3.4 | 28 | 1.3 | 3.2 | Shield, x2 against mounted |
| U03 | Archer | 1x | 70 | 5% | 4.0 | 22 | 1.8 | 80 | Arcing arrows. The player has no arrow limit, only a reload: bow 0.8 s, crossbow 2 s |
| U04 | Crossbowman | 1x | 80 | 10% | 3.4 | 45 | 3.5 | 110 | Flat shot, ignores half of armour |
| U05 | Knight | 1.2x | 180 | 40% | 3.2 | 40 | 1.3 | 2.2 | Shield |
| U06 | Heavy Knight | 1.5x | 260 | 50% | 2.8 | 65 | 1.8 | 2.6 | Cleaves 3 targets |
| U07 | Paladin | 2.5x | 380 | 60% | 2.4 | 90 | 2.6 | 2.8 | Hammer, 3 m shockwave |
| U08 | Horseman | 1.5x with horse | 200 | 25% | 9.0 | 35 | 1.1 | 2.5 | Charge x2 at full speed |
| U09 | Fire Mage | 1.5x | 60 | 0% | 3.6 | 70 | 3.5 | 60 | Fireball, 4 m blast, burn 5/s for 4 s |
| U10 | Ice Mage | 1.5x | 60 | 0% | 3.6 | 20 | 5.0 | 20 | Cone: freeze 3 s to 12 m, slow 50% to 20 m |
| U11 | Elephant | 7x | 2500 | 30% | 2.6 | 80 | 5.0 (D) | 4.0 | Head swing over a wide area with a huge throwback; breaks walls; can be ridden. See below |
| U12 | Hero | 1.5x | 220 | 30% | 4.4 | by weapon | - | - | See below |

**Size** is the height compared with a swordsman (1.8 m).

- **Hits between sizes:** a difference in size or height never prevents a precise hit. Reach is measured to the nearest point of the target's body, not to its feet or middle; attacks tilt up or down to it; arrows meet the real outline.
- **Beasts (U11: elephant, spider, bear)**, in the spirit of the elephants of *Total War*:
  - The beast and its driver are one unit and die together.
  - Beasts are drawn with bones of their own (`beast_view.gd`): feet stay planted and follow the ground by inverse kinematics, the body leans a little, head and trunk lag behind. The simulation still decides place, blows and death.
  - Soldiers of its own side can ride it: easy to step on and off. Each rider stays a separate unit that is carried along, can fight from there and can be shot off. When the beast dies its riders fall **(D)**.
  - Slow. Attack: lowers its head and swings it; damage over an area and a huge throwback; long wind-up and long cooldown.
  - It may ignore enemies and walk on, even while taking damage. It breaks castle walls easily.

**Rest:** when the player has neither walked, fought nor been hit for 4 s, he regains 6% of his health per second.

**Ghost horse:** the player can call and dismiss it with E as any unit, at any time and for as long as he likes. Trot 8.5 m/s, gallop with Shift 12.8 m/s; he fights from the saddle.

**The player's hits:** arrows do 1.5x damage and an arrow in the head 5x (both only for the player's arrows). Drawing a bow zooms 3x, charging a fireball 1.5x. Fireball: 255 damage, 9 m blast, burning 14/s for 6 s. Hammer: 110 damage every 1.5 s. An arc on the item and around the crosshair shows the reload. Falls hurt only from great heights.

**Hero items:** 1 sword, 2 bow, 3 crossbow, 4 small hammer with shockwave, 5 fireball. Ghost horse on E. Playable by the player only **(D)**.
**Default army mix (D):** U01 28%, U02 18%, U03 16%, U04 8%, U05 10%, U06 5%, U07 3%, U08 7%, U09 2.5%, U10 2%, U11 0.5%.
**Healing packs:** restore 50 HP over 3 s; carry 2; found at bases, flags and in the field.

## 6. Races

| Slot | Human (H) | Elf + Nature (E) | Necropolis (N) |
|---|---|---|---|
| U01 | Swordsman | Blade Dancer | Skeleton / Zombie |
| U02 | Legionary | Thorn Guard | Bone Spearman |
| U03 | Archer | Elven Archer | Skeleton Archer |
| U04 | Crossbowman | Ranger | Bone Crossbowman |
| U05 | Knight | Bark Knight | Grave Knight |
| U06 | Heavy Knight | Dendroid | Dread Guard: big skeleton in armour |
| U07 | Paladin | Great Bear with a wooden log | Abomination: huge, hulking zombie with a big wooden cross as its hammer |
| U08 | Horseman | Unicorn Knight: beautiful elf in white cloth on a unicorn | Black Knight on a black horse with parts of soul fire |
| U09 | Fire Mage | Elf with a long beard and a fire staff | Lich who throws soul fire |
| U10 | Ice Mage | Beautiful wooden girl; vines grow and hold enemies | Ghost whose scream freezes enemies with fear |
| U11 | War Elephant | Gigantic Bear | Gigantic Black Widow spider |
| U12 | Hero | Hero | Hero |

Units of one slot follow the same rules in every race; only looks, sounds and names of effects differ (soul fire = fire, vines and fear = freeze). All designs are our own, also where another game gave the idea.

| | Human | Elf | Necropolis |
|---|---|---|---|
| Modifiers **(D)** | None | HP -15%, speed +12%, ranged range +20% | Speed -12%, HP +5%; 8% of enemies killed rise as U01 for 20 s, within the unit cap |
| Look | Stone, timber, steel, cloth | Living wood, leaves, pale gold | Black stone, bone, green glow |
| Default colours | Blue, white | Green, gold | Purple, bone |

Three banners per race. If both sides pick the same race or close colours, the enemy uses its alternate colour.

## 7. Modes

| ID | Mode | Win | Lose |
|---|---|---|---|
| M01 | Conquest | Hold flags until the score target (500), or empty the enemy pool | Enemy does so first |
| M02 | Annihilation | Kill all enemies, no reinforcements | Own army dead |
| M03 | Blitz | More kills when the time ends (5 min) | Fewer kills |
| M04 | Castle Defence | Hold the keep for 15 min or empty the attackers' pool | Keep flag captured |
| M05 | Castle Assault | Capture the keep flag within 15 min | Time or pool runs out |
| M06 | Grand War | Two castles: capture the enemy keep | Own keep captured |

Flag: 12 m radius, captured in 8 s by the side with more soldiers inside, faster with more. Equal scores in M03 are a draw. A taken keep is not the end: its side gets no more fresh men and is counted out after 4 minutes. If in M06 that side takes the other keep as well, both reserves are gone, the countdown stops and the last army wins; after 8 minutes the larger one does. M06 ends after 25 min at the latest; its flags F and G are the two keeps, and both sides bring engines. In the setup, choosing M04, M05 or M06 also chooses its map; the others are free.

## 8. Maps

| ID | Map | Size | Modes |
|---|---|---|---|
| L01 | Green Valley | 500 m | M01 M02 M03 |
| L02 | Twin Hills Island | 600 m | M01 M02 M03 |
| L03 | Border Castle | 1 km | M04 M05 |
| L04 | Two Kingdoms | 2 km | M06 M01 |

- Seeded: height map, rivers with fords and bridges, trees, rocks, bushes, ruins, props. Flags, bases and castles get flattened ground and a guaranteed path between them.
- Biome follows the race that owns the land: meadow, enchanted forest, dead land.
- **Weather (W):** W01 sunny, W02 gloomy overcast, W03 heavy rain, W04 heavy snow, W05 blizzard, W06 stormy dusk (dark slate sky), W07 grey autumn (muted, rust and gold leaves), W08 winter night (blue moonlight, mist). Fires at camps and flags give warm light in the dark ones. It changes sky, light, fog, particles, ground wetness or snow and ambient sound. Blizzard also cuts ranged bot sight to 50 m **(D)**.
- **Light:** one shadowed sun, sky ambient, ambient occlusion, cheap glow for magic; no real-time global illumination.

## 9. Destruction and siege

- Buildings are made of pieces (wall, tower, gate, stairs, roof), each with HP and three states: intact, damaged, rubble. Breaking shows prepared chunks and dust, opens the path and updates flow fields.
- **Castle look:** in the spirit of the Heroes III towns: one steep, crowded silhouette that rises in tiers to a landmark. Own designs only; no names, pictures or models taken from that game.

| | Human: cathedral city | Elf: city of giant trees | Necropolis: vampire's castle |
|---|---|---|---|
| Ground | Sheer rock, three straight terraces | Low green mound, no cliffs | Black crag in a wide graveyard, red mist; nothing green within 185 m |
| Plan | Square, strict streets, avenue to the cathedral | Rings: giant trees in the middle, wooden houses around them, spike wall outside | Broken star of dark wall, graves inside and outside it, compact castle on the crag |
| Outline | Many blue spires around one white cathedral, whose main spire ends 110 m above its foot | One tree of 130 m with a wide crown, six of about 75 m around it | Steep and crooked: one tower of 120 m left of the middle, thin needles with bats and high bridges between them, steep gables, a rose window |
| Outer wall | High pale stone, round towers, banners | Sharpened trunks, slanted stakes in front, wooden lookouts; archers on a boardwalk | Dark stone with iron thorns and thorn towers |
| Way up | Stairs of stone | Winding stairs around trunks, hanging bridges from tree to tree | Two long arched bridges and a zigzag path |
| Gate | Twin-tower gatehouse with portcullis | Heavy wooden gate between two lookouts | Pointed black gate under spikes |
| Buildings | Timber town, chapel, market, stables | Wooden houses with curved roofs on the ground and on platforms with curled braces | Tombs, crosses, mausoleums, dead trees; no houses |
| Between the houses | Fountains, statues, gardens, cypresses, lanterns, market stalls | Springs, flower beds with shining mushrooms, rose arches, lanterns, young trees | Blood fountains, reapers, fenced graves with obelisks, red lanterns, iron fence on the crag |
| Light | Warm windows, torches | Amber windows in green shade | Red windows |

- **Test for the look:** the three castles as black outlines on white, without colour, must be told apart at a glance, and no building piece is shared between races.
- **Castle size:** Human: border castle 160 m, capital 260 m. Elf: ring of 88 m radius, capital 112 m. Necropolis: star about 200 m wide. Human castle: three tiers: town, inner ward, keep, each 5 m above the last, joined by ramps. Outer wall 8 m high with a 4 m wide walk, so that two men can pass. At least 45 buildings in the border castle and 100 in the capital, in streets at least 4 m wide. Plans: `native/src/castle.rs` (Human), `native/src/cities.rs` (Elf, Necropolis).
- **Inside:** the great buildings can be explored. Vampire's castle: throne hall, gallery, library, attic, balcony at 64 m. Cathedral: nave and balconies at 35 and 48 m. Elf trees: every platform, lookout in the crown at 47 m.
- **The player's collisions** follow the real triangles of the buildings (`native/src/solid.rs`); `scripts/walk_test.sh` and `scripts/climb_test.sh` search every map for traps and climb every stair.
- **Watchtowers in the open land** (sim/perch.rs): one cell wide, platform at 44 m, 3000 HP; one or more pairs by the size of the land. E takes a man up or down in 1.2 s. Room for 4 men of each side and the heroes; no riders, beasts or men scaled over 1.6. Every tower is a place to take (places.rs): not while an enemy is on top. It shows 16% of the land's width (140 to 380 m) to its owner and to whoever has a man up there. It falls by blows, spells, giants and engines, and its place is gone.
- **Climbing:** everyone, the player too, can walk on wall tops, stairs, ramps, tower platforms and bridges. Floors are the `walk` boxes and ramps of the pieces; a man stands on the highest floor no more than 0.6 m above his feet, and falls (with damage above 4 m) when it ends. Stairs every 40 m of wall and in every tower. When a piece breaks, its floor goes and the men on it fall.
- **Wall defence:** each layout lists shooting posts at the battlements (one per 2 m) and the walking routes between posts and stairs. Defending ranged units take the free posts nearest to the enemy, shoot down (+25% range from a wall) and get 50% cover from arrows; a fallen archer's post is refilled. Defending melee units hold gate, breaches and stair heads. Attackers come through gate, breaches and siege ladders, then up the stairs.
- **Ladders:** soldiers place ladders against walls and climb them. A placed ladder stays and can be used again by anyone. Men on the wall can push it over; everyone on it falls and takes fall damage.
  - Player: **F** raises a ladder at a wall, **E** climbs, pushes a ladder over from above, or lets go. Soldiers use ladders while the gate is shut, at most 8 per castle; one defender needs 6.5 s to push one over (D).
- **Breakable walls (D):** plain stretches of wall have 4000 health (Elf 1600). Beasts, fireballs and shockwaves harm them; below 65% they crack, at 0 they fall, men on top fall too, and both armies walk through the gap. Fireballs also bring down houses (700 health) and harm gates. Towers, stairs and gatehouses stand firm.
- **Riders:** up to 4 bowmen climb on a beast near them; the player steps on and off with **E** and walks about on its back. **C** takes or gives back the reins: the beast then goes and strikes as the player wants.
- HP: gate 1500, wood wall 800, stone wall 4000, tower 6000. Swords and arrows do 2% damage to stone and 30% to wood; hammer and fireball 50%; siege 100%.
- **Engines (S):** S01 catapult (400 damage, 5 m, 8 s, 250 m), S02 trebuchet (1200, 7 m, 18 s, 400 m), S03 battering ram (250 per hit on gates, 3 s). Crew of 2 bots; the player can take over. Engines can be destroyed. Each race builds its own machines with the same values (D), such as the giant zombie with a bag of stones.

## 10. AI and difficulty

- **Commander (D):** each side follows one plan at a time, equally clever on every level of difficulty, and calls it out (horn and a line on the screen). Squads of 8-20 get a part in it. A plan lasts 45 s, or until it succeeds, 40% of the men are lost or the end is near (`native/src/mind.rs`).
  - Field: all to one flag; one flag from three sides; feint; riders behind the lines; hold when weaker or ahead.
  - Attacking a castle: a fifth of the men serve and guard the engines from the start; the others wait 66 m outside the wall while the engines work, storm when a gate or wall is open (or after 150 s), fall back for fresh men.
  - Defending: bowmen on the walls, the others spread out at the keep while stones fly, behind the threatened gate or breach at the storm, riders out against the engines, men sent up against climbers, the keep at last.
  - End: with no reserves and fewer than 25 men the weaker side stands together and the stronger one hunts it down.
- Melee surrounds, ranged keeps distance, spearmen face cavalry, cavalry flanks, mages aim at crowds, defenders man walls, crews man engines. Wounded soldiers seek healing packs if near.
- **Fronts:** each army marches, forms up out of reach, storms together and draws back when outnumbered. Spearmen stand in front, archers behind and back off while they reload; wings go for the enemy's archers.
- **Difficulty** (settings, five levels, enemy only): Green, Easy, Medium, Hard, Deadly. It sets only accuracy (scatter, foresight, misses, guard), how far they see and how fast they react, never their plans. Values: `SKILLS` in `native/src/sim/mod.rs`.

## 11. Progression

**In battle (every soldier and the player):** kill 10 XP, assist 4, flag capture 15. Levels at 30, 80, 150, 250, 400 XP; one point per level. Bots spend points automatically. Lost at the end of battle; the player keeps their own through respawns.

| Branch | Tier 1 | Tier 2 | Tier 3 (active, F) |
|---|---|---|---|
| Might | +10% damage | +15% attack speed | Melee: Whirlwind. Ranged: Volley. Mage: Overcharge |
| Guard | +15% HP | +8% armour | Second Wind: heal 40% |
| Tempo | +8% speed | Full speed while blocking | War Cry: allies in 12 m +20% speed and damage for 8 s |

**The hero's skills (player only, only as hero, saved in `user://hero.cfg`):** a battle won 100 XP, lost 35, +1 per kill, with any unit; level N costs 60 + 30 x N. Three points at the start, one per level; all can be taken back for free. 28 skills in four branches and Wings, known to every hero; the first of a branch has three ranks, each other needs the one above it. Active skills cost mana: 100, +1 a second, +2 per kill (at most 3 a second in the long run). Eight places in the spellbook (Q). At most 40 summoned per team. Pages: title menu and pause. Files: `native/src/sim/magic.rs`, `game/profile/skills.gd`, `game/ui/pages/tree.gd`, `game/ui/hud/spellbook.gd`, `game/battle/view/magic_view.gd`; pictures by `assets_src/ui/skills.py`.

| Branch | Passive | Active (mana / seconds until ready) |
|---|---|---|
| War | Sharp Steel (3), Bloodthirst, Executioner | Titan's Leap 15/3, Earthsplitter 25/4, Giant 45/30, Rallying Banner 40/20 |
| Storm | Embers (3), Burning Blade, Phoenix | Chain Lightning 20/2, Frost Nova 30/6, Meteor Rain 50/8, Tornado 40/6 |
| Wild | Caller's Voice (3), Deep Well | Spectral Archers 35/10, Quagmire 25/5, Living Wall 20/4, Ghost Riders 45/8, Guardian 60/20 |
| Shadow | Shadow Step (3), Backstab | Blink 12/1, Life Drain 25/3, Mirror Images 30/12, Night Fog 25/8, Raise the Dead 40/8 |
| Wings | | 20/1.5, then 2.5 mana a second, up to 60 m high; attack is a dash |

The table above for common soldiers is planned, not built yet.

**Cheats** (settings, off by default): every skill is free, needs no other and no mana; the player takes no harm, weapons and skills are ready in under 0.3 s, no wait before respawn. Skills chosen with cheats are kept apart, and no experience is won.

## 12. Audio

**Music (own compositions, played on recorded instruments):** each race has a leading theme, a battle theme and a quiet theme, arranged anew for every mood: Human noble brass, strings and snare; Elf flute, oboe, harp, solo violin and light drums; Necropolis organ, low choir, tolling bell, bone marimba and a restless fiddle. In the spirit of the town and battle themes of Heroes III, without using any of its tunes.
Per race: T10 town (title and setup page), T11 battle, T12 siege (enemies near and a castle within 45 m of its wall), T13 march, T14 day, T15 night, T16 sneaking, T17 victory, T18 defeat; T01 (and H-T08) stay as battle variants. X-T10, the title theme, opens the game once. A mood lasts at least 20 s, crossfades take 4 s, a fight comes in faster.
**Effects:** attacks, hits by material, blocks, bows, spells, siege, destruction, footsteps by surface and unit weight, hooves, interaction, UI, weather.
**Voices:** each unit type has its own character, as a man and a woman (Human: swordsman average, spearman inspiring, archer quick and agile, knight deep and strong); lines are acted by mood: greeting, charge, order, rage, fear, pain, victory. Each unit has greeting, attack, hurt and death sounds; human speech, elf speech, dendroid creak, skeleton rattle, zombie moan. A nearby ally greets you at most every 6 s. At most 48 voices at once, nearest first.

## 13. Interface

HUD: health, score bars, flag states, items with their key, crosshair, hit marker, kill feed, damage direction, skill cooldown, compass **(D)**. Menus: main, battle setup, respawn, scoreboard, skill trees, settings, controls, results.

**Compass:** scores, soldiers and compass are one piece at the top. Every flag hangs under its direction with its letter, every castle as a tower in its owner's colour with a name ("Our castle", "Enemy castle", or the race if a side has several). Marks push each other aside, a tick on the compass keeps the true direction, and what lies behind waits dimmed at the side. Below it one line for five seconds tells the commanders' orders and what the enemy is seen to do.

**Marks above soldiers:** every living soldier has a small sign over his head: a blue chevron for a friend, a red diamond for an enemy, larger over beasts. Size on screen is nearly constant and shrinks and fades with distance; through walls and hills signs shine faintly up to 60 m. A switch in the settings turns them off.

**Last enemies:** once few are left, alive and in reserve together, they are marked in groups on the compass, on the map (also through the fog) and by an arrow at the edge of the view, with the number of men and the distance. Few means 100 on the largest lands and 10 on the smallest, never more than a quarter of the first strength. Peasants and women do not count.

**Peasants and women:** soldiers leave them alone unless they strike. When their side has 30 % of its greatest strength or less and the enemy at least twice as many men, they run to the edge of the land and are gone, without gain or loss for either side.

**Map:** in the upper left corner, north at the top: ground, water, castles, camps, flags, all soldiers of both sides, the player and where he looks. M opens the large map and goes back to the small one; the small map can be switched off in the settings.

**Speed:** a dial beside the health shows m/s or km/h (settings), in the style of each people.

**Beast and engine:** while riding, a second bar shows the beast's health and an item the reins (C). At a siege engine the ring shows the loading time.

**Controls:** one page with all keys, reached from the title and the pause. No key hints during battle. F1 is a shortcut to the page.

**Skins:** Human oak, iron and brass; Elf bark and gold wire; Necropolis dark cracked stone with thin bone. All lit from the upper left, light text on dark material, health as a number on a calm bar.

**Battle setup:** one large preview shows the chosen land in the chosen weather, with the player's soldier on the left against the enemy race's hero on the right (`scripts/previews.sh` renders the lands).

**Saves:** a battle can be saved at any moment, as often as wished, each in its own file (`user://saves`), with no limit. F5 saves, F9 loads the newest; the pause and the title page have a list with picture, sides, score and date; the title page offers Continue. Leaving a battle saves it by itself in one extra file. A loaded battle goes on exactly as it would have. Saves survive new versions of the game: unknown values get defaults, and if the land has changed, men who would stand in a wall return to their base.

## 14. Asset pipeline and gallery

- Every asset has a permanent ID: `<race>-<type><nn>`, for example `H-U01`, `N-T01`, `X-S02` (X = shared). Types: U unit, W weapon, B building, P prop, T music, F effect sound, V voice, S siege, L map.
- Sources: CC0 first, then generated by our scripts. No licence means not used. Every file is listed in ASSETS.md with source, author and licence. If the user rejects the CC0 look, everything is generated.
- Triangles per unit: LOD0 <= 4000, LOD1 <= 1200, LOD2 <= 300.
- **Gallery:** a page in the game, opened from the title page, with search and filters: turn a model, play its clips, switch team colour, detail level and damage, and play every sound. Shows ID, source, licence and triangles.

## 15. Out of scope

Multiplayer, story campaign, mobile, consoles, modding, base building.
