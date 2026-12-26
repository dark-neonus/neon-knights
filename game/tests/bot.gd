extends RefCounted
## Plays the player's part for tests: runs to the nearest flag not owned, fights what is near, takes pictures and measures frame times.
var seconds: float
var folder: String
var clock := 0.0
var _frames: PackedFloat32Array = []
var _shots := 0
var _t := 0.0
var _hold := 0.0
var _last := 0
var _skip := 0 # frames not measured, because saving a picture takes a second

func _init(s: float, f: String) -> void: seconds = s; folder = f

func options(args: Array) -> Dictionary:
	var o := {}
	for a: String in args:
		var k := a.get_slice("=", 0); var v := a.get_slice("=", 1)
		o[k] = int(v) if v.is_valid_int() else float(v) if v.is_valid_float() else v
	return o

func play(b: Battle, dt: float) -> void:
	clock += dt; _t += dt
	if b.player.state.get("kind", 0) == Player.HERO and not b.player._held and b.player.state.alive: b.player.take(int(clock / 5.0) % 4) # tries all arms
	var now := Time.get_ticks_usec()
	_skip -= 1
	if clock > 4 and _skip < 0: _frames.append((now - _last) / 1000.0)
	if clock > 4 and _skip < 0 and now - _last > 60000:
		print("slow frame at %.1f s: %.0f ms | last frame's script parts (us) %s | process %.0f ms | pipelines %d | draw calls %d" % [clock, (now - _last) / 1000.0, b.spent, Performance.get_monitor(Performance.TIME_PROCESS) * 1000, Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	_last = now
	var p := b.player; var f := b._acc / Battle.TICK
	p.state = b.sim.player_state(f)
	if not p.state.alive:
		p._fall(dt)
		if b._down > 5.5: b._enter(["U01", "U03", "U05", "U02"].pick_random(), 0)
	elif b._match:
		var pos: Vector3 = p.state.pos; var goal := Vector2(pos.x, pos.z); var best := INF; var pick := 0
		for i in b._match.flags.size():
			var fl: Dictionary = b._match.flags[i]
			var d := Vector2(pos.x, pos.z).distance_to(fl.pos) + (0.0 if fl.owner != 0 else 500.0)
			if d < best: best = d; pick = i
		goal += b.sim.way(pos.x, pos.z, pick) * 8.0
		var enemy: Vector4 = b.sim.nearest_enemy(pos.x, pos.z, 40.0 if p.state.ranged else 9.0)
		var fight := enemy.w > 0.0
		var to := Vector2(enemy.x, enemy.z) if fight else goal
		var d := to - Vector2(pos.x, pos.z)
		if d.length() > .5: p.yaw = lerp_angle(p.yaw, atan2(d.x, d.y), 1 - exp(-6 * dt))
		p.pitch = lerpf(p.pitch, clampf((enemy.y - pos.y) / maxf(d.length(), 1) + d.length() * .0016 - .08, -.5, .5) if fight else -.05, .1)
		var walk := Vector2.ZERO
		if fight and not p.state.ranged: walk = Vector2(sin(clock) * .4, 1.0 if d.length() > 1.8 else -.2)
		elif not fight and d.length() > 5: walk = Vector2(0, 1)
		if fight and (p.state.ranged or d.length() < 3.0):
			if not p._held and p.state.ready: p.press(true); _hold = randf_range(.1, .9)
			_hold -= dt
			if _hold < 0 and p._held: p.press(false)
		p.order(dt, walk, (1 | (0 if p.state.horse else 16)) if not fight else 0, fight and fmod(clock, 3.0) > 2.4)
	if _t > seconds / 6.0 and _shots < 6:
		_t = 0.0; _shots += 1; _shot(b)
	if clock > seconds: _report(b)

func _shot(b: Battle) -> void:
	_skip = 4
	await RenderingServer.frame_post_draw
	b.get_viewport().get_texture().get_image().save_png("%s/play%d.png" % [folder, _shots])

func _report(b: Battle) -> void:
	clock = -1e9
	var s := _frames.duplicate(); s.sort(); var sum := 0.0
	for v in s: sum += v
	var tail := s.slice(int(s.size() * .99)); var ts := 0.0
	for v in tail: ts += v
	print("bot: avg %.0f FPS, 1%% low %.0f, worst %.0f ms | tick %s ms | score %s pool %s alive %s | kills %s deaths %s" % [1000 * s.size() / sum, 1000 * tail.size() / ts, s[-1], b.sim.take_tick_stats(), b._match.score, b._match.pool, b._match.alive, b.player.state.kills, b.player.state.deaths])
	b.get_tree().quit()
