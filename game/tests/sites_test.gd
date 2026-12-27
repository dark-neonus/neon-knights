extends SceneTree
## Pictures of the places worth a small party, the map with their icons, and the setup page of a castle battle:
##   scripts/turn.sh tools/godot/godot --path game --resolution 1600x900 -s tests/sites_test.gd -- <folder> [map=L01 weather=W02]


func _initialize() -> void: _run.call_deferred()


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args(); var out := args[0]
	var b: Node = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/bot.gd").new(9999., "")
	b.options.merge({"map": "L01", "weather": "W02", "army": 200, "race": "human", "enemy_race": "necropolis", "heroes": [true, true]}, true)
	b.options.merge(b.bot.options(args.slice(1)), true)
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	root.add_child(b)
	await create_timer(4.).timeout
	var cam := Camera3D.new(); root.add_child(cam); cam.fov = 60; cam.far = 3000
	var seen := {}
	for p: Dictionary in b.sim.sites():
		if seen.has(p.kind): continue
		seen[p.kind] = true
		var away := Vector3(5, 0, 11)
		cam.global_position = p.pos + away + Vector3(0, 4.5, 0); cam.look_at(p.pos + Vector3(0, 1.6, 0)); cam.make_current()
		await create_timer(.8).timeout
		await _shot("%s/site%d" % [out, p.kind])
	b.player.cam.make_current()
	var home: Vector3 = b.sim.places().bases[0]; var near: Array = b.sim.sites().filter(func(q: Dictionary) -> bool: return q.kind == 3)
	near.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return home.distance_to(p.pos) < home.distance_to(q.pos))
	for p: Dictionary in near:
		b.sim.put_player(p.pos.x, p.pos.y, p.pos.z)
		await create_timer(5.).timeout
		print("relic fetched: ", b.sim.sites().filter(func(q: Dictionary) -> bool: return q.kind == 3 and q.owner == 0).size())
		await _shot(out + "/fetched")
		break
	b.hud.chart.place(2, b.hud.size)
	await create_timer(.5).timeout
	await _shot(out + "/map")
	b.queue_free()
	load("res://ui/pages/setup/muster.gd").path = "user://setup_test.cfg" # never the player's own choice
	var menu: Node = load("res://ui/pages/menu.tscn").instantiate(); root.add_child(menu); await create_timer(.5).timeout
	menu.options.merge({"mode": "M04", "map": "L03D", "lives": 1000}, true); menu._open("setup"); await create_timer(1.5).timeout
	await _shot(out + "/setup")
	quit()


func _shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(file + ".png")
