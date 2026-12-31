extends SceneTree
## The same moment with the focus off and on, side by side:
##   scripts/turn.sh tools/godot/godot --path game --resolution 1280x720 -s tests/focus_shot.gd -- <folder> map=L01 army=200
func _initialize() -> void: _run.call_deferred()

func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var b: Node = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/bot.gd").new(9999., "")
	b.options.merge(b.bot.options(args.slice(1)), true)
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	root.add_child(b)
	await create_timer(4.).timeout
	Settings.focus = true; Settings.shake = 0.0
	var p: Vector3 = b.player.state.pos
	var home: Vector4 = b.sim.nearest_enemy(p.x, p.z, 900.)
	var way := Vector2(home.x - p.x, home.z - p.z).normalized()
	b.player.yaw = atan2(way.x, way.y); b.player.pitch = -.04
	var from := Vector2(p.x, p.z) + way * 25. # ahead of his own lines
	b.sim.put_player(from.x, b.sim.floor(from.x, 999., from.y), from.y)
	await create_timer(1.).timeout
	await _pair(b, args[0] + "/focus_far")
	p = b.player.state.pos
	for side: float in [-1.3, 1.6]:
		b.sim.spawn(1, 0, 1, Vector2(p.x, p.z) + way * 5. + way.orthogonal() * side, .1)
	await create_timer(.7).timeout
	await _pair(b, args[0] + "/focus_near")
	quit()

func _pair(b: Node, name: String) -> void:
	paused = true
	for i in 20: b.focus.look(b.sim, b.player.cam, true); b.focus.draw(.1, b.player.cam, b.world._pass)
	var on: Vector4 = b.world._pass.focus
	print(name, " focus ", on)
	var sheet := Image.create_empty(1280, 360, false, Image.FORMAT_RGB8)
	for k in 2:
		b.world._pass.focus = on if k else Vector4.ZERO
		for i in 3: await process_frame
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image(); im.convert(Image.FORMAT_RGB8)
		if k: im.save_png(name + "_on.png")
		im.resize(640, 360); sheet.blit_rect(im, Rect2i(0, 0, 640, 360), Vector2i(640 * k, 0))
	sheet.save_png(name + "_pair.png")
	paused = false
