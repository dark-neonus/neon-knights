extends Node3D
## Stage 1 check. Usage: godot --path game res://bench/scale_test.tscn -- [soldiers] [shot_dir]
const SIZE := 2048.0
const CELL := 4.0
const CHUNK := 32
const TICK := 1.0 / 30.0
var sim := BattleSim.new()
var army: Array[MultiMesh] = [] # kind * 3 + lod
var arrows := MultiMesh.new()
var cam := Camera3D.new()
var acc := 0.0
var clock := 0.0
var views := ["crowd", "overview", "far"]
var view := 0
var frames: PackedFloat32Array = []
var build_us := 0.0
var soldiers := 1000
var shots := ""
var mid := Vector2(1160, 1024)
var warm := 8.0
var last := 0

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: soldiers = int(args[0])
	if args.size() > 1: shots = args[1]
	var a := mid - Vector2(65, 0); var b := mid + Vector2(65, 0)
	sim.setup(SIZE, 7, a, b)
	sim.set_reinforce(true)
	var mix := [.30, .20, .18, .08, .14, .06, .04]
	for kind in mix.size():
		for team in 2:
			sim.spawn(team, kind, roundi(soldiers * mix[kind] / 2.0), a if team == 0 else b, 45.0)
	_sky(); _terrain(); _trees(); _army()
	cam.far = 3000; cam.fov = 80
	add_child(cam)
	print("GPU: ", RenderingServer.get_video_adapter_name(), " window: ", get_window().size)

func _sky() -> void:
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new(); e.sky.sky_material = ProceduralSkyMaterial.new()
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.ssao_enabled = true
	e.fog_enabled = true; e.fog_density = .0004; e.fog_light_color = Color(.6, .72, .85)
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 35, 0); sun.light_energy = 1.3
	sun.shadow_enabled = true; sun.directional_shadow_max_distance = 150
	add_child(sun)

func _terrain() -> void:
	var h := sim.heights()
	var n := int(SIZE / CELL); var w := n + 1
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/terrain.gdshader")
	var idx := PackedInt32Array()
	for z in CHUNK:
		for x in CHUNK:
			var i := z * (CHUNK + 1) + x
			idx.append_array([i, i + 1, i + CHUNK + 1, i + 1, i + CHUNK + 2, i + CHUNK + 1])
	for cz in n / CHUNK:
		for cx in n / CHUNK:
			var v := PackedVector3Array(); var nr := PackedVector3Array()
			for z in CHUNK + 1:
				for x in CHUNK + 1:
					var gx: int = cx * CHUNK + x; var gz: int = cz * CHUNK + z
					v.append(Vector3(x * CELL, h[gz * w + gx], z * CELL))
					var l := h[gz * w + maxi(gx - 1, 0)]; var r := h[gz * w + mini(gx + 1, n)]
					var u := h[maxi(gz - 1, 0) * w + gx]; var d := h[mini(gz + 1, n) * w + gx]
					nr.append(Vector3(l - r, 2 * CELL, u - d).normalized())
			var arr := []; arr.resize(Mesh.ARRAY_MAX)
			arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_INDEX] = idx
			var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = mat
			mi.position = Vector3(cx, 0, cz) * CHUNK * CELL
			add_child(mi)
	var water := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(SIZE, SIZE)
	var wm := StandardMaterial3D.new(); wm.albedo_color = Color(.1, .3, .42, .8); wm.roughness = .1
	wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pm.material = wm; water.mesh = pm; water.position = Vector3(SIZE / 2, 0, SIZE / 2)
	add_child(water)

func _tree_mesh(detail: int) -> ArrayMesh:
	var m := ArrayMesh.new()
	for part in 3:
		var c := CylinderMesh.new()
		c.radial_segments = detail; c.rings = 0
		c.top_radius = [.18, .3, 0.0][part]; c.bottom_radius = [.28, 2.2, 1.6][part]; c.height = [2.5, 3.5, 3.2][part]
		var a := c.get_mesh_arrays(); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		for i in v.size(): v[i].y += [1.2, 3.6, 6.0][part]
		a[Mesh.ARRAY_VERTEX] = v
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var mat := StandardMaterial3D.new(); mat.albedo_color = [Color(.25, .16, .09), Color(.1, .22, .07), Color(.13, .27, .08)][part]
		m.surface_set_material(part, mat)
	return m

func _trees() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	var noise := FastNoiseLite.new(); noise.frequency = .006
	var near := _tree_mesh(12); var far := _tree_mesh(5)
	var total := 0
	for cz in 16:
		for cx in 16:
			var at := Vector3(cx, 0, cz) * 128.0
			var x: Array[Transform3D] = []
			for i in 110:
				var p := Vector2(at.x + rng.randf() * 128, at.z + rng.randf() * 128)
				var y := sim.height(p.x, p.y)
				if y < 2.5 or sim.blocked(p.x, p.y) or noise.get_noise_2dv(p) < -.05 or p.distance_to(mid) < 110: continue
				var s := rng.randf_range(.8, 1.7)
				x.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s, s)), Vector3(p.x - at.x, y, p.y - at.z)))
			total += x.size()
			if x.is_empty(): continue
			for lod in 2:
				var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.mesh = near if lod == 0 else far; mm.instance_count = x.size()
				for i in x.size(): mm.set_instance_transform(i, x[i])
				var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.position = at
				if lod == 0: n.visibility_range_end = 260
				else:
					n.visibility_range_begin = 260
					n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(n)
	print("trees: ", total)

func _army() -> void:
	# Units without a model yet borrow a similar one.
	var use := ["H-U01", "H-U02", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05"]
	var lib := UnitLibrary.new()
	for slot in 22: # both teams
		var kind := slot % 11
		var id: String = use[mini(kind, use.size() - 1)]
		lib.set_clips(sim, slot / 11, kind, id)
		for lod in 3:
			var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
			mm.mesh = lib.mesh(id, lod)
			mm.instance_count = 1300 if kind < 7 else 0
			army.append(mm)
			_instance(mm, lib.material, lod < 2)
	arrows.transform_format = MultiMesh.TRANSFORM_3D
	var b := BoxMesh.new(); b.size = Vector3(.03, .03, .8); arrows.mesh = b; arrows.instance_count = 1000
	_instance(arrows, null, false)

func _instance(mm: MultiMesh, mat: Material, shadow: bool) -> void:
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.material_override = mat
	n.custom_aabb = AABB(Vector3.ZERO, Vector3(SIZE, 300, SIZE))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)

func _process(dt: float) -> void:
	clock += dt
	var now := Time.get_ticks_usec()
	if warm <= 0 and clock > 1.0: frames.append((now - last) / 1000.0)
	last = now
	acc = minf(acc + dt, TICK * 4)
	while acc >= TICK:
		acc -= TICK
		sim.step()
	_camera()
	var t := Time.get_ticks_usec()
	sim.build(cam.global_position, -cam.global_basis.z, deg_to_rad(62), acc / TICK)
	var shown := 0
	for i in army.size():
		if army[i].instance_count > 0: shown += sim.upload(i / 33, i / 3 % 11, i % 3, army[i])
	sim.upload_arrows(arrows)
	build_us = lerpf(build_us, Time.get_ticks_usec() - t, .05)
	if warm > 0:
		warm -= dt
		if warm <= 0:
			sim.take_tick_stats(); clock = 0
	elif clock > 16.0:
		_report(shown)

func _camera() -> void:
	var g := sim.height(mid.x, mid.y)
	match views[view]:
		"crowd":
			var p := mid + Vector2(cos(clock * .15), sin(clock * .15)) * 12.0
			cam.position = Vector3(p.x, sim.height(p.x, p.y) + 1.7, p.y)
			cam.look_at(Vector3(mid.x, g + 1.5, mid.y))
		"overview":
			cam.position = Vector3(mid.x - 20, g + 28, mid.y + 85); cam.look_at(Vector3(mid.x, g, mid.y))
		"far":
			cam.position = Vector3(mid.x - 250, g + 110, mid.y + 420); cam.look_at(Vector3(mid.x, g, mid.y))

func _report(shown: int) -> void:
	var s := frames.duplicate(); s.sort()
	var sum := 0.0
	for v in s: sum += v
	var worst := s.slice(int(s.size() * .99)); var ws := 0.0
	for v in worst: ws += v
	var ts := sim.take_tick_stats()
	print("%-9s alive %d shown %d | avg %.1f FPS, 1%% low %.1f FPS, worst %.1f ms | tick avg %.2f max %.2f ms | build+upload %.2f ms | draws %d, tris %.2fM | kills %s" % [
		views[view], sim.alive(), shown, 1000.0 * s.size() / sum, 1000.0 * worst.size() / ws, s[-1], ts.x, ts.y, build_us / 1000.0,
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, sim.kills()])
	if shots != "":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [shots, views[view]])
	frames.clear(); clock = 0; view += 1
	if view == views.size():
		get_tree().quit()
		view = 0
