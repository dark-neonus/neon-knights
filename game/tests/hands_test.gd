extends Node3D
## Photographs the first-person arms of every race and unit: `res://tests/hands_test.tscn -- <folder> [race,...] [fire]`. One sheet per race: units down, poses across; with `fire` only the throw, step by step.
const CASES := ["idle", "wind", "hit", "block"]
const SIZE := Vector2i(640, 360)

func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var folder := args[0]
	var races: Array = Array(args[1].split(",")) if args.size() > 1 else UnitLibrary.RACES.keys()
	get_window().size = SIZE
	var cam := Camera3D.new(); cam.fov = 75.0; cam.near = .05; cam.position.y = 1.7; add_child(cam)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-40, 35, 0); sun.light_color = Color(1, .92, .8); sun.light_energy = 1.5; add_child(sun)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.38, .45, .42)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.65, .75, .9); e.ambient_light_energy = .5; we.environment = e; add_child(we)
	for race: String in races:
		var sheet := Image.create_empty(SIZE.x * CASES.size(), SIZE.y * Hands.GEAR.size(), false, Image.FORMAT_RGB8)
		var row := 0
		if args.size() > 2: await _throw(race, cam, folder); continue
		for k: int in Hands.GEAR:
			for i in CASES.size():
				var h := Hands.new(); h.race = race; h.item = [0, k / 10 - 1][int(k > 20)]; cam.add_child(h); h.equip(k if k < 21 else 11 if k % 10 == 1 else 14)
				if CASES[i] == "wind": h.charge = .9
				if CASES[i] == "hit": h.release()
				for n in (8 if CASES[i] == "hit" else 60): h.update(1.0 / 60, 0.0, false, CASES[i] == "block")
				await get_tree().process_frame; await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
				var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); im.resize(SIZE.x, SIZE.y)
				sheet.blit_rect(im, Rect2i(Vector2i.ZERO, SIZE), Vector2i(i * SIZE.x, row * SIZE.y)); h.queue_free()
			row += 1
		sheet.save_png("%s/hands_%s.png" % [folder, race])
	get_tree().quit()

func _throw(race: String, cam: Camera3D, folder: String) -> void:
	var sheet := Image.create_empty(SIZE.x * 3, SIZE.y * 2, false, Image.FORMAT_RGB8)
	get_window().size = SIZE * 2
	for i in 6:
		var h := Hands.new(); h.race = race; h.item = 3; cam.add_child(h); h.equip(11); h.charge = [0., .35, .7, 1., 1., 1.][i]
		for n in 80: h.update(1.0 / 60, 0.0, false, false)
		if i > 3: h.release(); h.charge = 0.0
		for n in (0 if i < 4 else 7 if i == 4 else 14): h.update(1.0 / 60, 0.0, false, false)
		await get_tree().process_frame; await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); im.resize(SIZE.x * 2, SIZE.y * 2)
		sheet.blit_rect(im, Rect2i(SIZE - Vector2i(80, 0), SIZE), Vector2i(i % 3 * SIZE.x, i / 3 * SIZE.y)); h.queue_free()
	sheet.save_png("%s/throw_%s.png" % [folder, race])
