extends Node
## What each part of a picture costs: a fight frozen at one moment, seen from one place at eye height; parts are switched off one at a time (A/B/A).
## ALONE=1 scripts/speed_bench.sh [men] [folder] [key=value ...]; only=a,b picks parts, shot=1 just saves the picture, deep=1 takes effects and the world apart, from=dx,dz,dx,dz puts the eye elsewhere, wall=1 puts it at a castle's wall, mown=1 takes the grass away, live=1 measures the running fight at the limit.
const SETTLE := 24 # frames thrown away after a switch
const COUNT := 60  # frames averaged
var _men := 4000
var _folder := ""
var _more := {}
var _battle: Battle
var _rid: RID
var _at := Vector3.ZERO
var _still := false
var _from := Vector3.ZERO

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		if not args[0].is_valid_int() or int(args[0]) < 2 or int(args[0]) > 12000: push_error("The first argument is the number of men, 2 to 12000, not: " + args[0]); get_tree().quit(2); return
		_men = int(args[0])
	if args.size() > 1: _folder = args[1]
	for a: String in args.slice(2): var v := a.get_slice("=", 1); _more[a.get_slice("=", 0)] = int(v) if v.is_valid_int() else v
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 0
	_rid = get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(_rid, true)
	_battle = Battle.new(); _battle.bot = self
	_battle.options.merge({"map": "L01", "mode": "M06", "army": _men, "race": "human", "enemy_race": "necropolis", "seed": 5, "hour": 11.0, "day_cycle": false, "weather": "W01"}, true); _battle.options.merge(_more, true)
	add_child(_battle)
	_battle.hud.visible = false; _battle.hud.process_mode = Node.PROCESS_MODE_DISABLED; _battle.hud.get_parent().visible = false
	_battle.sim.clash(2, .5); _battle.sim.cheat(true)
	for i in int(_more.get("ticks", 330)): _battle.sim.step()
	_battle.sim.take_events()
	var flag: Vector3 = _battle.sim.places().flags[2]
	var e: Vector4 = _battle.sim.thick(flag.x, flag.z); _at = Vector3(e.x, e.y, e.z)
	if _more.has("wall"): # the eye at the foot of the last castle's front wall
		var c: Dictionary = _battle.sim.castles()[-1]; var o := Vector3(c.front.x, 0, c.front.y); var l := Vector3(o.z, 0, -o.x)
		_from = c.centre + o * (c.half + 14) + l * 16; _from.y = _battle.sim.height(_from.x, _from.z) + 2.2; _at = c.centre + o * c.half + l * 44; _at.y = _from.y
	if _more.has("mown"): for g: Node3D in _battle.world._grass: g.hide()
	if _more.has("from"): # from=dx,dz,dx,dz: eye and look counted from the first flag
		var d := str(_more.from).split_floats(","); var o: Vector3 = _battle.sim.places().flags[0]
		_from = Vector3(o.x + d[0], maxf(_battle.sim.height(o.x + d[0], o.z + d[1]), 0.0) + 2.2, o.z + d[1]); _at = Vector3(o.x + d[2], maxf(_battle.sim.height(o.x + d[2], o.z + d[3]), 0.0) + 3.0, o.z + d[3])
	_run.call_deferred()

## Called by the battle instead of the player's own hands. The simulation stands still: the same picture for every part.
func play(b: Battle, _dt: float) -> void:
	var p := b.player
	p.state = b.sim.player_state(0.0); p.hands.position = Vector3(0, 0, 50)
	if _from == Vector3.ZERO: _from = _clear(b)
	var q := _from
	p.cam.position = q; p.cam.look_at(_at + Vector3(0, 1.4, 0)); p.cam.fov = 80
	b._down = -1.0; b.respawn.visible = false; b.respawn.process_mode = Node.PROCESS_MODE_DISABLED
	if _still or not _more.has("live"): b._acc = -Battle.TICK

## A place 14 m from the thick of the fight, at eye height, with no giant in the way of the eye.
func _clear(b: Battle) -> Vector3:
	var beasts := b.sim.beasts(0.0); var best := Vector3.ZERO; var room := -1.0
	for i in 24:
		var q := _at + Vector3(14, 0, 3).rotated(Vector3.UP, i * TAU / 24); q.y = b.sim.height(q.x, q.z) + 1.8
		var near := 1e9
		for k in range(0, beasts.size(), 10): near = minf(near, Vector2(beasts[k + 2] - q.x, beasts[k + 4] - q.z).length())
		if near > room + .5: room = near; best = q
		if room > 12.0: break
	return best

func _frames(n: int) -> void:
	for i in n: await get_tree().process_frame

## Where a frame of the main thread goes: scripts (frame start to drawing), drawing, waiting for the screen; and the time it really ran.
var _marks := {}
var _span := PackedFloat64Array([0, 0, 0])
var _n := 0

func _mark(name: String) -> void:
	var now := Time.get_ticks_usec()
	if name == "start" and _marks.has("post") and _marks.has("start"):
		_span[0] += _marks.pre - _marks.start; _span[1] += _marks.post - _marks.pre; _span[2] += now - _marks.post; _n += 1
	_marks[name] = now

func _ran() -> float:
	var f := FileAccess.open("/proc/thread-self/schedstat", FileAccess.READ)
	return f.get_line().get_slice(" ", 0).to_float() / 1e6 if f else 0.0

func _measure() -> Dictionary:
	await _frames(SETTLE)
	_span = PackedFloat64Array([0, 0, 0]); _n = 0; var ran := _ran()
	var gpu: Array[float] = []; var cpu := 0.0
	var t := Time.get_ticks_usec()
	for i in COUNT:
		await get_tree().process_frame
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(_rid)); cpu += RenderingServer.viewport_get_measured_render_time_cpu(_rid) + RenderingServer.get_frame_setup_time_cpu()
	var wall := (Time.get_ticks_usec() - t) / 1000.0 / COUNT
	var busy := (_ran() - ran) / COUNT; var span := _span.duplicate(); for i in 3: span[i] /= maxi(_n, 1) * 1000.0
	gpu.sort(); var sum := 0.0
	for i in range(COUNT / 10, COUNT - COUNT / 10): sum += gpu[i]
	return {gpu = sum / (COUNT - 2 * (COUNT / 10)), cpu = cpu / COUNT, frame = wall, busy = busy, span = span,
		draws = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), tris = Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6}

func _passes() -> void:
	var rd := RenderingServer.get_rendering_device(); if not rd: return
	var n := rd.get_captured_timestamps_count(); var line := "passes, GPU ms:"
	for i in range(1, n):
		var ms := (rd.get_captured_timestamp_gpu_time(i) - rd.get_captured_timestamp_gpu_time(i - 1)) / 1e6
		if ms > .15: line += " | %s %.2f" % [rd.get_captured_timestamp_name(i - 1), ms]
	print(line)

func _all(n: Node, out: Array) -> void:
	out.append(n)
	for c in n.get_children(): _all(c, out)

## Puts the shadow casters back to meshes one level finer (on false), and then again as they are.
func _finer(on: bool, shades: Array) -> void:
	for n: MultiMeshInstance3D in shades:
		var mm := n.multimesh
		if on: mm.mesh = n.get_meta("own"); continue
		n.set_meta("own", mm.mesh)
		for lib: UnitLibrary in _battle.army._libs:
			for key: String in lib._cache:
				if lib._cache[key] == mm.mesh and not key.ends_with("/0"):
					var finer := "%s/%d" % [key.get_slice("/", 0), int(key.get_slice("/", 1)) - 1]
					if lib._cache.has(finer): mm.mesh = lib._cache[finer]

## The water without what it mirrors of the picture, and without the copies of the picture it needs for that.
func _mirrors(on: bool, every: Array) -> void:
	for n: Node in every:
		var m: ShaderMaterial = n.material_override as ShaderMaterial if n is MeshInstance3D else null
		if not m or not m.shader or not m.shader.code.contains("float banks("): continue
		if not m.has_meta("whole"):
			var plain := Shader.new(); plain.code = m.shader.code.replace("#include \"", "#include \"res://shaders/").replace("hint_depth_texture, ", "").replace("bool trees = true", "bool trees = false")
			m.set_meta("whole", m.shader); m.set_meta("plain", plain)
		m.shader = m.get_meta("whole" if on else "plain")

func _parts() -> Dictionary:
	var b := _battle; var w: WorldView = b.world; var every: Array = []; _all(b, every)
	var men: Array = []; var shades: Array = []
	for n in b.army.get_children():
		if n is MultiMeshInstance3D: (shades if n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY else men).append(n)
	var ground: Array = every.filter(func(n: Node) -> bool: return n is MeshInstance3D and n.material_override is ShaderMaterial and n.material_override in w._ground)
	var hide := func(nodes: Array) -> Callable: return func(on: bool) -> void:
		for n: Node3D in nodes: n.visible = on
	var flat := StandardMaterial3D.new(); flat.albedo_color = Color(.2, .22, .14)
	var mats: Array = ground.map(func(n: MeshInstance3D) -> Material: return n.material_override)
	var view := get_viewport(); var msaa := view.msaa_3d
	var parts := {
		"soldiers (seen)": hide.call(men), "soldiers' shadows": hide.call(shades), "shadow meshes one level finer (as before)": _finer.bind(shades), "beasts": hide.call([b.army._beasts]),
		"sun shadows, all": func(on: bool) -> void: w.sun.shadow_enabled = on,
		"grass": hide.call(w._grass), "trees": hide.call((w._trees + w._wide).map(func(t: Array) -> Node: return t[0]) + w._shadows),
		"wide groups of distant trees (small ones instead)": func(on: bool) -> void:
			if not on: for t in w._wide: t[0].visibility_range_begin = 1e6
			else: w.set_quality(w.quality),
		"ground (hidden)": hide.call(ground),
		"ground shader (flat instead)": func(on: bool) -> void:
			for i in ground.size(): ground[i].material_override = mats[i] if on else flat,
		"look pass": func(on: bool) -> void: w._pass.enabled = on,
		"MSAA 2x": func(on: bool) -> void: view.msaa_3d = msaa if on else Viewport.MSAA_DISABLED,
		"lamps and torches": hide.call([b.lamps, b.torches]),
		"particles, smoke, effects": hide.call(every.filter(func(n: Node) -> bool: return n is GPUParticles3D or n == b.effects or n == b.flames or n == b.blaze)),
		"everything else of the world": hide.call([w]),
		"spots under the men": hide.call([b.army.spots]), "small things round boulders": hide.call(w.litter), "dust in the air": hide.call([w._fall] if w._fall else []),
		"earth and moss on walls": func(on: bool) -> void:
			for m: ShaderMaterial in CastleView._mats.values(): m.set_shader_parameter("grime", float(on)),
		"trees in the water": _mirrors.bind(every),
		"render scale 0.5": func(on: bool) -> void: view.scaling_3d_scale = 1.0 if on else 0.5,
	}
	if _more.has("deep"): # each kind of effect and of thing in the world by itself
		parts.clear(); var kinds := {}
		for n: Node in every:
			if not n is GeometryInstance3D and not n is Light3D: continue
			var inside: bool = w.is_ancestor_of(n); var fx: bool = b.effects.is_ancestor_of(n)
			if not (inside or fx or n is GPUParticles3D or n is CPUParticles3D or b.is_ancestor_of(n) and not b.army.is_ancestor_of(n)): continue
			var up := n.get_parent(); var from: String = up.get_script().resource_path.get_file() if up.get_script() else String(up.name).left(8)
			var name := "%s %s of %s" % [n.get_class(), n.get_script().resource_path.get_file() if n.get_script() else "", from]
			var mat: Material = null
			if n is MultiMeshInstance3D and n.multimesh and n.multimesh.mesh: mat = n.material_override if n.material_override else n.multimesh.mesh.surface_get_material(0)
			elif n is MeshInstance3D and n.mesh: mat = n.material_override if n.material_override else n.mesh.surface_get_material(0)
			if mat is ShaderMaterial and mat.shader: name += " " + mat.shader.resource_path.get_file()
			if n.visible: kinds.get_or_add(name, []).append(n)
		for k: String in kinds: parts[k + " x%d" % kinds[k].size()] = hide.call(kinds[k])
	return parts

func _run() -> void:
	await _frames(30); get_window().mode = Window.MODE_FULLSCREEN
	await _frames(200)
	if _more.has("live"): await _live(); return
	if _folder: get_viewport().get_texture().get_image().save_png("%s/speed_%d.png" % [_folder, _men])
	print("%s | %s | men alive %s" % [RenderingServer.get_video_adapter_name(), get_window().size, _battle.sim.match_state().alive])
	if _more.has("shot"): get_tree().quit(); return
	get_tree().process_frame.connect(_mark.bind("start")); RenderingServer.frame_pre_draw.connect(_mark.bind("pre")); RenderingServer.frame_post_draw.connect(_mark.bind("post"))
	var base := await _measure(); _passes()
	print("| part | GPU ms without it | cost ms | Mtris | draws | CPU ms without it | cost ms |")
	print("| whole picture | %.2f | | %.2f | %d | cpu %.1f frame %.1f" % [base.gpu, base.tris, base.draws, base.cpu, base.frame])
	print("scripts, ms: sim %.1f draw %.1f (men %.1f beasts %.1f)" % [_battle.spent[1] / 1000.0, _battle.spent[3] / 1000.0, _battle.army.spent.x / 1000.0, _battle.army.spent.y / 1000.0])
	print("main thread, ms: scripts %.1f drawing %.1f waiting %.1f | ran %.1f of frame %.1f | %d FPS" % [base.span[0], base.span[1], base.span[2], base.busy, base.frame, 1000.0 / base.frame])
	var only: PackedStringArray = str(_more.get("only", "")).split(",", false)
	var parts := _parts()
	for name: String in parts:
		if only and not only.has(name): continue
		var f: Callable = parts[name]
		f.call(false); var off := await _measure()
		if _folder: get_viewport().get_texture().get_image().save_png("%s/without.png" % _folder)
		f.call(true); var again := await _measure()
		print("| %s | %.2f | %.2f | %.2f | %d | %.2f | %.2f |" % [name, off.gpu, (base.gpu + again.gpu) / 2 - off.gpu, off.tris, off.draws, off.busy, (base.busy + again.busy) / 2 - off.busy])
		base = again
	get_tree().quit()

## The running fight as the player has it, at the limit: how much the processor and the card rest.
func _live() -> void:
	_still = false; Engine.max_fps = int(_more.get("limit", 60)); await _frames(120)
	var ticks := _cpu_ticks(); var t := Time.get_ticks_usec(); var gpu := 0.0; var n := 0
	while Time.get_ticks_usec() - t < 8e6:
		await get_tree().process_frame; n += 1; gpu += RenderingServer.viewport_get_measured_render_time_gpu(_rid)
	var s := (Time.get_ticks_usec() - t) / 1e6
	print("limit %d: %.0f FPS, GPU %.1f ms a frame = %.0f%% busy, CPU %.0f%% of one core" % [Engine.max_fps, n / s, gpu / n, gpu / s / 10, (_cpu_ticks() - ticks) / s])
	get_tree().quit()

## Processor time of this game so far, in hundredths of a second.
func _cpu_ticks() -> float:
	var f := FileAccess.open("/proc/self/stat", FileAccess.READ); var w := f.get_line().get_slice(") ", 1).split(" ")
	return float(w[11]) + float(w[12])
