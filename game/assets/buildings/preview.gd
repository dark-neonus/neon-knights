extends Node3D
## Castle preview. Keys: 1-3 layout, H N E race, click = next state of a piece (the last step shatters it), R reset, WASD + mouse drag + wheel to fly.
## For pictures: godot --path game res://assets/buildings/preview.tscn -- shot=/tmp/a.png race=N layout=border eye=60,40,80 at=0,5,0 [break=3,4 wait=0.6] or sheet=H-B01,H-B02 [states=1]
const LAYOUTS := ["border", "capital"]
var castle: CastleView
var cam := Camera3D.new()
var opts := {layout = "border", race = "H", eye = "62,46,78", at = "0,4,0", fov = "55", wait = "0.5"}
var env := Environment.new()

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			opts[a.get_slice("=", 0)] = a.get_slice("=", 1)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, float(opts.get("sun", "-35")), 0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 220
	sun.light_energy = 1.25
	sun.light_color = Color(1, 0.95, 0.86)
	add_child(sun)
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.66, 0.74, 0.88)
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.fog_enabled = true
	env.fog_density = 0.0012
	env.fog_light_color = Color(0.7, 0.78, 0.88)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(900, 900)
	ground.mesh.material = StandardMaterial3D.new()
	ground.mesh.material.albedo_color = {"N": Color(0.27, 0.27, 0.24)}.get(opts.race, Color(0.37, 0.47, 0.24))
	add_child(ground)
	add_child(cam)
	cam.far = 900
	cam.fov = float(opts.fov)
	cam.position = _vec(opts.eye)
	cam.look_at(_vec(opts.at))
	reset()
	if opts.has("shot"):
		_shoot()

func _vec(s: String) -> Vector3:
	var p := s.split_floats(",")
	return Vector3(p[0], p[1], p[2])

func reset() -> void:
	if castle:
		castle.free()
	castle = CastleView.new()
	if opts.race == "N":
		castle.team = Color(0.42, 0.12, 0.62)
	elif opts.race == "E":
		castle.team = Color(0.10, 0.50, 0.22)
	add_child(castle)
	if not opts.has("sheet"):
		castle.load_layout("res://assets/buildings/layouts/%s.json" % opts.layout, opts.race)
		return
	# sheet=ID,ID,...: pieces in a row; states=1 adds damaged and rubble rows
	var x := 0.0
	for id: String in opts.sheet.split(","):
		var s: Array = CastleView.meta()[id].size
		var half: float = float(opts.get("gap", "1.5")) + s[0] / 2.0
		x += half
		for k in (3 if opts.has("states") else 1):
			castle.set_state(castle.add_piece(id, Vector3(x, 0, k * float(opts.get("row", "12"))), float(opts.get("yaw", "0"))), ["intact", "damaged", "rubble"][k])
		x += half
	castle.position.x = -x / 2.0

func _shoot() -> void:
	for i in 5:
		await get_tree().process_frame
	if opts.has("damage"):
		for i in opts.damage.split(","):
			castle.set_state(int(i), "damaged")
	if opts.has("break"):
		for i in opts["break"].split(","):
			castle.shatter(int(i), castle.pieces[int(i)].node.global_position + castle.pieces[int(i)].node.basis * Vector3(0, 1.5, 7), 11.0)
	await get_tree().create_timer(float(opts.wait)).timeout
	print("pieces ", castle.pieces.size(), " draw calls ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(opts.shot)
	get_tree().quit()

func _process(dt: float) -> void:
	var d := Vector3(Input.get_axis("ui_left", "ui_right"), 0, Input.get_axis("ui_up", "ui_down"))
	for k in [[KEY_A, Vector3.LEFT], [KEY_D, Vector3.RIGHT], [KEY_W, Vector3.FORWARD], [KEY_S, Vector3.BACK]]:
		if Input.is_key_pressed(k[0]):
			d += k[1]
	cam.position += cam.basis * d * dt * 25.0

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
		cam.rotation.y -= e.relative.x * 0.004
		cam.rotation.x = clampf(cam.rotation.x - e.relative.y * 0.004, -1.5, 1.5)
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		_hit(cam.project_ray_origin(e.position), cam.project_ray_normal(e.position))
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_H, KEY_N, KEY_E:
				opts.race = OS.get_keycode_string(e.keycode)
				reset()
			KEY_1, KEY_2:
				opts.layout = LAYOUTS[e.keycode - KEY_1]
				reset()
			KEY_R:
				reset()

func _hit(from: Vector3, dir: Vector3) -> void:
	var best := -1
	var near := 1e9
	for i in castle.pieces.size():
		var n: Node3D = castle.pieces[i].node
		var s: Array = CastleView.meta()[castle.pieces[i].id].size
		var inv := n.global_transform.affine_inverse()
		var p = AABB(Vector3(-s[0] / 2, 0, -s[2] / 2), Vector3(s[0], s[1], s[2])).intersects_ray(inv * from, inv.basis * dir)
		if p != null and castle.pieces[i].state != "rubble" and (n.global_transform * p).distance_to(from) < near:
			near = (n.global_transform * p).distance_to(from)
			best = i
	if best >= 0:
		if castle.pieces[best].state == "intact":
			castle.set_state(best, "damaged")
		else:
			castle.shatter(best, from.lerp(castle.pieces[best].node.global_position, 0.7) * Vector3(1, 0, 1) + Vector3(0, 1.5, 0))
