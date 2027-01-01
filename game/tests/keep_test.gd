extends Node
## A war of two castles: both keeps fall one after the other, with pictures, and the record holds everyone who died. `NK_RECORD=<folder> ... -- keep <race> <folder>`
var b: Battle
var bad := 0

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]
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
	for i in range(0, done.size(), 5): means[int(done[i + 1])] = int(done[i + 3])
	_check((means.has(2) or means.has(64 + 28)) and means.has(64 + 10) and means.has(64 + 12), "the king's fireballs or dashes, lightning and meteors are counted: %s" % means)
	if b.record: print("KEEP kills ", b.sim.kills(), " record ", b.record.file); b.record.close("left")
	print("KEEP ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)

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
