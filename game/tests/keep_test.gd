extends Node
## With `last` as the third word: the last enemies on a wide steppe, in the fog, while their people leave.
## A war of two castles: both keeps fall one after the other, with pictures, and the record holds everyone who died. `NK_RECORD=<folder> ... -- keep <race> <folder>`
var b: Battle
var bad := 0

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]
	if args.size() > 2: _last(race, out); return
	b = Battle.new(); b.options.merge({"map": "L04", "mode": "M06", "race": race, "enemy_race": "human" if race != "human" else "elf", "weather": "W01", "army": 600, "unit": "U12"}, true)
	b.bot = King.new(); add_child(b)
	await _wait(1.0)
	var keeps := [_keep(0), _keep(1)]
	_check(keeps[0] >= 0 and keeps[1] >= 0, "two keeps")
	b.sim.clash(keeps[0], 1.0)
	var at: Vector2 = b._match.flags[keeps[0]].pos
	b.sim.put_player(at.x, b.sim.floor(at.x, 999, at.y), at.y)
	await _wait(9.0); await _shot(out, "fight"); await _wait(8.0); await _shot(out, "fight2")
	b.sim.give_flag(keeps[0], 1); await _wait(1.2)
	_check(b._match.taken == 1 and b._match.pool.x == 0 and not b._match.both, "our keep is lost")
	await _shot(out, "lost")
	b.sim.give_flag(keeps[0], 1); b.sim.give_flag(keeps[1], 0); await _wait(1.2)
	_check(b._match.both and b._match.pool == Vector2i.ZERO and b._match.last > 470, "both keeps have fallen")
	await _shot(out, "both"); await _wait(3.0)
	_check(b._match.winner < 0, "the battle goes on")
	var done := b.sim.deeds(); var means := {}
	for i in range(0, done.size(), 7): means[int(done[i + 1])] = int(done[i + 3])
	_check((means.has(2) or means.has(64 + 28)) and means.has(64 + 10), "the king's fireballs or dashes and his lightning are counted: %s" % means)
	if b.record: print("KEEP kills ", b.sim.kills(), " record ", b.record.file); b.record.close("left")
	await _page(race, out, "page")
	print("KEEP ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)

## The page after the battle, with what this one gave, and a click on it.
func _page(race: String, out: String, id: String) -> void:
	var told: Dictionary = b.story.story(); var file: String = told.record
	_check(told.route.size() > 10 and told.ground != null and told.deeds.size() > 0, "a story: %d %s %s" % [told.route.size(), told.ground, told.deeds])
	var p: Node = (load("res://ui/pages/results.tscn") as PackedScene).instantiate()
	remove_child(b); add_child(p)
	p.open({"won": true, "reason": "No soldiers left", "score": Vector2(b.sim.kills()), "kills": 1234, "deaths": told.falls.size(), "time": 754.0, "xp": 300, "race": race, "story": told})
	await _wait(1.0); await _shot(out, id)
	for c: Node in p.find_children("*", "Button", true, false):
		if c.caption == "Great fun": c.pressed.emit()
	await _wait(.3); _check(file == "" or FileAccess.get_file_as_bytes(file).size() > 0, "the answer is written")
	if file != "":
		await _wait(.7); var pic := Image.load_from_file(file.get_basename() + ".jpg")
		_check(pic != null and pic.get_width() == get_viewport().get_texture().get_width(), "the page is saved beside the record")
	told.record = ""
	p.queue_free(); p = (load("res://ui/pages/results.tscn") as PackedScene).instantiate(); add_child(p)
	var side: float = told.world; var way := PackedVector2Array() # a way with two deaths, and more weapons than fit
	for i in 300: way.append(Vector2.INF if i in [120, 210] else Vector2(side * (.2 + .0019 * i), side * (.5 + .12 * sin(i * .05 + int(i > 120) + int(i > 210)))))
	told.route = way; told.falls = [{"t": 130.0, "who": "Crossbowman", "far": 64.0, "at": way[119]}, {"t": 320.0, "who": "falling walls", "far": 0.0, "at": way[209]}]
	for n: String in ["Sword", "Men you called", "War engine", "Under the hooves"]: told.deeds.append({"name": n, "kills": 1, "harm": 40.0})
	p.open({"won": false, "reason": "No soldiers left", "score": Vector2(b.sim.kills()), "kills": 52, "deaths": 2, "time": 754.0, "xp": 120, "race": race, "story": told})
	await _wait(1.0); await _shot(out, id + "2")
	p.queue_free(); b.queue_free(); await _wait(.3)

func _last(race: String, out: String) -> void:
	var foe := "human" if race != "human" else "elf"; var men := []; men.resize(21); men.fill(0)
	men[0] = 500; men[2] = 200; men[14] = 40; men[15] = 40; men[11] = 0
	b = Battle.new(); b.options.merge({"map": "L09", "mode": "M02", "race": race, "enemy_race": foe, "weather": "W01", "unit": "U12", "counts": [men, men.duplicate()]}, true)
	b.bot = King.new(); add_child(b); await _wait(2.0)
	b.sim.cull(1, 90); await _wait(3.0)
	_check(b.hud.few and b.hud.last.size() > 0, "the last 90 are marked through the fog")
	print("KEEP last groups ", b.hud.last.size(), " from ", b._match.few, " alive ", b._match.alive)
	await _shot(out, "last"); b.hud.chart.place(2, b.hud.size); await _wait(.5); await _shot(out, "last_map"); b.hud.chart.place(1, b.hud.size)
	var camp: Vector3 = b.sim.places().bases[1]; b.sim.put_player(camp.x - 25, b.sim.floor(camp.x - 25, 999, camp.z), camp.z); await _wait(9.0); await _shot(out, "people")
	print("KEEP last ok" if bad == 0 else "KEEP last %d failed" % bad); get_tree().quit(bad)

func _keep(team: int) -> int:
	for c: Dictionary in b.sim.castles():
		if c.team != team: continue
		for i in b._match.flags.size(): if b._match.flags[i].pos.distance_to(Vector2(c.centre.x, c.centre.z)) < 60.0: return i
	return -1

func _check(good: bool, what: String) -> void:
	if not good: bad += 1; print("KEEP failed: ", what, " ", b._match)
func _wait(s: float) -> void: await get_tree().create_timer(s).timeout
func _shot(folder: String, id: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [folder, id])

## Throws fireballs at the nearest enemy and casts one spell after the other.
class King extends RefCounted:
	var clock := 0.0
	var next := 1.5
	var spells := [10, 12, 11, 24]
	func play(x: Battle, dt: float) -> void:
		clock += dt; var p := x.player; p.state = x.sim.player_state(x._acc / Battle.TICK)
		if not p.state.alive:
			if x._down > .5: x._enter("U12", 0)
			return
		if clock < 1.0: return
		if p.state.item != 3: p.take(3); x.sim.cheat(true); var ranks := PackedByteArray(); ranks.resize(31); ranks.fill(1); x.sim.learn(ranks)
		var pos: Vector3 = p.state.pos; var e: Vector4 = x.sim.nearest_enemy(pos.x, pos.z, 60.0)
		if e.w > 0.0: p.yaw = atan2(e.x - pos.x, e.z - pos.z); p.pitch = clampf((e.y - pos.y) / maxf(Vector2(e.x - pos.x, e.z - pos.z).length(), 1.0) - .03, -.4, .3)
		if clock > next and e.w > 0.0:
			next = clock + 2.0; x.sim.cast_at(Skills.order(spells[0]) + 1, Vector3(e.x, e.y, e.z)); spells.append(spells.pop_front())
		if fmod(clock, 1.3) < .9: if not p._held: p.press(true)
		elif p._held: p.press(false)
		p.order(dt, Vector2.ZERO, 0, false)
