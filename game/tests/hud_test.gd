extends SceneTree
## Pictures and checks of the display in a real battle:
##   scripts/turn.sh tools/godot/godot --path game --resolution 1280x720 -s ui/hud_test.gd -- <folder>/<name> race=elf map=L03 mode=M05 [unit=U11] [army=40 balance=.8]
var bad := 0


func _initialize() -> void: _run.call_deferred()


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var out := args[0]
	var b: Node = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/bot.gd").new(9999., "")
	b.options.merge(b.bot.options(args.slice(1)), true)
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	root.add_child(b)
	await create_timer(5.).timeout
	var few: bool = b._match.alive.y + b._match.pool.y < 10
	_check("last enemies are marked only when few are left", b.hud.few == few)
	_check("castles stand on the compass", b.hud.marks.filter(func(m: Dictionary) -> bool: return m.has("castle") or m.has("keep")).size() == b.sim.castles().size())
	for kind: int in b.ORDERS.size(): # every order can be called, by names where groups have such a task
		if kind == 0: continue
		b._order(kind, 1, 0)
		_check("order %d: %s" % [kind, b.hud.order_text], not b.hud.order_text.contains("%"))
	b._order(2, 1, 0)
	await create_timer(.5).timeout
	if "close" in args: # behind the own man who is nearest to an enemy, looking his way
		var own: PackedVector3Array = b.sim.soldiers(0)
		var best := Vector4(0, 0, 0, INF)
		var man := Vector3.ZERO
		for p in own:
			var e: Vector4 = b.sim.nearest_enemy(p.x, p.z, 200.)
			if e.w > 0. and Vector2(e.x - p.x, e.z - p.z).length() < best.w:
				best = Vector4(e.x, e.y, e.z, Vector2(e.x - p.x, e.z - p.z).length())
				man = p
		var way := (Vector3(best.x, man.y, best.z) - man).normalized()
		var at := man - way * 14.
		b.sim.put_player(at.x, b.sim.floor(at.x, 999., at.z), at.z)
		b.player.yaw = atan2(way.x, way.z)
		await create_timer(1.).timeout
	if few: # look at the nearest one
		var to: Vector3 = b.hud.foes[0] - b.player.state.pos
		b.player.yaw = atan2(to.x, to.z)
		await create_timer(4.).timeout
	await _shot(out + "_view")
	var took := 0
	for i in 200:
		var from := Time.get_ticks_usec()
		b._hud()
		took += Time.get_ticks_usec() - from
		if i % 20 == 0: await process_frame
	print("  _hud() %.0f us" % (took / 200.))
	for part: Array in [["soldiers()", func() -> void: b.sim.soldiers(0); b.sim.soldiers(1)], ["beasts()", func() -> void: b.sim.beasts(.5)], ["a step of the marks", func() -> void: b.hud.signs._step(b.sim)], ["marks between steps", func() -> void: b.hud.signs.follow(b.sim, 9., 0.)], ["a turn of the view", func() -> void: b.hud.state.yaw += .01; b.hud._update_marks()]]:
		var times := []
		for i in 100:
			var from := Time.get_ticks_usec()
			part[1].call()
			times.append(Time.get_ticks_usec() - from)
		times.sort()
		print("  %s %d us" % [part[0], times[50]])
	if "cost" in args: await _cost(b)
	await _press(KEY_M)
	_check("M opens the large map", b.hud.chart.mode == 2)
	await create_timer(.5).timeout
	var bands: Array = b.sim.bands(0); var t := Time.get_ticks_usec()
	b.sim.bands(0); var found := Time.get_ticks_usec() - t; t = Time.get_ticks_usec(); b.hud.chart.bands.take(bands); b.hud.chart.bands.join(1.2, 1.)
	print("groups on the map: %d in %d outlines; found in %d us, joined in %d us" % [bands.size(), b.hud.chart.bands._lots.size(), found, Time.get_ticks_usec() - t])
	_check("many names are written short", b.hud.chart.bands._rows(["S3", "A1", "S1", "S2", "P4", "P5", "S9"]) == PackedStringArray(["S1-3 9", "A1", "P4 5"]))
	var all: PackedVector3Array = b.sim.soldiers(1)
	var known: PackedVector3Array = b.sim.spotted(1)
	t = Time.get_ticks_usec(); b.hud.chart.mist._plots = PackedByteArray(); b.hud.chart.mist.take(b.sim); var veil := Time.get_ticks_usec() - t
	t = Time.get_ticks_usec(); b.sim.spotted(1)
	print("fog of war: %d of %d enemies seen; veil %d us, enemies %d us" % [known.size(), all.size(), veil, Time.get_ticks_usec() - t])
	_check("the map knows only enemies whom our side sees", Array(known).all(func(p: Vector3) -> bool: return b.sim.sees(0, p.x, p.z)) and Array(b.hud.chart.foes).size() <= all.size())
	_check("our own place is clear", b.sim.sees(0, b.player.state.pos.x, b.player.state.pos.z))
	await _shot(out + "_map")
	Settings.map_fog = false
	await create_timer(.4).timeout
	_check("without fog all enemies are on the map", b.hud.chart.foes.size() >= b.sim.soldiers(1).size() * .9)
	await _shot(out + "_clear")
	Settings.map_fog = true
	await _press(KEY_M)
	_check("M brings the small map back", b.hud.chart.mode == 1 and b.hud.chart.visible)
	Settings.map_small = false; await create_timer(.2).timeout
	_check("the settings hide the small map", not b.hud.chart.visible)
	await _press(KEY_M)
	_check("M opens the large map also then", b.hud.chart.mode == 2 and b.hud.chart.visible)
	await _press(KEY_M)
	_check("and closes it", not b.hud.chart.visible)
	Settings.map_small = true; await create_timer(.2).timeout
	_check("the small map is back", b.hud.chart.mode == 1 and b.hud.chart.visible)
	var quiet: RefCounted = b.bot; b.bot = Walker.new(); await create_timer(2.).timeout
	var least := INF; var most := 0.; var real := 0.
	for i in 40: await process_frame; least = minf(least, b.hud.speed.pace); most = maxf(most, b.hud.speed.pace); real = b.player.state.vel.length() * 3.6
	_check("the dial shows the speed: %.1f to %.1f, really %.1f km/h" % [least, most, real], real > 5. and absf(least - real) < 3. and absf(most - real) < 3.)
	Settings.metres = false; await create_timer(.3).timeout; await _shot(out + "_kmh"); Settings.metres = true; await create_timer(.3).timeout
	await _shot(out + "_speed"); b.bot = quiet
	var told: Dictionary = b.hud.book.TOLD
	_check("every spell of the wheel is explained", Skills.ACTIVE.keys().all(func(i: int) -> bool: return i == Skills.WINGS or told.has(i)))
	if "wheel" in args: # unit=U12: the spell chooser with one spell pointed at
		Skills.ranks.fill(1)
		var book: Control = b.hud.book
		book._held = true; book._time = 1.; book.pick = 12
		await create_timer(.6, true, false, true).timeout
		await _shot(out + "_wheel")
		b.set_process(false) # waits longer than their usual length: the log must stay free of "triangulation failed"
		for i in 20:
			var late: Dictionary = b.hud.state.duplicate(true); late.waits.fill(1.03 + i * .02)
			for it: Dictionary in late.items: it.wait = 1.03 + i * .02
			b.hud.update(late); await process_frame
		await _shot(out + "_late"); b.set_process(true)
		book.close()
	Settings.map_foes = false; Settings.map_own = false; Settings.map_hero = false
	await create_timer(.4).timeout
	await _shot(out + "_nomen")
	Settings.map_foes = true; Settings.map_own = true; Settings.map_hero = true
	await _press(KEY_F1)
	await create_timer(.4).timeout
	_check("F1 opens the controls and pauses", paused and b.pause.visible and b.pause.page == "controls")
	await _shot(out + "_controls")
	b.pause._open_settings()
	await create_timer(.4).timeout
	await _shot(out + "_settings")
	await _press(KEY_ESCAPE)
	await _press(KEY_ESCAPE)
	_check("Escape twice returns to the battle", not paused and not b.pause.visible)
	print("hud: %s" % ("all checks passed" if bad == 0 else "%d checks FAILED" % bad))
	quit(bad)


## Whole frames with the marks above the soldiers and without, in turns.
func _cost(b: Node) -> void:
	var Cfg: GDScript = load("res://profile/settings.gd")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	paused = true # the same picture every time; the display is fed by hand
	var view := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var cpu := [[], []]
	var gpu := [[], []]
	for turn in 12:
		Cfg.marks = turn % 2 == 0
		for i in 60:
			var from := Time.get_ticks_usec()
			b.hud.crowd(b.sim, 0. if i % 2 else .5, b.TICK) # a step of the simulation every second frame
			var took := Time.get_ticks_usec() - from
			await process_frame
			if i > 10:
				cpu[turn % 2].append(took + RenderingServer.viewport_get_measured_render_time_cpu(view) * 1000.)
				gpu[turn % 2].append(RenderingServer.viewport_get_measured_render_time_gpu(view) * 1000.)
	for l: Array in cpu + gpu: l.sort()
	var mid := func(l: Array) -> float: return l[l.size() / 2]
	print("  %d men; marks on: script and drawing calls %.0f us, graphics card %.0f us; off: %.0f and %.0f" % [b._match.alive.x + b._match.alive.y, mid.call(cpu[0]), mid.call(gpu[0]), mid.call(cpu[1]), mid.call(gpu[1])])
	Cfg.marks = true
	paused = false


func _check(what: String, ok: bool) -> void:
	print("  %s %s" % ["ok    " if ok else "FAILED", what])
	if not ok: bad += 1


func _press(key: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = key
		e.keycode = key
		e.pressed = down
		Input.parse_input_event(e)
		await create_timer(.15).timeout


func _shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(file + ".png")


## Runs straight on.
class Walker extends RefCounted:
	func play(x: Node, dt: float) -> void:
		x.player.state = x.sim.player_state(x._acc / x.TICK); x.player.order(dt, Vector2(0, 1), 0, true)
