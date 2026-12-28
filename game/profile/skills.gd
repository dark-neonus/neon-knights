class_name Skills
## The hero's skills: what there is, what the player has learned, experience. Kept in user://hero.cfg. Only the hero has them.
## Numbers of the skills are those of native/src/sim/magic.rs.

const BRANCHES := [["War", Color("ff6a48")], ["Storm", Color("ffb14a")], ["Wild", Color("7fd86a")], ["Shadow", Color("c07cff")]]
## Per branch: root, then three rows of left and right. Each needs the one above it.
const TREE := [[0, 1, 3, 2, 4, 5, 6], [7, 8, 10, 9, 11, 12, 13], [14, 15, 17, 16, 18, 19, 20], [21, 23, 24, 22, 26, 25, 27]]
const ROOTS := [0, 7, 14, 21] # these have three ranks
const WINGS := 28 # every hero has them from the start
const SUMMONS := [6, 16, 19, 20, 25, 27]
const HEAL := 29 # Healing Light and Swiftness, known to every hero too
const HASTE := 30
const GIVEN := [HEAL, HASTE]
## What a spell does, for the wheel and the tree: name, colour, skills. In the order of the wheel.
const TYPES := [["Attack", Color("ff5f46"), [4, 10, 11, 12, 13, 24]], ["Summon", Color("5fe0a0"), [6, 16, 19, 20, 25, 27]], ["Move", Color("62b4ff"), [30, 3, 23]], ["Protect", Color("ffd45c"), [29, 5, 17, 18, 26]]]
## The active ones in the order of ACTIVE in magic.rs: seconds until the same one is ready again, and mana.
const ACTIVE := {3: [3, 15], 4: [4, 25], 5: [30, 45], 6: [20, 40], 10: [2, 20], 11: [6, 30], 12: [8, 50], 13: [6, 40], 16: [10, 35], 17: [5, 25], 18: [4, 20], 19: [8, 45], 20: [20, 60], 23: [1, 12], 24: [3, 25], 25: [12, 30], 26: [8, 25], 27: [8, 40], 29: [15, 35], 30: [12, 20], 28: [1.5, 0]}
const PLACES := 8 # in the book
const KEYS := ["Z", "X", "V", "B", "G", "T", "H", "N"]
const CODES := [KEY_Z, KEY_X, KEY_V, KEY_B, KEY_G, KEY_T, KEY_H, KEY_N]
const WING_KEY := ["Y", KEY_Y]
const BOOK := ["Q", KEY_Q]
const FIRST := 3 # points to begin with
const ALL := [
	["steel", "Sharp Steel", "Sword, bow and hammer do 10% more damage with each rank, and so do your leap and your dash."],
	["thirst", "Bloodthirst", "Every enemy you kill gives you 12 health."],
	["execute", "Executioner", "Double damage to enemies who have little health left."],
	["leap", "Titan's Leap", "Jump sixteen metres ahead, over heads and hedges, and land with a shockwave."],
	["split", "Earthsplitter", "A crack runs 34 metres ahead, throws up all in its way and breaks gates. The broken ground slows whoever crosses it."],
	["giant", "Giant", "For fifteen seconds you are three metres taller, reach further, hit almost twice as hard and take half the harm."],
	["banner", "Rallying Banner", "Plant a banner: eight fallen comrades of your people gather around it and hold that place for 35 seconds."],
	["ember", "Embers", "Fireballs, meteors and lightning do 12% more damage with each rank, and fire bursts wider."],
	["brand", "Burning Blade", "Whoever your sword touches catches fire."],
	["phoenix", "Phoenix", "Once in every life you do not die: you rise from an explosion of flames with half your health."],
	["lightning", "Chain Lightning", "A bolt leaps through up to ten enemies."],
	["nova", "Frost Nova", "Freezes everyone within fourteen metres for four seconds."],
	["rain", "Meteor Rain", "Fifteen burning rocks fall where you look. They break walls and houses too."],
	["tornado", "Tornado", "A whirlwind walks where you look for eight seconds, draws men in and hurls them into the air."],
	["voice", "Caller's Voice", "All you summon have 20% more health and stay 15% longer with each rank."],
	["well", "Deep Well", "You hold 130 mana instead of 100, and every enemy you slay gives half as much again."],
	["archers", "Spectral Archers", "Eight ghostly bowmen appear where you look, on top of a wall as well, and shoot from there for 30 seconds."],
	["mire", "Quagmire", "The ground becomes a swamp 24 metres wide. For 14 seconds men and horses hardly get through."],
	["thorns", "Living Wall", "A wall 16 metres long grows across their path for 18 seconds. It stops men and arrows, and it stings. Beasts tread it down."],
	["charge", "Ghost Riders", "Ten horsemen of old burst out behind you and ride straight on over everybody."],
	["guardian", "Guardian", "Calls a stone paladin, a walking tree or a giant of dead flesh, as your people have it. It follows you for 40 seconds."],
	["evade", "Shadow Step", "12% of all blows and arrows miss you with each rank."],
	["stab", "Backstab", "Double damage from behind."],
	["blink", "Blink", "Be twenty metres further on in an instant."],
	["drain", "Life Drain", "Tears life out of eight enemies around you and gives it to you."],
	["mirror", "Mirror Images", "Three images of you fight on for 14 seconds, while nobody sees you for the first six."],
	["fog", "Night Fog", "A bank of black fog, 36 metres wide, for 18 seconds. Enemies cannot see or shoot into it, out of it or through it."],
	["raising", "Raise the Dead", "Up to twelve fallen soldiers of either side get up and fight for you for 35 seconds."],
	["wings", "Wings", "Every hero can fly: as an angel, on the wings of an eagle, or as lord of the bats. Jump and crouch rise and sink, a blow is a dash that harms and throws back all in its way, and aimed down it strikes the ground. From the air you do half the harm to those on the ground; you take a quarter less, but shots hurt twice as much; the same key brings you back down."],
	["heal", "Healing Light", "Light mends you: 45% of your full health within three seconds, and 25% to every comrade within ten metres. Every hero knows it."],
	["haste", "Swiftness", "For six seconds you walk, run and fly twice as fast. Not in the saddle or on a beast. Every hero knows it."],
]

const VERSION := 2 # of the tree

static var path := "user://hero.cfg"
static var xp := 0
static var ranks := PackedByteArray()
static var slots: Array = [] # numbers of the skills on the keys, -1 empty


## With cheats the skills are kept apart, so the honest ones stay as they are.
static func file() -> String: return path.replace(".cfg", "_cheats.cfg") if Settings.cheats else path


static func load() -> void:
	var f := ConfigFile.new()
	var known := f.load(file()) == OK
	xp = int(f.get_value("hero", "xp", 0)) if known else 0
	ranks = PackedByteArray(); ranks.resize(ALL.size())
	slots = _empty(); _given()
	if not known or int(f.get_value("hero", "tree", 1)) != VERSION: _put_given(); return # other skills: all points are free again
	var old: Variant = f.get_value("hero", "ranks", [])
	if old is Array: for i in mini(old.size(), ranks.size()): ranks[i] = clampi(int(old[i]), 0, most(i))
	_given()
	if left() < 0: _none() # a changed file
	var kept: Variant = f.get_value("hero", "slots", [])
	if kept is Array: for i in mini(kept.size(), PLACES): if ACTIVE.has(int(kept[i])) and int(kept[i]) != WINGS and ranks[int(kept[i])] > 0 and not int(kept[i]) in slots: slots[i] = int(kept[i])
	# Put on a free key once; taken off by the player it stays off.
	for i: int in GIVEN:
		if not f.get_value("hero", ALL[i][0], false) and not i in slots and -1 in slots: slots[slots.find(-1)] = i


static func save() -> void:
	var f := ConfigFile.new()
	f.set_value("hero", "tree", VERSION); f.set_value("hero", "xp", xp); f.set_value("hero", "ranks", Array(ranks)); f.set_value("hero", "slots", slots); 
	for i: int in GIVEN: f.set_value("hero", ALL[i][0], true)
	var err := f.save(file())
	if err != OK: push_warning("Skills not saved: " + error_string(err))


static func most(i: int) -> int: return 3 if i in ROOTS else 1


## Experience for the step from a level to the next one.
static func price(level: int) -> int: return 60 + 30 * level


## [level, experience since then, experience for the next level]
static func level() -> Array:
	var l := 1; var rest := xp
	while rest >= price(l): rest -= price(l); l += 1
	return [l, rest, price(l)]


static func left() -> int:
	if Settings.cheats: return 99
	var used := 0
	for r in ranks: used += r
	used -= ranks[WINGS] + ranks[HEAL] + ranks[HASTE]
	return FIRST + level()[0] - 1 - used


## The skill that has to be learned before.
static func before(i: int) -> int:
	for b: Array in TREE:
		var k := b.find(i)
		if k > 0: return b[0] if k < 3 else b[k - 2]
	return -1


static func can(i: int) -> bool: return left() > 0 and ranks[i] < most(i) and (Settings.cheats or before(i) < 0 or ranks[before(i)] > 0)


## Learns a skill, or puts a learned active one on a key or takes it off.
static func press(i: int) -> bool:
	if i == WINGS: return false
	if can(i):
		ranks[i] += 1
		if ACTIVE.has(i) and -1 in slots: slots[slots.find(-1)] = i
	elif ACTIVE.has(i) and ranks[i] > 0:
		if i in slots: slots[slots.find(i)] = -1
		elif -1 in slots: slots[slots.find(-1)] = i
		else: return false
	else: return false
	save()
	return true


static func forget() -> void:
	_none(); slots = _empty(); _put_given(); save()


static func _empty() -> Array: var a := []; a.resize(PLACES); a.fill(-1); return a
static func _none() -> void: ranks.fill(0); _given()
static func _given() -> void: ranks[WINGS] = 1; for i: int in GIVEN: ranks[i] = 1
static func _put_given() -> void: for i: int in GIVEN: slots[slots.find(-1)] = i


## Branch it belongs to, -1 for the wings.
static func branch(i: int) -> int:
	for b in 4: if i in TREE[b]: return b
	return -1


## Place of its type in TYPES, -1 for what is not a spell.
static func type_of(i: int) -> int:
	for t in TYPES.size(): if i in TYPES[t][2]: return t
	return -1


## Number for `BattleSim.cast` and `skill_waits`.
static func order(i: int) -> int: return ACTIVE.keys().find(i)


## After a battle. Returns what was won.
static func gain(won: bool, kills: int) -> int:
	if Settings.cheats: return 0
	var n := (100 if won else 35) + kills
	xp += n; save()
	return n


static var _pics := {} # kept, or they are gone before they are drawn
static func pic(i: int) -> Texture2D:
	if not _pics.has(i): _pics[i] = load("res://ui/art/skills/%s.png" % ALL[i][0])
	return _pics[i]
