extends SceneTree
## A watchtower: pictures from afar, from its foot, from the top; up and down by one key, off on wings, and its fall.
##   scripts/turn.sh tools/godot/godot --path game --resolution 1600x900 -s tests/tower_test.gd -- <folder> [map=L01 weather=W02 race=human]
var b: Node
var bad := 0


func _initialize() -> void: _run.call_deferred()


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args(); var out := args[0]
	b = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/bot.gd").new(9999., "")
	b.options.merge({"map": "L01", "weather": "W02", "army": 200, "race": "human", "enemy_race": "necropolis", "unit": "U12", "heroes": [true, true]}, true)
	b.options.merge(b.bot.options(args.slice(1)), true)
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	root.add_child(b)
	await create_timer(4.).timeout
	var all: Array = b.sim.sites().filter(func(q: Dictionary) -> bool: return q.kind == 2)
	print("TOWER places: ", all.size(), " drawn: ", b.sim.wild(true).strength.size())
	if all.is_empty() or all.size() != b.sim.wild(true).strength.size(): bad += 1; print("TOWER not every tower is a place")
	var home: Vector3 = b.sim.places().bases[0]
	all.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return home.distance_to(p.pos) < home.distance_to(q.pos))
	var at: Vector3 = all[0].pos
	var cam := Camera3D.new(); root.add_child(cam); cam.fov = 60; cam.far = 3000; cam.make_current()
	for v: Array in [["far", Vector3(70, 22, 80), 26.], ["foot", Vector3(9, 2.2, 14), 9.], ["head", Vector3(9, 50, 11), 46.]]:
		cam.global_position = at + v[1]; cam.look_at(at + Vector3(0, v[2], 0)); await create_timer(.8).timeout; await _shot(out + "/tower_" + v[0])
	b.player.cam.make_current()
	b.sim.put_player(at.x + 4.6, at.y, at.z); await create_timer(.5).timeout
	var s: Dictionary = b.sim.player_state(1); if s.at_hand != 12: bad += 1; print("TOWER cannot be climbed: ", s.at_hand)
	await _press(16); await create_timer(1.8).timeout
	s = b.sim.player_state(1); print("TOWER up at ", s.pos.y - at.y, " at hand ", s.at_hand)
	if not s.tower or s.at_hand != 13: bad += 1; print("TOWER not on top")
	await _shot(out + "/tower_top")
	b.player.pitch = -.5; await create_timer(.4).timeout; await _shot(out + "/tower_down")
	await _press(16); await create_timer(1.8).timeout
	s = b.sim.player_state(1); if s.tower or s.pos.y - at.y > 3.: bad += 1; print("TOWER not down: ", s.pos - at)
	await _press(16); await create_timer(1.8).timeout
	b.sim.cast(Skills.order(Skills.WINGS) + 1); await create_timer(.6).timeout
	if b.sim.player_state(1).tower or b.sim.magic_state()[4] <= 0.: bad += 1; print("TOWER no flight from the top")
	await _shot(out + "/tower_fly")
	# The eyes behind a flyer keep out of the rock of a cave.
	var cave: PackedFloat32Array = b.world.wild.caves[0]; b.sim.put_player(cave[0], cave[6] + .5, cave[1])
	for k in 4:
		b.player.pitch = -.1; b.player.yaw = k * PI / 2; await create_timer(.3).timeout
		var eye: Vector3 = b.player.cam.position; print("TOWER eyes in the cave, %.1f m behind him" % eye.distance_to(b.sim.player_state(1).pos))
		if k < 2: await _shot(out + "/tower_cave%d" % k)
	b.hud.chart.place(2, b.hud.size); await create_timer(.5).timeout; await _shot(out + "/tower_map")
	# Taken by either side: its fires burn in the colour of that people.
	b.hud.chart.place(0, b.hud.size); b.hud.visible = false; cam.make_current()
	var fires: Dictionary = b.sites._all[b.sim.sites().find_custom(func(q: Dictionary) -> bool: return q.pos == at)].fires
	b.set_process(false); b.set_physics_process(false)
	for side in 2:
		b.sites._kindle(fires, side)
		for v: Array in [["head", Vector3(5, 48, 7.5), 46.6], ["foot", Vector3(6, 2.2, 9), 5.], ["far", Vector3(70, 22, 80), 26.]]:
			cam.global_position = at + v[1]; cam.look_at(at + Vector3(0, v[2], 0)); await create_timer(.5).timeout; await _shot("%s/lit_%s%d" % [out, v[0], side])
	print("TOWER ", "ok" if bad == 0 else "%d BAD" % bad)
	b.queue_free(); await create_timer(.3).timeout
	quit(bad)


func _press(keys: int) -> void:
	b.bot.keys = keys; await create_timer(.08).timeout; b.bot.keys = 0


func _shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(file + ".png")
