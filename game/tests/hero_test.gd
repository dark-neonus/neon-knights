extends "res://tests/bot.gd"
## Shows the hero's weapons on a crowd close by and takes a picture at the right moments. `-- hero <folder> [options]`
const PLAN := [[1, 1.4, .8, "bow"], [3, 1.2, .55, "fireball"], [3, 2.0, -.8, "burning"], [2, 1.2, .12, "hammer_up"], [2, 1.6, .2, "hammer_hit"], [0, 1.2, .1, "sword"]] # item, seconds, picture after release (or the time in the phase), name
var _k := -1
var _p := 0.0
var _shot_done := false
var _step := 0

func play(b: Battle, dt: float) -> void:
	clock += dt
	var p := b.player; p.state = b.sim.player_state(b._acc / Battle.TICK)
	if clock < 2.5: p.order(dt, Vector2.ZERO, 0, false); return
	if not p.state.alive: b._enter("U12", 0); return
	if _k >= PLAN.size(): flight(b, dt); return
	_p += dt
	if _k < 0 or _p > PLAN[_k][1] + 1.2:
		_k += 1; _p = 0.0; _shot_done = false
		if _k >= PLAN.size(): return
		p.take(PLAN[_k][0])
		var pos: Vector3 = p.state.pos; var e: Vector4 = b.sim.nearest_enemy(pos.x, pos.z, 3000)
		if e.w > 0:
			var near := 14.0 if PLAN[_k][0] in [1, 3] else 2.6
			if PLAN[_k][3] != "burning" or pos.y < -50: b.sim.put_player(e.x + near * .5, e.y + 3, e.z - near)
	p.state = b.sim.player_state(1.0)
	var pos2: Vector3 = p.state.pos; var q: Vector4 = b.sim.nearest_enemy(pos2.x, pos2.z, 60)
	if q.w > 0: p.yaw = atan2(q.x - pos2.x, q.z - pos2.z); p.pitch = clampf((q.y + .3 - pos2.y) / maxf(Vector2(q.x - pos2.x, q.z - pos2.z).length(), 1.0), -.5, .4) + (.04 if PLAN[_k][0] == 3 else -.1)
	var throw: float = PLAN[_k][1]
	if PLAN[_k][3] != "burning":
		if _p > .3 and _p < throw and not p._held: p.press(true)
		if _p >= throw and p._held and PLAN[_k][3] not in ["bow", "hammer_up"]: p.press(false)
	if not _shot_done and _p > throw + PLAN[_k][2]:
		_shot_done = true
		b.get_viewport().get_texture().get_image().save_png("%s/%s.png" % [folder, PLAN[_k][3]])
		if p._held: p.press(false)
	p.order(dt, Vector2.ZERO, 0, false)


## After the weapons: on wings he casts from the air.
func flight(b: Battle, dt: float) -> void:
	var p := b.player; _p += dt
	if _step == 0:
		_step = 1; _p = 0.0; var e: Vector4 = b.sim.nearest_enemy(p.state.pos.x, p.state.pos.z, 3000)
		b.sim.put_player(e.x, e.y, e.z - 22.0); p.yaw = 0.0; p.pitch = -.35; b.sim.cheat(true)
		var ranks := PackedByteArray(); ranks.resize(31); ranks.fill(1); b.sim.learn(ranks)
		b.sim.cast(Skills.order(Skills.WINGS) + 1)
	elif _p > 1.5 and _step == 1:
		_step = 2; print("winged ", b.sim.magic_state()[4] > 0)
		b.sim.cast_at(Skills.order(12) + 1, b.sim.looked_at(p.yaw, p.pitch)) # rain of fire
	elif _p > 2.1 and _step == 2:
		_step = 3; print("rain waits ", b.sim.skill_waits()[Skills.order(12)] > 0.0); b.sim.cast(Skills.order(11) + 1) # frost ring
	elif _p > 2.7 and _step == 3:
		_step = 4; var w := b.sim.skill_waits(); print("nova waits ", w[Skills.order(11)] > 0.0, ", still winged ", b.sim.magic_state()[4] > 0)
		b.get_viewport().get_texture().get_image().save_png("%s/hero_casts_in_flight.png" % folder)
		b.get_tree().quit()
	p.order(dt, Vector2.ZERO, 0, false)
