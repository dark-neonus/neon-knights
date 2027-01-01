class_name Chronicle extends RefCounted
## What the player did in this battle, for the page after it: his way over the land, weapons and spells, what killed him, and one piece of advice.

const WEAPONS := ["Sword", "Spear", "Bow", "Crossbow", "Longsword", "Greatsword", "Hammer", "Sword", "Fireball", "Frost", "", "", "", "Sword", "", "", "", "Pike", "Staff"] # by UnitData.LIKE
const MEANS := {2: "Fireball", 3: "Hammer", 4: "Fire on them", 5: "Under the hooves", 6: "Great beast", 7: "War engine", 8: "Men you called"} # numbers of native/src/sim/deeds.rs
const NATURE := {4: "fire", 7: "a war engine", 9: "a fall", 10: "falling walls"}
const SPELL := 64
const EVERY := .5 # seconds
const LOW := .4   # share of his health

var battle: Battle
var route := PackedVector2Array() # INF where he was dead
var orders := 0
var heals := 0
var _wait := 0.
var _fights := 0.   # seconds with an enemy near
var _alone := 0.    # of them without friends near
var _idle := 0.     # seconds without an enemy within 60 m, after the first fight
var _lows := 0
var _was := 1.
var _alone_deaths := 0
var _last_alone := false
var _lived := false


func _init(b: Battle) -> void:
	battle = b
	b.player.ordered.connect(func(_o: int, heard: int) -> void: orders += int(heard > 0))
	b.hud.book.used.connect(func(i: int, _at: Variant) -> void: heals += int(i == 29))


func look(dt: float) -> void:
	_wait -= dt
	if _wait > 0.: return
	_wait = EVERY
	var s := battle.player.state; var lives: bool = s.get("alive", false)
	if not lives:
		if _lived: route.append(Vector2.INF); _alone_deaths += int(_last_alone)
		_lived = false; _was = 1.; return
	_lived = true; route.append(Vector2(s.pos.x, s.pos.z))
	var near := battle._near
	if near.y > 0: _fights += EVERY; _alone += EVERY * float(near.x < 4)
	elif _fights > 0. and battle._near_far.y == 0: _idle += EVERY
	_last_alone = near.x < 4 and near.y > 2 * near.x
	var hp: float = s.hp / maxf(s.hp_max, 1.)
	if hp < LOW and _was >= LOW: _lows += 1
	_was = hp


static func means_name(kind: int, by: int) -> String:
	if by >= SPELL: return Skills.ALL[by - SPELL][1] if by - SPELL < Skills.ALL.size() else "A spell"
	if MEANS.has(by): return MEANS[by]
	if kind == Player.HERO: return "Bow" if by == 1 else "Sword"
	if kind in Player.FOLK: return "Bare hands and hoe"
	return WEAPONS[UnitData.LIKE[kind]]


## Everything the page shows.
func story() -> Dictionary:
	var sim := battle.sim; var sums := {}
	var d := sim.deeds()
	for i in range(0, d.size(), 7):
		var n := means_name(int(d[i]), int(d[i + 1])); var e: Array = sums.get(n, [0, 0.])
		sums[n] = [e[0] + int(d[i + 4]), e[1] + d[i + 3]]
	var rows := []
	for n: String in sums: rows.append({"name": n, "kills": sums[n][0], "harm": sums[n][1]})
	rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.kills > b.kills or a.kills == b.kills and a.harm > b.harm)
	var falls := []; var w := sim.ends()
	for i in range(0, w.size(), 6):
		var by := int(w[i + 2]); var who: String = battle.libs[1].name_of(int(w[i + 1])) if w[i + 1] >= 0 else NATURE.get(by, "an unknown hand")
		falls.append({"t": w[i], "who": who, "far": w[i + 3] if w[i + 1] >= 0 else 0., "at": Vector2(w[i + 4], w[i + 5])})
	return {"route": route, "world": sim.map_size(), "ground": battle.hud.chart.picture(), "flags": battle._match.flags, "deeds": rows, "falls": falls, "tip": _tip(rows, falls), "record": battle.record.file if battle.record else ""}


## The most useful thing to say, or praise.
func _tip(rows: Array, falls: Array) -> String:
	var harm := 0.
	for r: Dictionary in rows: harm += r.harm
	var hero: bool = battle.player.state.get("kind", 0) == Player.HERO or battle.options.unit == "U12"
	var long: bool = battle._match.time > 240.
	if _alone_deaths > 0 and _alone_deaths * 2 >= falls.size(): return "You fell far from your men, with enemies all round. Stay where your soldiers fight, or leave before the ring closes."
	if hero and _lows >= 3 and heals == 0: return "You were badly hurt %d times and never used Healing Light. Keep it for such moments." % _lows
	if hero and long and orders == 0: return "You gave no orders. Call the groups near you to follow or to charge: a storm with many men goes through."
	if rows and harm > 0. and rows.size() > 1 and rows[0].harm > .8 * harm and hero: return "Nearly all your harm came from one thing: %s. Against single strong enemies another weapon may do more." % rows[0].name
	if long and _idle > .4 * battle._match.time: return "For %d minutes no enemy was near you. Open the map and go where the red groups are." % maxi(1, roundi(_idle / 60.))
	if _fights > 30. and _alone > .6 * _fights: return "You mostly fought alone. Beside your men you take less harm."
	if battle._match.winner == 1 and falls.size() < 2: return "The day was lost, but not by you. Your men can count on you."
	return "Well fought. Your men can count on you." if falls.size() < 2 else "Look where you fell on the map: what stood there will stand there next time."
