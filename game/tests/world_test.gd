extends Node3D
## Looks at a map without an army. Usage: godot --path game res://tests/world_test.tscn -- map weather,weather... quality folder [view,view...] [seed]
var cam := Camera3D.new()
var view := WorldView.new()
var sim := BattleSim.new()
var screen := SubViewport.new() # full size even when the window is not

func _ready() -> void:
	var a := Array(OS.get_cmdline_user_args())
	var races := ["human", "human"] # own,enemy as races=elf,human
	var hours := [""] # hours=6,12,22 shows the cycle of day and night
	for t: String in a.duplicate():
		if t.begins_with("hours="): hours = Array(t.trim_prefix("hours=").split(",")); a.erase(t)
		if t.begins_with("races="): races = Array(t.trim_prefix("races=").split(",")); a.erase(t)
	var arg := func(i: int, d: String) -> String: return a[i] if a.size() > i else d
	var opts := {map = arg.call(0, "L01"), weather = (arg.call(1, "W01") as String).get_slice(",", 0).trim_suffix("-old"), quality = int(arg.call(2, "1")), seed = int(arg.call(5, "7")), races = races, day_cycle = hours[0] != ""}
	var dir: String = arg.call(3, "")
	screen.size = Vector2i(1920, 1080); screen.msaa_3d = Viewport.MSAA_2X; screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(screen)
	var peoples := UnitLibrary.RACES.keys(); sim.setup_map(opts.map, opts.seed, peoples.find(races[0]), peoples.find(races[1]))
	var t := Time.get_ticks_msec()
	view.build(sim, opts); screen.add_child(view)
	print("%s built in %d ms" % [opts.map, Time.get_ticks_msec() - t])
	cam.far = 4000; cam.fov = 75; screen.add_child(cam)
	var p: Dictionary = sim.places(); var s := sim.map_size(); var mid := Vector3(s / 2, 0, s / 2)
	var eye := func(at: Vector3, up: float) -> Vector3: return Vector3(at.x, maxf(sim.height(at.x, at.z), 0) + up, at.z)
	var b: Vector3 = p.bases[0]; var f: Vector3 = p.flags[0]; var g: Vector3 = p.flags[1]
	var views := {
		"camp": [eye.call(b + Vector3(-14, 0, 2), 1.7), eye.call(f, 3.0)],
		"tents": [eye.call(b + Vector3(12, 0, -14), 2.2), eye.call(b + Vector3(-24, 0, 3), 1.5)],
		"flag": [eye.call(f + Vector3(-30, 0, 24), 1.7), eye.call(f + Vector3(20, 0, -8), 1.0)],
		"side": [eye.call(g + Vector3(-26, 0, 20), 3.6), eye.call(g + Vector3(30, 0, -16), 2.0)],
		"wood": [eye.call(Vector3(s * .5 + 60, 0, s * .12), 1.7), eye.call(Vector3(s * .5, 0, s * .3), 0.0)],
		"hill": [eye.call(b.lerp(f, .3) + Vector3(0, 0, 90), 30.0), eye.call(f, 0.0)],
		"over": [mid + Vector3(0, s * .42, s * .62), mid + Vector3(0, 0, s * .06)],
		"top": [mid + Vector3(0, s * .78, 1), mid],
	}
	var wild := sim.wild(false)
	if wild.caves.size() > 0:
		var v: PackedFloat32Array = wild.caves[0]; var m := Vector3(v[0], 0, v[1]); var d := Vector3(v[2], 0, v[3]); var l := Vector3(-d.z, 0, d.x)
		views.merge({"cave": [eye.call(m - d * (v[4] + 34) + l * 9, 1.7), m - d * v[4] + Vector3(0, v[6] + 4, 0)], "incave": [m - d * v[4] * .72 + l * v[5] * -.75 + Vector3(0, lerpf(v[6], v[7], .14) + 1.7, 0), m + l * v[5] * .5 + d * v[4] * .2 + Vector3(0, (v[6] + v[7]) / 2 + 2.2, 0)],
			"rock": [eye.call(m - d * (v[4] + 130) + l * 60, 6.0), m + Vector3(0, v[6] + 18, 0)]})
	if wild.towers.size() > 0:
		var e: PackedFloat32Array = wild.towers[0]; var o := Basis(Vector3.UP, e[3] * PI / 2) * Vector3(0, 0, 1); var l := Vector3(o.z, 0, -o.x); var at := Vector3(e[0], e[1], e[2])
		views.merge({"tower": [eye.call(at + o * 40 + l * 22, 1.7), at + Vector3(0, 9, 0)], "stair": [at + o * 5.0 - l * .5 + Vector3(0, 1.7, 0), at + l * 4.5 + Vector3(0, 3.5, 0)], "ontower": [at - o * 8 + l * 7 + Vector3(0, 11.7, 0), eye.call(f, 0.0)]})
	if wild.falls.size() > 0:
		var e: PackedFloat32Array = wild.falls[0]; var d := Vector3(e[3], 0, e[4]); var at := Vector3(e[0], 0, e[2]); var l := Vector3(-d.z, 0, d.x)
		views.merge({"fall": [eye.call(at + d * 44 + l * 26, 2.0), at + Vector3(0, e[1] * .55, 0)], "canyon": [eye.call(at + d * 62 + l * 70, 9.0), at - l * 30 + Vector3(0, 9, 0)]})
	if wild.bridges.size() > 0:
		var q: PackedFloat32Array = wild.bridges[0]; var at := Vector3((q[0] + q[1]) / 2, 0, q[3])
		views.merge({"span": [eye.call(at + Vector3(-q[1] / 2 + q[0] / 2 - 4, 0, 30), 1.8), at + Vector3(4, 2, 0)], "onspan": [Vector3(q[0] - 8, q[4] + 1.8, (q[2] + q[3]) / 2 + 2), Vector3(q[1], q[5] + 2.5, (q[2] + q[3]) / 2)]})
	if a.has("bare"): # without the earth on walls, the litter and the dust
		CastleView.stand_on({}); view.litter.map(func(n: Node3D) -> void: n.hide())
	if view.litter: # the boulder on gentle, short-grown ground with most small things round it
		var all: Array[Vector3] = []; var best := Vector3.ZERO; var most := 0
		for n: MultiMeshInstance3D in view.litter:
			for i in n.multimesh.instance_count: all.append(n.position + n.multimesh.get_instance_transform(i).origin)
		for at in all.filter(func(q: Vector3) -> bool: return q.y > 4.0 and absf(sim.height(q.x + 3, q.z + 3) - q.y) < 1.2 and wild.ground[(int(q.z / 4) * (int(s / 4) + 1) + int(q.x / 4)) * 4 + 1] < .1).slice(0, 400):
			var near := all.filter(func(q: Vector3) -> bool: return q.distance_squared_to(at) < 9.0).size()
			if near > most: most = near; best = at
		print("%d small things round boulders, %d in the picture" % [all.size(), most])
		views.merge({"stones": [eye.call(best + Vector3(5, 0, 4), 2.6), best]})
	var forts: Array = sim.castles()
	if forts:
		var c: Vector3 = forts[-1].centre; var o := Vector3(forts[-1].front.x, 0, forts[-1].front.y); var l := Vector3(o.z, 0, -o.x); var h: float = forts[-1].half
		views.merge({
			"base": [eye.call(c + o * (h + 11) + l * 16, 1.7), eye.call(c + o * (h + 2) + l * 34, 3.0)],
			"castle": [eye.call(c + o * (h + 110) + l * 95, 16.0), c + Vector3(0, 16, 0)],
			"foot": [eye.call(c + o * (h + 50) + l * 9, 1.7), c + o * h + Vector3(0, 11, 0)],
			"wall": [c + o * (h - 2) + l * 34 + Vector3(0, 22.0, 0), c + o * 30 - l * 30 + Vector3(0, 9, 0)],
			"town": [eye.call(c + o * (h - 14) + l * 2, 1.7), c + Vector3(0, 22, 0)],
			"crown": [c + o * 34 + l * 12 + Vector3(0, 52, 0), c - o * 4 + Vector3(0, 66, 0)], "ramp": [c + o * 104 + l * 46 + Vector3(0, 40, 0), c + o * 20 + Vector3(0, 24, 0)],
			"court": [eye.call(c + o * 60 + l * 14, 1.7), c - o * 26 + Vector3(0, 50, 0)],
			"front": [eye.call(c + o * (h + 58) + l * 22, 15.0), c + Vector3(0, 28, 0)],
			"graves": [eye.call(c + o * 62 + l * 46, 1.7), c + Vector3(0, 30, 0)],
			"bridge": [c + l * 92 + Vector3(0, 10.5, 0), c + Vector3(0, 30, 0)],
			"walk": [c + o * (h - 2) + l * 30 + Vector3(0, 22.0, 0), c + o * 20 - l * 20 + Vector3(0, 16, 0)],
			"flank": [eye.call(c + o * (h + 230) - l * 120, 24.0), c + Vector3(0, 78, 0)],
			"lane": [eye.call(c + o * 238 + l * 3, 1.7), c + Vector3(0, 70, 0)],
			"yard": [eye.call(c + o * 40 + l * 5, 1.7), c + Vector3(0, 34, 0)],
			"ways": [c + o * 150 + l * 120 + Vector3(0, 62, 0), c + o * 20 + Vector3(0, 55, 0)],
			"sky": [c + o * (h + 60) + l * 100 + Vector3(0, 95, 0), c],
		})
		for k in (arg.call(4, "") as String).split(","): # "in:x:y:z:tx:ty:tz" looks from one place of the great building to another
			if not k.begins_with("in:"): continue
			var q := k.split(":"); var keep: Dictionary = Array(sim.castle_pieces()).filter(func(e: Dictionary) -> bool: return e.id == "B18" and e.castle == forts.size() - 1)[0]
			var turn := Basis(Vector3.UP, deg_to_rad(keep.yaw)) * Basis.from_scale(keep.scale)
			views[k] = [keep.pos + turn * Vector3(float(q[1]), float(q[2]), float(q[3])), keep.pos + turn * Vector3(float(q[4]), float(q[5]), float(q[6]))]
		for k in (arg.call(4, "") as String).split(","): # "up:B07:0:.5[:yaw]" stands at a part of the way up a piece and looks on along it, or to a side (degrees, `in`, `out`) of the piece
			if not k.begins_with("up:"): continue
			var q := k.split(":"); var e: Dictionary = Array(sim.castle_pieces()).filter(func(e: Dictionary) -> bool: return e.id == q[1] and e.castle == forts.size() - 1)[0]
			var turn := Basis(Vector3.UP, deg_to_rad(e.yaw)) * Basis.from_scale(e.scale)
			var way: Array = CastleView.meta()[(races[1] as String).left(1).to_upper() + "-" + q[1]].ways.values()[int(q[2])]
			var i := int(float(q[3]) * (way.size() - 1)); var j := mini(i + 5, way.size() - 1)
			var here: Vector3 = e.pos + turn * Vector3(way[i][0], way[i][1], way[i][2]) + Vector3(0, 1.65, 0)
			var there: Vector3 = e.pos + turn * Vector3(way[j][0], way[j][1], way[j][2]) + Vector3(0, 1.5, 0)
			var out: Vector3 = (here - e.pos) * Vector3(1, 0, 1)
			if q.size() > 4 and q[4] in ["in", "out"]: there = here + out.normalized() * (30 if q[4] == "out" else -30) - Vector3(0, 5, 0)
			elif q.size() > 4: there = here + turn * Vector3(sin(deg_to_rad(float(q[4]))), -.18, cos(deg_to_rad(float(q[4])))) * 30
			views[k] = [here, there]
	# At one's feet: a man's eye, looking down a little.
	var feet := func(at: Vector3, to: Vector3) -> Array: var e: Vector3 = eye.call(at, 1.7); var d := (to - at).normalized() * 5.0; return [e, eye.call(at + d, .2)]
	views.merge({"feetroad": feet.call(b + Vector3(0, 0, 8), f), "feetgrass": feet.call(f + Vector3(-26, 0, 20), f), "feetflag": feet.call(f + Vector3(-9, 0, 5), f)})
	if wild.caves.size() > 0:
		var v: PackedFloat32Array = wild.caves[0]; var m := Vector3(v[0], 0, v[1]); var d := Vector3(v[2], 0, v[3]); var l := Vector3(-d.z, 0, d.x)
		views.merge({"feetrock": [eye.call(m - d * (v[4] + 5) + l * 7, 1.7), eye.call(m - d * (v[4] + 5) + l * 7, 1.2) + d * 5 + l * 4], "feetcave": feet.call(m - d * v[4] * .6 + l * v[5] * -.6, m)})
	if wild.bridges.size() > 0:
		var q: PackedFloat32Array = wild.bridges[0]; var at := Vector3(q[0] - 1, 0, q[3] + 9)
		for i in 30: if sim.height(at.x, at.z) > .5: at.x += .7
		views["feetsand"] = feet.call(at - Vector3(3, 0, 0), at + Vector3(2, 0, 3))
	if forts: var c: Vector3 = forts[-1].centre; var o := Vector3(forts[-1].front.x, 0, forts[-1].front.y); views["feetland"] = feet.call(c + o * (forts[-1].half + 70) + Vector3(o.z, 0, -o.x) * 40, c)
	var id := screen.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(id, true)
	if a.size() > 6 and a[6] == "plain": view.set_near(0.0) # as it was
	var looks := []
	for w in (arg.call(1, "W01") as String).split(","):
		for hour: String in hours: looks.append([w, hour])
	for look: Array in looks:
		var w: String = look[0]; var hour: String = look[1]
		if hour != "": view.hour = float(hour)
		view.blend_time = 0; view.set_classic(w.ends_with("-old")); view.set_weather(w.trim_suffix("-old"))
		for k in (arg.call(4, "camp,tents,flag,side,wood,hill,over,top") as String).split(","):
			if not views.has(k): continue
			cam.position = views[k][0]; cam.look_at(views[k][1])
			for i in 40: await get_tree().process_frame
			var gpu := 0.0; var cpu := 0.0
			for i in 60:
				await get_tree().process_frame
				gpu += RenderingServer.viewport_get_measured_render_time_gpu(id); cpu += RenderingServer.viewport_get_measured_render_time_cpu(id)
			print("%s %-6s GPU %.2f ms, CPU %.2f ms, draws %d, tris %.2fM" % [w, k, gpu / 60, cpu / 60, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
			if dir != "":
				await RenderingServer.frame_post_draw
				screen.get_texture().get_image().save_png("%s/%s_%s_%s.png" % [dir, opts.map, w + hour, k.replace(":", "_")])
	if a.size() > 6 and a[6] == "near": await _near(id)
	elif a.size() > 6 and a[6] == "ao": await _shades(id, dir)
	elif a.size() > 6: await _costs(id)
	get_tree().quit()

## The last view without the baked shade of the ground, with it, and with shade measured on the screen at half size too.
func _shades(id: RID, dir: String) -> void:
	var facts: Image = (view._maps.ground_map as ImageTexture).get_image(); var plain := facts.duplicate() as Image
	for y in plain.get_height():
		for x in plain.get_width(): var c := plain.get_pixel(x, y); c.r = 1.0; plain.set_pixel(x, y, c)
	for kind in ["none", "baked", "screen"]:
		var tex := ImageTexture.create_from_image(plain if kind == "none" else facts)
		for m in view._ground: m.set_shader_parameter("ground_map", tex)
		RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_LOW, true, .5, 2, 50, 300)
		view._env.ssao_enabled = kind == "screen"
		var gpu := 0.0
		for i in 100:
			await get_tree().process_frame
			if i >= 40: gpu += RenderingServer.viewport_get_measured_render_time_gpu(id) / 60
		print("shade %-6s GPU %.2f ms" % [kind, gpu])
		await RenderingServer.frame_post_draw
		screen.get_texture().get_image().save_png("%s/shade_%s.png" % [dir, kind])

## What the fine ground costs in the last view.
func _near(id: RID) -> void:
	for turn in 3:
		for reach in [0.0, 30.0]:
			view.set_near(reach)
			var gpu := 0.0
			for i in 90:
				await get_tree().process_frame
				if i >= 30: gpu += RenderingServer.viewport_get_measured_render_time_gpu(id) / 60
			print("near %4.0f m GPU %.2f ms" % [reach, gpu])

## Prints what each part costs in the last view, with a seventh argument.
func _costs(id: RID) -> void:
	var median := func() -> float:
		var all := []
		for i in 15: await get_tree().process_frame
		for i in 45:
			await get_tree().process_frame
			all.append(RenderingServer.viewport_get_measured_render_time_gpu(id))
		all.sort()
		return all[22]
	var parts := {grass = view._grass, trees = view._trees.map(func(t: Array) -> Node3D: return t[0]), treeshade = view._shadows, water = [view._water]}
	for what in ["grass", "trees", "treeshade", "water", "shadows", "glow", "fog", "msaa"]:
		var full: float = await median.call()
		_toggle(what, parts, false)
		var less: float = await median.call()
		_toggle(what, parts, true)
		print("%-9s %.2f of %.2f ms" % [what, full - less, full])

func _toggle(what: String, parts: Dictionary, on: bool) -> void:
	for n in parts.get(what, []): n.visible = on
	match what:
		"shadows": view.sun.shadow_enabled = on
		"glow": view._env.glow_enabled = on
		"fog": view._env.fog_enabled = on
		"msaa": screen.msaa_3d = Viewport.MSAA_2X if on else Viewport.MSAA_DISABLED
