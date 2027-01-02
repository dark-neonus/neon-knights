# Changelog

Versions follow `major.minor.patch`: minor for new features, patch for fixes. The number lives in `game/project.godot` (`config/version`) and `native/Cargo.toml`. Every change that a player can notice gets a line under Unreleased.

## 0.11.0

### Added
- After you fall, the page shows a map: where men stand, where you fell, and the places where you can come back. Click one of them; flags that change hands change on it too.
- Report a bug with F2: the picture is taken at once, the game stops, you write what is wrong and save it. The report keeps the picture, your words and the battle of the last ten seconds and more, in a folder with a number on your computer. Nothing is sent (docs/BUGS.md).
- While battles are recorded, the page after the battle asks for marks from 1 to 10: how much you liked it, how difficult it was, how well the enemy and your side fought, how much you mattered, how long it felt and how smoothly it ran.
- Watchtowers are slim and very tall, a little higher than the towers of a castle, and there are more of them on large maps. One key (E) takes you up or down. Four men of each side and both heroes find room on top: archers and mages of the side that holds it climb up and shoot, swordsmen climb after them. While an enemy is up there the tower cannot be taken. It shows a wide piece of the map to whoever holds it or stands on it, and it can be broken by blows, spells, giants and war engines; then it falls with all who are on it. Riders, giants and the largest men stay below.
- Four lanterns and two torches on every watchtower burn in the colour of the people that holds it, gold for humans, pale blue for elves, green for the Necropolis, and are dark while nobody does.
- From anywhere on a giant a hero can fly off (Y), leap, charge, grow or cast any other spell, without climbing down first.
- A soft dark spot under every soldier, rider and giant close by, so that they stand on the ground also under grey skies.
- Earth and moss at the foot of castle walls, small stones and ferns round the boulders, and a little dust in the air on dry, clear days.
- New map Old Forest: a wood of twelve thousand trees with clearings, ruins and winding paths. Bows do little there, sight is short, and ambushes work.
- Trees, bridges and banks are mirrored in the water.
- Look at the enemy's king, lich or other hero and give the order to shoot (9): all archers near you shoot at him for 25 seconds, and groups too far away come into reach.
- Choose who leads each side: five commanders with their own ways of fighting, what they can do, and how often each of them beat the others (Battle, beside the armies). Each has his own banner in the way of every people, and his crest flies on the flags of his side and on the backs of its captains.
- Battles are saved by themselves every three minutes, without a pause in the game; the last ten are kept. How often, from 30 seconds to 10 minutes or never, is set in the settings. After a crash "Continue" goes on from the last of them. F9 still loads your own newest save.
- The weather is heard: wind as strong as the clouds are fast, rain, the hiss of a sandstorm, and thunder some seconds after the lightning.
- How to play: a page that explains the bar above, how to win and what is worth a detour (main menu and pause). Every battle opens with a line that says how to win it.
- Battles can be recorded for study: the land, the men, what the hero did (Settings, off by default; docs/FOOTPRINTS.md).
- Everything in a castle can be broken: side walls, gatehouses, towers and the bridges on the fields. A bridge falls span by span, and whoever stands on it dies.
- Giants are heavy: they gain speed slowly, crush small houses, break a wall by rushing it, and stomp on men under them (F).
- Focus: when enemies are near, the rest of the picture grows a little calmer and quieter. It can be switched off.
- Every spell in the wheel shows what it does, with its numbers.
- The weather and the hour of a battle are chosen apart, and the picture of the battlefield follows both.
- Fog of war: the map shows enemies and their hero only near your men, near yourself and in and around your castle or camp. The state of flags and places is always seen. Both commanders know exactly as much as this fog allows, so a single scout, or you, can show yours what the enemy is up to. It can be switched off for the map (Settings).
- Your groups on the map: an outline around every group that holds together, with a short name such as A3. S swords and axes, P spears, A bows, R riders and flyers, M mages, G giants, C a captain's own group. Groups that touch share one outline.
- The commander calls groups by these names when an order is for them: "A1, A7 from the left; S12, P5 from the right; all others straight to flag B!"
- The map in the corner can hide the enemies, the friends, the enemy's hero, or all of them.
- Kings, liches and other heroes cast spells while flying and while riding a giant.
- Catapults and ballistas stand on open battlefields too.
- Fire on grass and trees lights up its surroundings.
- The game runs on Windows 10 and 11 (64 bit): unpack the zip and run neon-knights.bat.
- By night you can stick a torch into the ground (Tab), a new one every 30 seconds.
- Torches burn in the colour of their people: orange for humans, blue for elves, green for the undead.
- The bear of the elves and the elephant of the humans carry baskets at their sides.
- One text file for each unit, and scripts that set up new units, objects and peoples (docs/NEW_CONTENT.md).
- A dial beside your health shows how fast you move: on foot, riding, flying and falling. Each people has its own. It counts in m/s or, by a switch in the settings, in km/h.
- While battles are recorded, the page after the battle is saved beside the record as a picture, and its content in the record.
- New summoners and summoned creatures for all three peoples.
- The page after a battle tells more: your kills with each weapon and spell, what felled you and from how far, your way drawn on the map, and one piece of advice. While battles are recorded it also asks "How was it?".
- Peasants and women flee: when their army is nearly gone and the enemy has far more men, they run to the edge of the land and are gone. Neither side gains or loses anything by it.

### Changed
- Where many groups stand together the map counts them ("19 groups, 238 men") instead of writing all their names; no name is written over another, or over a flag or a castle's name.
- M only changes between the small and the large map. The small one can be switched off in the settings ("Map: Shown").
- Soldiers fight soldiers and leave peasants and women alone, unless these strike. Killing them brings no kills, mana or health, and they no longer count as enemies left.
- The last enemies are marked earlier, and through the fog: from 100 men on the largest maps down to 10 on the smallest. Marks stand for groups, with the number of men and the distance.
- Records also hold the use of wings, what felled you and from how far, spells that failed and why, how far your targets were and how many men obey an order.
- Grand War: whoever has lost his keep can still turn the battle by taking the other one. Then neither side gets fresh men any more, the countdown stops, and the last army wins.
- Grand War: when enemies break into a castle, its commander calls everyone inside to the keep. Before, they hunted all over the castle while a few enemies took it.
- Records of battles hold every death, and what the hero did with each weapon and spell (docs/FOOTPRINTS.md).
- In castles the fire mages stand on the magic towers, the archers on the walls.
- In your own hands every mage and summoner holds the staff of his kind, kings and queens their own blade, and all weapons have the colours of the soldiers' weapons.
- The crowns of the elves' giant trees and the dead trees in the castles of the undead stop arrows.
- Boulders are of the same rock as the cliffs; the courts of castles are level and paved all over.
- Clouds are seen to move, and change their shapes as they pass.
- Groups you call to follow or charge go over the bridge instead of straight through the river.
- In a wall of shields the pikemen close up in the middle, the others stand at its ends.
- Main page: the menu sits higher, the links to the author and to GitHub stand in the lower right corner.
- New crests for the three peoples.
- Blood on the ground is dark red, no longer pink, and a man who is hit is no longer painted red all over.
- Woods far away are drawn in larger groups: fewer slow moments on the largest map.
- Big battles by day run up to a third faster: soldiers change to simpler models by their size on the screen, fewer fires shine on their surroundings in sunlight.
- A gatehouse, tower or wall that falls now leans and sinks into a cloud of dust, instead of vanishing at once.
- Hordes: a fight has a front two to three times wider, three or four men go for one enemy, lines push, break and gather again, archers shoot in volleys.
- Soldiers fight more boldly: some break through the lines, small groups go around for the flags further away.
- After the keep of a castle is taken, the battle goes on until the last defenders are found.
- Summoners call twice as fast and three times as many creatures, which die from one blow. Summoned fighters climb walls.
- Flying soldiers land and fight on foot, take flags, no longer get stuck at walls and keep apart from each other.
- Soldiers jump aside from missiles that come at them, and take about 15 % less damage from them.
- Peasants keep away from the fight, and strike back only when they are attacked.
- Horses are faster on roads and carry their weight into a turn. Riding a giant: W and S set the pace, A and D turn it, the mouse only looks around. Roads make everyone faster than before.
- Blows are felt more: a short stop, dust, deeper sounds, a push of the view that never moves your aim. A slider sets how strong.
- Mountains have flat faces, sharp crests and snow on top.
- Lamps and torches light three times as far; the enemy sees no better in the dark than you do.
- Softer light: a gentle glow around fires, light thrown back from the ground, glittering snow, lower sun as the usual hour.
- Battlements of the castles are lower: bowmen see over them, and are seen.
- The Narrows: the thin blade of rock between the gorge and the ledge is gone, from the ledge one shoots down into the gorge.
- Leaves are shaded one by one, and the ground has meadows of several kinds, bald places and moss.
- Overcast nights are a little lighter. A moonless night stays black, but torches light more within their circle.
- Giants led by the enemy break a gap wide enough to walk through, and the men follow them.
- Paladins are half as large again.
- A soldier who is hit darkens towards red for a moment, instead of turning pink all over.
- Changing shape is ready again sooner.
- Cheaper shadows of the soldiers, and a shorter stutter after a slow frame.

### Fixed
- Nobody walks or flies into the wide stone foot, the shaft or the head of a watchtower any more, and the view does not end up inside them.
- Flying, the view from behind no longer goes into rock, cave walls, towers or roofs.
- Errors in the log when a killer was already gone, and when a weapon or spell waited longer than usual; its shade was missing then.
- The war elephant has its wrinkled skin and worn armour again; it had lost them when it got its baskets.
- The stones of the magic gates are weathered rock with moss instead of plain grey.
- Attackers on a castle wall no longer turn round on its stairs for ever.
- Less work for the processor when a wall falls or a commander looks for a way round: the same ways are found 1.5 times quicker.
- The battlements stand open again where a wall tower or a bridge joins the wall: the way into the wall towers was shut.
- Bowstrings bend to the archer's hand when he draws.
- The elf woman: no gap under her neck, and her skirt falls over her knees when she sits. Fire on the unit cards is orange, not pink.
- Two names over the items at the lower right no longer run into each other.
- An error in the rules of the battle no longer ends the game: the battle goes back a few seconds and goes on.
- A battle on a large map starts up to two seconds sooner: the small map is drawn beside the game.
- The gallery shows its maps again.
- The game no longer stops for a moment when a bridge, a watchtower or a castle wall falls on a large map.
- A crash when a squad still aimed at an enemy who had already vanished.
- Towers and riders of giants no longer stand inside each other.

## 0.10.1 (2026-12-30)

### Changed
- Mages, paladins and other special soldiers are spread over the ordinary squads and keep apart, instead of walking in one clump.
- Flying soldiers take off forwards: they beat their wings, lean into the climb and rise in an arc, instead of sliding straight up.
- Castles show their fine parts from farther away, and these fade in softly.
- The stones of the gates are darker and older.

### Fixed
- Dracula's face: a third of it was lit from the wrong side and looked cracked.

## 0.10.0 (2026-12-30)

### Added
- Stone gates stand on every field without a castle. The one by the middle flag burns in the colour of the people that hold it: orange for humans, moonlight green for elves, cold green for the undead.
- Fresh soldiers no longer appear out of nothing: they step out of the gate at their base, or out of the middle one while their side holds it. So do you when you come back.
- Walk through the middle gate while your side holds it, and its Ember glows in your weapon for 30 seconds: human blows set enemies on fire, elves heal slowly, the undead gain health with every kill.
- A gate burns behind the title page, in the colour of your people.
- The author's logo and a link to the game's page on GitHub in the corner of the title page.

### Changed
- On fields with gates soldiers come back at a gate only, no longer at every flag of their side. You may still choose any of your flags.

## 0.9.0 (2026-12-28)

### Added
- Time of day is chosen apart from the weather, in 24-hour form, and may stand still or pass. Dawn and dusk are long and different for each weather. A small clock on the screen shows the time.
- Clouds drift with the wind and shade the land: softly by day, much darker at night. Fires and lamps keep lighting what is around them.
- Six new weathers: Racing clouds, Far storm, Morning fog, Moonlit frost, Ash storm and Moonless night. In fog, ash storm and moonless night everybody is nearly blind.
- Five new lands: The Narrows, Drowned Marsh, Great Steppe, and two castles to storm or hold, Mountain Fortress and Lake Castle.
- Light decides who is seen: darkness, clouds, lamps, fires and glowing gear count for both sides, commanders too. In the dark one can sneak, and archers aim worse.
- Trunks stop arrows, and only one in four gets through the leaves of a tree or bush.
- Riders have weight: they gather speed, turn wide and ride men down after a long run, but shield walls, walls and trees stop them dead.
- Fire lights the night: fireballs, burning men and bursts. Greater fireballs with sparks, smoke and scorched ground.
- A fireball in the hand, every spell and the ghost horse light up what is around them. By night they also show their master, and whoever stands beside him, to friend and foe from farther away.
- Dashes in flight last longer, throw enemies back and show a storm of blades or claws. The vampire king grows and shows another face.
- A dash down to the ground ends the flight with a shock wave.
- Flyers killed in the air fall on along their way and crash.
- Two hanging baskets low on the sides of the giant spider: jump at the edge of the deck to get down into one and shoot at enemies beside and under it.
- By night the same seven kinds in every army carry glowing parts and light those beside them.
- Finer surfaces on all soldiers: soft wool, hammered metal, leather, bark and bone, with shade in the folds.
- `scripts/balance.py`: battles without pictures search the numbers of the game for a fair balance by themselves (docs/BALANCE.md).
- The game updates itself: when a newer version is out, the title page offers it. A version that does not start is undone. "Look for updates" in the settings switches it off.
- Summoners in every army call four weak, fast helpers at a time, up to twenty each. Human priest: believers with sticks and stone throwers. Elven druid: wolves and gnomes with hammers. Necromancer: small spiders and skeletons that throw bones.
- Torches can be set in the ground and light the place around them. They burn for three minutes, one in rain or storm.
- By night archers shoot fire arrows: they burn whom they hit, but take longer to reload.
- Fire arrows and fireballs slowly spread fire over grass and trees and leave scorched ground.
- Battles leave traces on the ground.
- Last stand: an army that is nearly beaten, yours or the enemy's, gathers for a last fight.
- Riders ride round the line to hunt mages and bowmen; pikemen guard them.
- The minimap shows castle walls, towers, houses, woods and roads as they stand.
- New war machines. Undead: Grave Hurler, Bell Tower, Chapel Hearse. Elves: Antler Catapult, Dead Oak, Stag Ram.

### Changed
- Shots hurt whoever flies twice as much, and flyers hurt men on the ground half as much.
- Commanders no longer fight over the middle of the field for ever in a war of two castles: they march round it to storm the enemy's castle.
- New weapons and shields in the first-person view, the same as on the soldiers.
- Swordsmen and riders are stronger, and elves do better against the undead. Fire mages of the armies harm crowds less; your own fireball is as strong as before.
- Running soldiers are harder to stop with arrows, and charges hit harder.
- Small battles start closer together, above all on the Great Steppe.
- Softer cloth without stripes on all soldiers.
- Battles of ten thousand run about a third faster.

## 0.8.0 (2026-12-28)

### Added
- New look for every unit of all three peoples, after drawings of their own: new helmets, armour, weapons, shields and faces in calm dark colours. Ghosts can be seen through.
- New pictures of all units in the menus.
- The three giants have hide, fur and shell with folds and shade; a small castle stands on the elephant.
- A lookout with a ladder on each giant: climb it from the deck with jump, see over rail and legs, shoot and steer from there. A bowman keeps watch there when you do not.
- Fighting in the air: whoever flies hurts enemies by touching them, more the closer the contact. A dash does three times as much, but he who dashes takes double harm. Two flyers hurt each other only if one of them dashes. Flyers are easier to hit.
- Spell wheel: hold Q, the battle slows to a tenth and every spell you know stands in a circle, grouped by kind. Point anywhere towards one and click: it goes where you aimed before you pressed Q. Let go of Q to close it.
- Shift switches running on and off; the settings offer holding it as before.
- Flying is a plain control (Y), no longer a skill. Whoever flies stays on the wing when he touches the ground, until Y is pressed again.
- Battle setup: first the kind of battle, then only the maps that fit it. Units stand in framed groups.
- Two new spells known to every hero: Healing Light gives back 45% of your health and 25% to comrades around you; Swiftness doubles your pace for six seconds, on foot and in flight.
- Lanterns and windows of the giants light them in the dark.
- Pikemen form a shield wall whenever enemies are near, and stand beside a player who blocks as a pikeman.
- Sword and other blades hit the man at the crosshair first.
- A click a little before you are ready is kept. Quick blows in rhythm chain, the third is much stronger and sweeps; hurried clicking does less.
- A held blow or shot let go just as it is full does a quarter more harm; a glint and a sound mark the moment.
- A shield or weapon raised just before a blow lands parries it: the attacker staggers and takes more from you.
- Different marks, sounds and hand stops for weak, good, perfect, stopped, head, kill and parry.
- The camera shakes when you hit and are hit; "Camera shake" slider in the settings.
- The hero commands captains within 60 m: 6 follow me, 7 hold the line here, 8 charge, 9 volley.
- Pikemen join the armies of all three peoples, taking part of the legionaries' share, and can be played. Their pikes of 4 metres stop a rider or mounted captain who charges them from the front and hurt him; in groups they close their shields in the front row and hold gates and breaches. Strong only in front: weak from the sides and behind and alone up close, slow, no running.
- Models of pikemen for all three peoples: heavy armour, a shield as tall as a man and a pike of 4 metres.
- Sieges start a short walk from the castle: besiegers wait in several places around it, out of bow shot of the walls, and return there; the garrison is split over several places inside.
- Besiegers whose storm is beaten back think again instead of feeding the walls for ever, and the last men of a battle no longer stand waiting on a flank or at an empty meeting place.
- Castle defenders get less protection than before, now that sieges start close to the walls.
- Castles are a little easier to take: fallen besiegers return after 40 seconds instead of 60, and in Castle Defence the attackers no longer stop to hold their flags once they are outnumbered.
- Soldiers are offered in groups with headings (people, foot, bows, mages, riders and flyers, giants, hero), the weakest first.
- A fallen player looks down on the place from above, not from inside the bodies, walls or ground.
- Compass: a castle and the flag of its keep are one mark; crowded marks close up, the nearest on top.
- Fewer short freezes: the models of beasts and fireballs are made before the battle, and drawing a small army no longer waits for other threads.
- New weather, sandstorm: warm brown light, drifting sand, short sight.
- Rain turns the ground to mud within three minutes; riders lose up to a quarter of their speed in it, beasts a fifth, men on foot a tenth. Paved streets, wall walks and bridges stay firm.

### Fixed
- Castle Defence ends: camps no longer send besiegers new men without end, and in other battles their gifts are limited.
- Darkness hides men from soldiers and heroes led by the computer as it does from you.
- Walls stand four times as much, gates twice; engines and beasts do double harm to them, so fireballs no longer open a castle quickly.
- Soldiers go round deep water by bridges and fords when the way is not much longer.
- The marks that show where a blow came from are red for every people; for the necropolis they were green and hard to understand.
- Flyers can no longer pass through the roof of a cave into the mountain.
- Bowmen on walls look all round, lean out, shoot at giants and move to the side that is attacked.
- The spider takes half as many steps at the same pace, and all giants turn more slowly.
- Units no longer have two pairs of eyes, and the arms of bowmen stay outside their bodies.
- Pictures of units are no longer squeezed; the preview shows the pikeman when he is chosen.
- Fewer freezes in big battles: blows and voices start at once (they are unpacked when the battle begins), the page of the fallen and the dust of a falling wall are prepared before the fight, and a cracking wall or a new ladder no longer reads its model from disk. `NK_SPIKES=40` in the environment prints where the time of every slower frame went.

## 0.7.0 (2026-12-27)

### Added
- Captains lead groups that march, wait and attack together; groups change shape with what happens, and many soldiers roam alone or in small bands.
- Shields are raised against arrows and blows and stop them from the front; groups form shield walls.
- Captains ride in open field and shoot the bow; shield bearers visibly lower and lift their shields; groups pass bridges and stairs in a column.
- Castles four times larger: a royal city, a Gothic vampire castle and an elven forest city, with high keeps, bridges between walls and towers, crowded streets, houses, markets and fields. Every tower and keep can be climbed to the top.
- New land on every map: mountains, canyons, caves, waterfalls, bridges and lone watchtowers; dead land around the Necropolis, magical land around the elves. L03 and L04 are 3 km wide.
- Sharp ground at your feet, new cliffs, moodier light and haze; optional day and night, with music that follows the hour.
- Beasts and riders climb where men cannot; high grass hides soldiers.
- New models: war elephant, great bear, giant widow, dendroid, upright bear, abomination, all horses and the hero's ghost horse of each people.
- New units: angel knight, eagle rider and vampire that fly; captains on foot and mounted; peasants of three peoples.
- 28 new orchestral pieces: town, battle, siege, march, day, night, stealth, victory and defeat for each people, and a title theme joining all three.
- Battles of up to 10000 soldiers.
- New skill tree for the hero: 28 skills, 7 of them summon; they cost mana instead of long waits. Points spent on the old skills are returned.
- Spellbook on Q. Every hero can grow wings (Y), fly and dash.
- New spell effects, 29 painted skill cards; blood on the ground, bodies and blade.
- Battle setup: numbers for every kind of soldier on both sides (up to 10000), equal armies, heroes chosen apart, day and night; the last choice is remembered.
- Gallery inside the game: every model with its clips, detail levels, team colours and damage, and every sound. The browser viewer is gone.
- Blood can be switched off in the settings; the version number shows on the title page.
- Frame limit in the settings: as many as the screen shows (default), 60 or none. Menus use 60, a game in the background 20, so the computer rests when it can.
- F3 shows frames per second and the slowest 1%, in menus and in battle.
- Castle Defence and Assault are fought with lives instead of a clock: the attacker has twice as many, and each side has at most half of the defender's lives in the field at once.
- Armies plan with what their men see: they meet hordes on the way, carry attacks through and use several gates and breaches at once.
- Camps, shrines, watchtowers and relics away from the road reward small parties.
- The enemy hero fights with all his skills, rides, flies and hunts you; he has his crest on the map and a slider for his strength. He knows no more than his side sees.
- Flyers and peasants can be played; people live and work in the castles.
- Six dark weathers: night thunder, blood moon, night fog, ash fall, northern lights, dusk.
- Fire burns in the closed fist; the hand opens and throws.
- New King, Elf Queen and Dracula with their own faces, dress and weapons; Dracula floats instead of walking.
- Music is heard in battle and follows the fight.
- Battle lines: groups near each other dress their ranks before the enemy and go at him together, a horn sounds; ranks with shields hold and push in the clash before the melee; bowmen of a group shoot in volleys; riders go around the flank.
- Castle defence: elves hold their open castle better; a siege is over when hardly any besiegers are left.
- Peasants work with hoe and hammer in hand; the menu shows portraits of the new heroes; horses keep apart nose to tail.

### Changed
- Soldiers no longer get stuck in corners.
- Heroes fly without limit, steer by looking, rise with jump and sink with crouch; in the air they deal half the damage and take three quarters.
- Giant beasts are fifteen men tall, much tougher, slower and rarer; they break walls instead of using gates.
- Soldiers no longer see or shoot through walls, floors and closed gates; weather and night shorten their sight.
- Garrisons and starting troops are spread over the castle; shields close open gates; ladders only where no opening is near.
- Two broad causeways lead down from the Necropolis; bridges and stairs meet their doors; every pit in open country has a way out.
- Fireballs harm men less, buildings and machines more.
- Day turns to night smoothly, with stars; crowns of the elven trees have dense leaves; no more long hitch on first entering the main tower.
- The last men of a beaten army flee when nobody has fallen for two minutes.
- Water slows to a quarter of the speed instead of blocking.
- Ghosts are see-through; units have baked shading in folds and gaps; great beasts cost far less time to draw.
- Music changes mood more calmly; night has its own music.
- Everybody is 1.5 times faster.
- The same seed gives the same battle.
- Progress pictures numbered again in the order they were made.
- Files sorted anew: one folder per people, tests and views apart, the simulation split into parts.

## 0.6.0 - 2026-12-26
- Hero's skill tree: 28 skills, 14 of them active; experience and levels.
- Cheats in the settings.
- Commanders with plans on five difficulties, garrisons, war machines for each race.
- Higher and richer castles, Dracula as hero of the Necropolis, new HUD and marks above soldiers.

## 0.5.0
- All 36 units, horsemen, mages, beasts, ladders and breakable walls. Six modes, saves during a battle.

## 0.4.0
- The hero, castles with interiors, sieges.

## 0.3.0
- Field battle with three races, four maps, eight weathers, menu, HUD, results.

## 0.2.0
- Human units, props, sounds and first music.

## 0.1.0
- Scale test: 1000 soldiers on a 2 km map.
