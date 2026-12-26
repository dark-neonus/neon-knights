extends Node
## Breaks a wall, raises a ladder, climbs it and steps on a beast, with pictures. `-- siege <race> <folder>`
var b: Battle

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]; var bad := 0
	b = Battle.new(); b.options.merge({"map": "L03", "mode": "M05", "race": "human", "enemy_race": race, "weather": "W01", "army": 300}, true)
	b.bot = Quiet.new(); add_child(b)
	await _wait(.5)
	# A stretch of wall with a place for a ladder beside it.
	var pieces := b.sim.castle_pieces(); var c: Dictionary = b.sim.castles()[0]; var done := false
	var order := range(pieces.size()).filter(func(i: int) -> bool: return pieces[i].id in ["B01", "B02"] and pieces[i].team == 1 and _out(pieces[i], c).dot(((pieces[i].pos - c.centre) * Vector3(1, 0, 1)).normalized()) > .94)
	order.sort_custom(func(i: int, j: int) -> bool: return pieces[i].pos.distance_to(c.centre) > pieces[j].pos.distance_to(c.centre))
	for k: int in order:
		var p: Dictionary = pieces[k]
		if done: continue
		var away := _out(p, c)
		var foot: Vector3 = p.pos + away * 4.6
		b.sim.put_player(foot.x, b.sim.floor(foot.x, 999, foot.z), foot.z); b.sim.step()
		if not b.sim.player_state(1).ladder: continue
		done = true
		b.player.yaw = atan2(-away.x, -away.z)
		await _press(32, 3.2)
		await _shot(out, race + "_ladder")
		var at := b.sim.ladders()
		var high := 0.0
		for i in 3: # the men on the wall may push it over
			if high > 5.5: break
			b.sim.put_player(at[0], at[1], at[2]); await _press(16, .1)
			if b.sim.player_state(1).at_hand != 6: await _wait(3.0); await _press(16, .1)
			b.bot.walk = Vector2(0, 1); await _wait(1.8)
			if i == 0: await _shot(out, race + "_climbing")
			await _wait(2.2); await _shot(out, race + "_over"); await _wait(.6); b.bot.walk = Vector2.ZERO; high = b.sim.player_state(1).pos.y - at[1]
		print("SIEGE %s climbed %.1f m of 6" % [race, high])
		if high < 5.5: bad += 1
		# Now the walls next to it, seen from outside.
		var far := foot + away * 11; b.sim.put_player(far.x, b.sim.floor(far.x, 999, far.z), far.z); b.player.pitch = .05
		var near := range(pieces.size()).filter(func(i: int) -> bool: return pieces[i].id in ["B01", "B02"] and pieces[i].pos.distance_to(p.pos) < 14)
		for i: int in near: b.sim.hit_wall(i, 1500 if race != "elf" else 700)
		await _wait(.4); await _shot(out, race + "_cracked")
		b.sim.hit_wall(k, 1e6)
		for i: int in near.slice(0, 2): b.sim.hit_wall(i, 1e6)
		await _wait(.5); await _shot(out, race + "_falling"); await _wait(3.5); await _shot(out, race + "_breach")
		# Through the gap.
		b.sim.put_player(foot.x, b.sim.floor(foot.x, 999, foot.z), foot.z); b.bot.walk = Vector2(0, 1); await _wait(5.0); b.bot.walk = Vector2.ZERO
		var pos: Vector3 = b.sim.player_state(1).pos; var inside: bool = (pos - p.pos).dot(away) < -3; print("SIEGE %s through the gap: %s" % [race, inside])
		if not inside and b.sim.player_state(1).alive: bad += 1
	if not done: bad += 1; print("SIEGE no place found")
	print("SIEGE ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)

## Outwards, square to the wall.
func _out(p: Dictionary, c: Dictionary) -> Vector3:
	var n := Basis(Vector3.UP, deg_to_rad(p.yaw)) * Vector3.BACK
	return n if n.dot(p.pos - c.centre) > 0 else -n

func _press(keys: int, then: float) -> void: b.bot.keys = keys; await _wait(then)
func _wait(s: float) -> void: await get_tree().create_timer(s).timeout
func _shot(folder: String, id: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [folder, id])

class Quiet extends RefCounted:
	var walk := Vector2.ZERO
	var keys := 0
	func play(x: Battle, dt: float) -> void:
		x.player.state = x.sim.player_state(x._acc / Battle.TICK)
		if not x.player.state.alive: return
		x.player.order(dt, walk, keys, false); keys = 0
