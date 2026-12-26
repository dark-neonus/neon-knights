# Changelog

Versions follow `major.minor.patch`: minor for new features, patch for fixes. The number lives in `game/project.godot` (`config/version`) and `native/Cargo.toml`. Every change that a player can notice gets a line under Unreleased.

## Unreleased (0.7.0)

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

### Changed
- Soldiers no longer get stuck in corners.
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
