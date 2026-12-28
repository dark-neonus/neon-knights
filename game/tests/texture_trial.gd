extends Node3D
## A kind of soldier of each people as it is and with the trial maps of kit/unit_maps.py, each alone from the front:
## `res://tests/texture_trial.tscn -- <folder with the trial files> <out folder> [unit id]`. Writes <race><column>-full/-close.png.
const RACES := ["human", "elf", "necropolis"]
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var from := args[0]; var unit := args[2] if args.size() > 2 else "U05"
	var env := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.50, .58, .68); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(.72, .82, 1.0); e.ambient_light_energy = .75; e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.environment = e; add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-.75, .6, 0); sun.light_energy = 1.5; sun.light_color = Color(1, .95, .86); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 30; add_child(sun) # the sun of lineup.gd
	var ground := MeshInstance3D.new(); var plane := PlaneMesh.new(); plane.size = Vector2.ONE * 100; ground.mesh = plane; var g := StandardMaterial3D.new(); g.albedo_color = Color(.24, .27, .17); g.roughness = 1; ground.material_override = g; add_child(ground)
	var cam := Camera3D.new(); add_child(cam)
	for race: String in RACES:
		var lib := UnitLibrary.new(race); var id := "%s-%s" % [lib.letter, unit]
		var doc := GLTFDocument.new(); var state := GLTFState.new(); doc.append_from_file("%s/%s.glb" % [from, id], state); var scene := doc.generate_scene(state)
		var src := scene.find_child("LOD0", true, false); var trial := UnitLibrary.skinned(src.mesh if src is MeshInstance3D else src.mesh.get_mesh()); scene.free()
		var clip: Dictionary = lib.meta.clips[lib.meta.units[id].states[0]]
		for c: String in ["idle", "stand"]:
			if lib.meta.clips.has(c): clip = lib.meta.clips[c]; break
		for v: String in ["now", "A", "B", "C"]:
			var mat: ShaderMaterial = lib.look(id)
			if v != "now":
				mat = mat.duplicate(); var img := Image.load_from_file("%s/%s-%s.png" % [from, id, v]); img.generate_mipmaps()
				mat.set_shader_parameter("maps", ImageTexture.create_from_image(img)); mat.set_shader_parameter("mapped", true)
			var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_custom_data = true; m.mesh = lib.mesh(id, 0) if v == "now" else trial; m.instance_count = 1
			m.set_instance_transform(0, Transform3D(Basis(Vector3.UP, deg_to_rad(12.0)), Vector3.ZERO)); m.set_instance_custom_data(0, Color(clip.start, 0, 0, 0))
			var n := MultiMeshInstance3D.new(); n.multimesh = m; n.material_override = mat; add_child(n)
			for shot: Array in [["full", 1.22, 7.0, 21.5], ["close", 1.56, 4.0, 14.0]]: # name, height looked at, distance, angle of view
				cam.fov = shot[3]; cam.look_at_from_position(Vector3(0, shot[1] + .25, shot[2]), Vector3(0, shot[1], 0))
				for k in 4: await get_tree().process_frame
				await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s/%s-%s-%s.png" % [args[1], lib.letter, v, shot[0]])
			n.queue_free(); await get_tree().process_frame
	get_tree().quit()
