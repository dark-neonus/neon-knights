extends Node3D
## Units side by side in sunlight, as the crowd draws them (LOD=1 or 2 shows a coarser level): `res://tests/lineup.tscn -- <picture> <metres per unit> <id[/state or clip][@seconds][@yaw][@bow or tool],...;next row> [shader file for the left half of each pair]`
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var step := float(args[1]); var rows := args[2].split(";"); var libs := {}; var wide := 0
	var env := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.50, .58, .68); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(.72, .82, 1.0); e.ambient_light_energy = .75; e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.environment = e; add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-.85, .65, 0); sun.light_energy = 1.5; sun.light_color = Color(1, .95, .86); sun.shadow_enabled = true; sun.directional_shadow_max_distance = step * 14; add_child(sun)
	for r in rows.size():
		var ids := rows[r].split(","); wide = maxi(wide, ids.size())
		for i in ids.size():
			var p := ids[i].split("@"); var id := p[0].get_slice("/", 0); var state := int(p[0].get_slice("/", 1)) if "/" in p[0] else 0
			var race: String = {"H": "human", "E": "elf", "N": "necropolis"}[id[0]]
			if not libs.has(race): libs[race] = UnitLibrary.new(race)
			var lib: UnitLibrary = libs[race]; var states: Array = lib.meta.units[id].get("states", UnitLibrary.STATES.get(id, [])); if states.size() == 6: states = states + UnitLibrary.SUFFER
			var clip := p[0].get_slice("/", 1); var c: Dictionary = lib.meta.clips[clip if lib.meta.clips.has(clip) else states[state]]
			var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_custom_data = true; m.mesh = lib.mesh(id, int(OS.get_environment("LOD"))) if p.size() < 4 else lib.with_bow(int(OS.get_environment("LOD"))) if p[3] == "bow" else lib.with_tool(id, p[3], int(OS.get_environment("LOD"))); m.instance_count = 1; m.custom_aabb = AABB(Vector3.ONE * -20, Vector3.ONE * 40)
			var at := Vector3((i - (ids.size() - 1) / 2.0) * step, 0, -r * step * 1.1)
			m.set_instance_transform(0, Transform3D(Basis(Vector3.UP, deg_to_rad(float(p[2]) if p.size() > 2 else 25.0)), at)); m.set_instance_custom_data(0, Color(c.start + mini(int(float(p[1]) * 30) if p.size() > 1 else 5, c.frames - 1), 0, 0, 0))
			var n := MultiMeshInstance3D.new(); n.multimesh = m; n.material_override = lib.look(id); n.set_instance_shader_parameter("shine", Army.glow_of(id))
			if args.size() > 3 and i % 2 == 0: var old: ShaderMaterial = lib.look(id).duplicate(); old.shader = Shader.new(); old.shader.code = FileAccess.get_file_as_string(args[3]); n.material_override = old
			add_child(n)
	if OS.get_environment("NIGHT"): # moonlight
		e.background_color = Color(.02, .03, .06); e.ambient_light_energy = .10; sun.light_energy = .12; sun.light_color = Color(.55, .65, 1.0)
	var ground := MeshInstance3D.new(); var plane := PlaneMesh.new(); plane.size = Vector2.ONE * 400; ground.mesh = plane; var g := StandardMaterial3D.new(); g.albedo_color = Color(.24, .27, .17); g.roughness = 1; ground.material_override = g; add_child(ground)
	var cam := Camera3D.new(); cam.fov = 24; cam.far = 2000; add_child(cam)
	var size := get_viewport().get_visible_rect().size; var deep := rows.size() - 1; var far := maxf(wide * step / (size.x / size.y), (rows.size() * .62 + .45) * step) / 2 / tan(deg_to_rad(12.0)) * 1.04
	var mid := Vector3(0, float(OS.get_environment("EYE")) if OS.get_environment("EYE") else step * .42, -deep * step * .55); cam.look_at_from_position(mid + Vector3(0, float(OS.get_environment("UP")) if OS.get_environment("UP") else .32 if deep else .10, 1).normalized() * far, mid)
	for i in 12: await get_tree().process_frame
	await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png(args[0])
	for i in int(OS.get_environment("FACES")): # FACES=3: then the heads of the first three from close by, <picture>.<n>.png
		var head := Vector3((i - (wide - 1) / 2.0) * step, 1.72, 0); cam.fov = 17; cam.look_at_from_position(head + Vector3(0, float(OS.get_environment("LOW")) if OS.get_environment("LOW") else .05, 2.6), head)
		for k in 3: await get_tree().process_frame
		await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s.%d.png" % [args[0], i])
	get_tree().quit()
