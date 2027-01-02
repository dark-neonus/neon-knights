extends Node
## Feeds a scene that runs alone with made-up data. Options after "--":
##   shot=<file.png>  save a picture and quit    at=<seconds>   when (default 1.2)
##   sky=dark|bright|<image>  backdrop           state=<name>   scene state, see below
##   cost  print the frame time with and without the display, then quit

var opt := {}
var time := 0.
var next := 0.
var host: Control
var s := {}


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	host = get_parent()
	for a in OS.get_cmdline_user_args():
		var p := a.split("=")
		opt[p[0]] = p[1] if p.size() > 1 else ""
	if host.name != &"Menu": _backdrop()
	var mode: String = opt.get("state", "")
	var race: String = opt.get("race", "human")
	match host.name:
		&"Hud":
			_hud_state(mode)
			host.announce("Flag B captured" if mode != "low" else "Enemy is close to victory", 0 if mode != "low" else 1)
			for k in [["Swordsman", "Archer", 1], ["Grave Knight", "Spearman", 1], ["Knight", "Bone Spearman", 0], ["You", "Swordsman", 0]]:
				host.feed(k[0], k[1], k[2])
		&"Respawn":
			var units := {}
			for k in 18: if k != 12 and k != 16: units[k] = {"id": UnitGroups.id(k), "name": preload("res://ui/pages/menu.gd").UNITS[race][k]}
			host.open(units,
				[{"name": "Base", "owner": 0, "at": Vector2(90, 300)}, {"name": "Flag A", "owner": 0, "at": Vector2(100, 310)}, {"name": "Flag B", "owner": -1, "at": Vector2(256, 200)}, {"name": "Flag C", "owner": 1, "at": Vector2(400, 300)}], 5., race, {"world": 512., "fell": Vector2(260, 260)})
			host.chosen.connect(func(u: String, p: int) -> void: print("chosen ", u, " ", p))
		&"Results":
			host.open({"won": mode != "lost", "reason": "The enemy has no reinforcements left", "score": Vector2(500, 372), "kills": 23, "deaths": 4, "time": 754., "race": race})
		&"Pause":
			host.open(race)
			if mode == "settings": host._open_settings()
		&"Menu":
			host.demo(mode, race)
			host.start.connect(func(o: Dictionary) -> void: print("chosen ", o))
	if opt.has("cost"): _cost()


func _items() -> Array:
	return [{"name": "Sword", "ammo": -1, "active": false}, {"name": "Bow", "ammo": 24, "active": true}, {"name": "Crossbow", "ammo": 0, "active": false},
		{"name": "Hammer", "ammo": -1, "active": false}, {"name": "Fireball", "ammo": 3, "active": false}]


func _hud_state(mode: String) -> void:
	s = {"hp": 74., "hp_max": 100., "charge": .7, "unit": "Archer", "items": _items(),
		"score": Vector2(312, 268), "limit": 500, "pool": Vector2i(640, 588), "alive": Vector2i(243, 217), "time": 754.,
		"flags": [{"name": "A", "owner": 0, "progress": 1., "pos": Vector2(-120, 60), "contested": false},
			{"name": "B", "owner": 0, "progress": .55, "pos": Vector2(20, 90), "contested": true},
			{"name": "C", "owner": -1, "progress": -.4, "pos": Vector2(110, 140), "contested": false},
			{"name": "D", "owner": 1, "progress": -1., "pos": Vector2(60, -160), "contested": false}],
		"yaw": .25, "pos": Vector2(0, -20), "mode": 1, "left": -1., "beast": .6 if mode == "beast" else 0., "blocking": false, "race": opt.get("race", "human")}
	s.at = Vector3.ZERO
	if mode == "few": s.merge({"alive": Vector2i(120, 5), "pool": Vector2i(80, 0)}, true)
	for f: Dictionary in s.flags: f.pos += Vector2(256, 256)
	s.pos += Vector2(256, 256)
	var h := PackedFloat32Array()
	for z in 129:
		for x in 129: h.append(14. * sin(x * .06) * cos(z * .05) + 5.)
	host.learn({"race": s.race, "heights": h, "size": 512., "pieces": [], "bases": [Vector3(256, 0, 40), Vector3(256, 0, 470)],
		"castles": [{"centre": Vector3(250, 0, 60), "team": 0, "race": 0}, {"centre": Vector3(290, 0, 460), "team": 1, "race": 2}]})
	var men := [PackedVector3Array(), PackedVector3Array()]
	seed(3)
	for i in 240: men[0].append(Vector3(randf_range(120, 400), 0, randf_range(120, 260)))
	for i in 5: men[1].append(Vector3(randf_range(150, 400), 0, randf_range(180, 450)))
	host.survey(men[0], men[1])
	if mode == "low": s.merge({"hp": 14., "hp_max": 180., "charge": 0., "unit": "Knight", "blocking": true,
		"score": Vector2(441, 487), "pool": Vector2i(0, 36), "alive": Vector2i(61, 118),
		"items": [{"name": "Sword", "ammo": -1, "active": true}, {"name": "Healing pack", "ammo": 0, "active": false}]}, true)


func _process(delta: float) -> void:
	time += delta
	if not s.is_empty():
		if not opt.has("shot"):
			s.yaw = wrapf(s.yaw + delta * .3, -PI, PI)
			s.time += delta
			s.charge = fmod(time, 1.6) / 1.6
			s.hp = 100. - fmod(time * 9., 100.)
		if time > next:
			next = time + (.6 if opt.has("shot") else .8)
			host.hit(int(time / .8) % 2 == 0)
			host.hurt(-1.9 if opt.has("shot") else randf_range(-PI, PI))
			if not opt.has("shot"): host.feed("Swordsman", "Archer", randi() % 2)
		if s.has("at"): s.at.x += delta * float(opt.get("speed", "12")) / 3.6
		host.update(s)
	if opt.has("shot") and time > float(opt.get("at", "1.2")):
		var file: String = opt.shot
		opt.erase("shot")
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(file)
		get_tree().quit()


func _backdrop() -> void:
	var kind: String = opt.get("sky", "bright")
	var layer := CanvasLayer.new()
	layer.layer = -10
	add_child(layer)
	var pic := TextureRect.new()
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	pic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(pic)
	if kind.is_absolute_path():
		pic.texture = ImageTexture.create_from_image(Image.load_from_file(kind))
		return
	var g := Gradient.new()
	g.offsets = [0., .42, .43, 1.]
	g.colors = [Color("bcd7ea"), Color("bcd7ea"), Color("c4d690"), Color("a9bf72")] if kind == "bright" else [Color("0b1020"), Color("2b2f45"), Color("1c2418"), Color("0e130c")]
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill_to = Vector2(0, 1)
	pic.texture = t


## Compares whole frames, so it holds script, drawing and graphics card time together.
func _cost() -> void:
	Engine.max_fps = 0
	await get_tree().create_timer(1.).timeout
	var sums := [0., 0.]
	var update_us := 0
	var gpu := [0., 0.]
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	for turn in 6:
		var on := turn % 2
		host.visible = on == 1
		for i in 20: await get_tree().process_frame
		var from := Time.get_ticks_usec()
		for i in 500: await get_tree().process_frame
		sums[on] += (Time.get_ticks_usec() - from) / 500. / 3.
		gpu[on] = RenderingServer.viewport_get_measured_render_time_gpu(view)
	for i in 2000:
		s.yaw += .002
		var from := Time.get_ticks_usec()
		host.update(s)
		update_us += Time.get_ticks_usec() - from
	print("frame %.0f us without, %.0f us with the display; update() %.1f us; graphics card %.2f and %.2f ms" % [sums[0], sums[1], update_us / 2000., gpu[0], gpu[1]])
	get_tree().quit()
