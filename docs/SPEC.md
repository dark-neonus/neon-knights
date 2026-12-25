# Neon Knights: specification

Source vision: `Context.local/README.md`. Build order and status: [PLAN.md](PLAN.md). Asset IDs and licences: [ASSETS.md](ASSETS.md).
Numbers are starting values; tune them in data files, not in code. Items marked **(D)** are defaults chosen by Claude, not stated in the vision.

## 1. Pillars

1. One soldier among many: first person, inside a huge battle that goes on without you.
2. Scale: 1000 active soldiers, whole map visible.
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

**Soldier rendering:** one MultiMesh per unit type and LOD; animation in the vertex shader from baked textures; per-instance animation, phase, team colour, hit flash and frozen state. LOD0 < 25 m, LOD1 < 80 m, LOD2 beyond. Only near soldiers cast real-time shadows. Bodies stay 20 s, max 300.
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
| Q | Tap: last item. Hold: weapon wheel with time slowed to 20% (Doom Eternal style) |
| E **(D)** | Interact: siege engine, gate, mount, healing pack |
| F **(D)** | Active skill |
| Tab / Esc **(D)** | Scoreboard and skill tree / pause |

## 5. Units

Damage taken = damage x (1 - armour). Frontal shield block stops 80% of melee and 100% of arrows. There is no stamina: running, striking, jumping and blocking are free **(D)**; a raised shield slows walking. Speeds are run speeds; walking is 50%.

| ID | Unit | HP | Armour | Speed m/s | Damage | Interval s | Range m | Special |
|---|---|---|---|---|---|---|---|---|
| U01 | Swordsman | 100 | 15% | 4.0 | 25 | 1.0 | 2.0 | - |
| U02 | Spearman | 110 | 25% | 3.4 | 28 | 1.3 | 3.2 | Shield, x2 against mounted |
| U03 | Archer | 70 | 5% | 4.0 | 22 | 1.8 | 80 | Arcing arrows. The player has no arrow limit, only a reload: bow 0.8 s, crossbow 2 s |
| U04 | Crossbowman | 80 | 10% | 3.4 | 45 | 3.5 | 110 | Flat shot, ignores half of armour |
| U05 | Knight | 180 | 40% | 3.2 | 40 | 1.3 | 2.2 | Shield |
| U06 | Heavy Knight | 260 | 50% | 2.8 | 65 | 1.8 | 2.6 | Scale 1.12, cleaves 3 targets |
| U07 | Paladin | 380 | 60% | 2.4 | 90 | 2.6 | 2.8 | Scale 1.25, hammer, 3 m shockwave |
| U08 | Horseman | 200 | 25% | 9.0 | 35 | 1.1 | 2.5 | Charge x2 at full speed |
| U09 | Fire Mage | 60 | 0% | 3.6 | 70 | 3.5 | 60 | Fireball, 4 m blast, burn 5/s for 4 s |
| U10 | Ice Mage | 60 | 0% | 3.6 | 20 | 5.0 | 20 | Cone: freeze 3 s to 12 m, slow 50% to 20 m |
| U11 | Elephant | 2500 | 30% | 2.6 | 80 | 2.5 | 4.0 | Stomp 3.5 m; driver and 4 archers, all die with it |
| U12 | Hero | 220 | 30% | 4.4 | by weapon | - | - | See below |

**Rest:** when the player has neither walked, fought nor been hit for 4 s, he regains 6% of his health per second.

**Ghost horse:** the player can call and dismiss it with E as any unit, at any time and for as long as he likes. Trot 8.5 m/s, gallop with Shift 12.8 m/s; he fights from the saddle.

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
| U06 | Heavy Knight | Dendroid | Dread Guard |
| U07 | Paladin | Elder Treant | Abomination |
| U08 | Horseman | Stag Rider | Death Rider |
| U09 | Fire Mage | Sun Druid | Hellfire Lich |
| U10 | Ice Mage | Frost Druid | Frost Lich |
| U11 | War Elephant | Ancient Mammoth | Bone Elephant |
| U12 | Hero | Hero | Hero |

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

Flag: 12 m radius, captured in 8 s by the side with more soldiers inside, faster with more. Equal scores in M03 are a draw.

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
| Outline | Many blue spires around one white cathedral | One tree of 86 m with a wide crown, six of 45-55 m around it | Steep and crooked: one tall tower left of the middle, thin needles with bats, steep gables |
| Outer wall | High pale stone, round towers, banners | Sharpened trunks, slanted stakes in front, wooden lookouts; archers on a boardwalk | Dark stone with iron thorns and thorn towers |
| Way up | Stairs of stone | Winding stairs around trunks, hanging bridges from tree to tree | Two long arched bridges and a zigzag path |
| Gate | Twin-tower gatehouse with portcullis | Heavy wooden gate between two lookouts | Pointed black gate under spikes |
| Buildings | Timber town, chapel, market, stables | Wooden houses with curved roofs on the ground and on platforms with curled braces | Tombs, crosses, mausoleums, dead trees; no houses |
| Light | Warm windows, torches | Amber windows in green shade | Red windows |

- **Test for the look:** the three castles as black outlines on white, without colour, must be told apart at a glance, and no building piece is shared between races.
- **Castle size:** Human: border castle 160 m, capital 260 m. Elf: ring of 88 m radius, capital 112 m. Necropolis: star about 200 m wide. Human castle: three tiers: town, inner ward, keep, each 5 m above the last, joined by ramps. Outer wall 8 m high with a 4 m wide walk, so that two men can pass. At least 45 buildings in the border castle and 100 in the capital, in streets at least 4 m wide. Plans: `native/src/castle.rs` (Human), `native/src/cities.rs` (Elf, Necropolis).
- **Climbing:** everyone, the player too, can walk on wall tops, stairs, ramps, tower platforms and bridges. Floors are the `walk` boxes and ramps of the pieces; a man stands on the highest floor no more than 0.6 m above his feet, and falls (with damage above 4 m) when it ends. Stairs every 40 m of wall and in every tower. When a piece breaks, its floor goes and the men on it fall.
- **Wall defence:** each layout lists shooting posts at the battlements (one per 2 m) and the walking routes between posts and stairs. Defending ranged units take the free posts nearest to the enemy, shoot down (+25% range from a wall) and get 50% cover from arrows; a fallen archer's post is refilled. Defending melee units hold gate, breaches and stair heads. Attackers come through gate, breaches and siege ladders, then up the stairs.
- HP: gate 1500, wood wall 800, stone wall 4000, tower 6000. Swords and arrows do 2% damage to stone and 30% to wood; hammer and fireball 50%; siege 100%.
- **Engines (S):** S01 catapult (400 damage, 5 m, 8 s, 250 m), S02 trebuchet (1200, 7 m, 18 s, 400 m), S03 battering ram (250 per hit on gates, 3 s), S04 siege ladder. Crew of 2 bots; the player can take over. Engines can be destroyed.

## 10. AI and difficulty

- Army commander assigns squads (8-20) to objectives; squads march in formation, then fight individually.
- Melee surrounds, ranged keeps distance, spearmen face cavalry, cavalry flanks, mages aim at crowds, defenders man walls, crews man engines. Wounded soldiers seek healing packs if near.
- Difficulty affects **both** sides' bots: 

| | Easy | Normal | Hard | Nightmare |
|---|---|---|---|---|
| Damage and HP | 80% | 100% | 120% | 145% |
| Reaction s | 0.8 | 0.5 | 0.3 | 0.15 |
| Ranged spread | 160% | 100% | 70% | 45% |
| Block chance | 10% | 25% | 40% | 60% |

## 11. Progression

**In battle (every soldier and the player):** kill 10 XP, assist 4, flag capture 15. Levels at 30, 80, 150, 250, 400 XP; one point per level. Bots spend points automatically. Lost at the end of battle; the player keeps their own through respawns.

| Branch | Tier 1 | Tier 2 | Tier 3 (active, F) |
|---|---|---|---|
| Might | +10% damage | +15% attack speed | Melee: Whirlwind. Ranged: Volley. Mage: Overcharge |
| Guard | +15% HP | +8% armour | Second Wind: heal 40% |
| Tempo | +8% speed | Full speed while blocking | War Cry: allies in 12 m +20% speed and damage for 8 s |

**Global (player only, saved):** win 100 XP, loss 35, +1 per kill; level N costs 100 x N. One point per level: 5% steps in HP, damage, speed and healing (5 ranks each), then unlocks: third healing pack, longer ghost horse, bigger fireball, second active skill.

## 12. Audio

**Music (generated, one set per race):** T01 battle (aggressive, heavy), T02 sneaking (enemies near, player unnoticed), T03 war march (with own troops), T04 ambient (alone, by biome), T05 town, T06 menu, T07 win and lose. Cross-fade 2 s, minimum 8 s per state. Priority: T01 > T02 > T05 > T03 > T04.
**Effects:** attacks, hits by material, blocks, bows, spells, siege, destruction, footsteps by surface and unit weight, hooves, interaction, UI, weather.
**Voices:** each unit type has its own character, as a man and a woman (Human: swordsman average, spearman inspiring, archer quick and agile, knight deep and strong); lines are acted by mood: greeting, charge, order, rage, fear, pain, victory. Each unit has greeting, attack, hurt and death sounds; human speech, elf speech, dendroid creak, skeleton rattle, zombie moan. A nearby ally greets you at most every 6 s. At most 48 voices at once, nearest first.

## 13. Interface

HUD: health, score bars, flag states, items with their key, crosshair, hit marker, kill feed, damage direction, skill cooldown, compass **(D)**. Menus: main, battle setup, respawn, scoreboard, skill trees, settings, results.

**Saves:** a battle can be saved at any moment, as often as wished, each in its own file (`user://saves`), with no limit. F5 saves, F9 loads the newest; the pause and the title page have a list with picture, sides, score and date; the title page offers Continue. Leaving a battle saves it by itself in one extra file. A loaded battle goes on exactly as it would have. Saves survive new versions of the game: unknown values get defaults, and if the land has changed, men who would stand in a wall return to their base.

## 14. Asset pipeline and viewer

- Every asset has a permanent ID: `<race>-<type><nn>`, for example `H-U01`, `N-T01`, `X-S02` (X = shared). Types: U unit, W weapon, B building, P prop, T music, F effect sound, V voice, S siege, L map.
- Sources: CC0 first, then generated by our scripts. No licence means not used. Every file is listed in ASSETS.md with source, author and licence. If the user rejects the CC0 look, everything is generated.
- Triangles per unit: LOD0 <= 4000, LOD1 <= 1200, LOD2 <= 300.
- **Viewer:** local web page with thumbnails, search and filters; click to rotate a model, play animations, switch team colour and LOD, and play its sounds. Shows ID, source, licence and triangles.

## 15. Out of scope

Multiplayer, story campaign, mobile, consoles, modding, base building.
