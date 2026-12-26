class_name Skills
## The hero's skills: what there is, what the player has learned, experience. Kept in user://hero.cfg. Only the hero has them.
## Numbers of the skills are those of native/src/magic.rs.

const BRANCHES := [["War", Color("ff6a48")], ["Storm", Color("ffb14a")], ["Spirit", Color("62d0f2")], ["Shadow", Color("c07cff")]]
## Per branch: root, then three rows of left and right. Each needs the one above it.
const TREE := [[0, 2, 5, 4, 3, 1, 25], [6, 8, 10, 9, 11, 7, 26], [12, 15, 13, 17, 14, 16, 27], [18, 19, 21, 20, 23, 24, 22]]
const ROOTS := [0, 6, 12, 18] # these have three ranks
## The active ones in the order of ACTIVE in magic.rs, with their waiting time.
const ACTIVE := {1: 14, 5: 10, 7: 28, 10: 12, 13: 18, 16: 50, 19: 6, 21: 14, 22: 45, 23: 24, 24: 30, 25: 60, 26: 30, 27: 35}
const KEYS := ["Q", "Z", "X", "V", "G"]
const CODES := [KEY_Q, KEY_Z, KEY_X, KEY_V, KEY_G]
const FIRST := 3 # points to begin with
const ALL := [
	["steel", "Sharp Steel", "Sword, bow and hammer do 10% more damage with each rank."],
	["whirl", "Whirlwind", "Three seconds of spinning steel: everyone around you is struck again and again."],
	["thirst", "Bloodthirst", "Every enemy you kill gives you 12 health."],
	["earth", "Earthbreaker", "Shockwaves of the hammer and of your leap reach 40% further."],
	["execute", "Executioner", "Double damage to enemies who have little health left."],
	["leap", "Titan's Leap", "Jump sixteen metres ahead and land with a shockwave."],
	["ember", "Embers", "Fireballs and meteors do 12% more damage and burst wider with each rank."],
	["rain", "Meteor Rain", "Fifteen burning rocks fall where you look. They break walls and houses too."],
	["brand", "Burning Blade", "Whoever your sword touches catches fire."],
	["quick", "Quick Hands", "All your weapons are ready 20% sooner."],
	["lightning", "Chain Lightning", "A bolt leaps through up to ten enemies."],
	["phoenix", "Phoenix", "Once in every life you do not die: you rise from an explosion of flames with half your health."],
	["skin", "Thick Skin", "12% more health with each rank."],
	["nova", "Frost Nova", "Freezes everyone within fourteen metres for four seconds."],
	["steed", "Wind Steed", "The ghost horse runs 30% faster."],
	["breath", "Deep Breath", "Your wounds begin to close after one second of rest, not four."],
	["guard", "Spirit Guard", "Eight ghostly knights fight beside you for 25 seconds."],
	["banner", "Banner of Courage", "Soldiers near you heal all the time, and neither fire nor frost holds them."],
	["evade", "Shadow Step", "12% of all blows and arrows miss you with each rank."],
	["blink", "Blink", "Be twenty metres further on in an instant."],
	["stab", "Backstab", "Double damage from behind."],
	["drain", "Life Drain", "Tears life out of eight enemies around you and gives it to you."],
	["raising", "Raise the Dead", "Up to twelve fallen soldiers of either side get up and fight for you for 35 seconds."],
	["terror", "Terror", "Everyone within eighteen metres runs from you."],
	["bats", "Swarm of Bats", "Fly for six seconds as a swarm of bats. Nothing can hurt you, no wall can stop you."],
	["giant", "Giant", "For fifteen seconds you are three metres taller, reach further, hit almost twice as hard and take half the harm."],
	["vortex", "Vortex", "Drags everyone within seventeen metres to one place, then bursts."],
	["dome", "Dome of Light", "For twelve seconds no arrow and no stone comes within nine metres of you."],
]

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
	slots = [-1, -1, -1, -1, -1]
	if not known: return
	var old: Variant = f.get_value("hero", "ranks", [])
	if old is Array: for i in mini(old.size(), ranks.size()): ranks[i] = clampi(int(old[i]), 0, most(i))
	if left() < 0: ranks.fill(0) # a changed file
	var kept: Variant = f.get_value("hero", "slots", [])
	if kept is Array: for i in mini(kept.size(), slots.size()): if ACTIVE.has(int(kept[i])) and ranks[int(kept[i])] > 0 and not int(kept[i]) in slots: slots[i] = int(kept[i])


static func save() -> void:
	var f := ConfigFile.new()
	f.set_value("hero", "xp", xp); f.set_value("hero", "ranks", Array(ranks)); f.set_value("hero", "slots", slots)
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
	ranks.fill(0); slots = [-1, -1, -1, -1, -1]; save()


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
