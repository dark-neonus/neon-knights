class_name EnginesView extends Node3D
## Draws the war machines of both races with their moving parts, and what flies through the air.
## A machine moves between the poses of its entry in shared/machines.json (made by machines.py); without one of its own a race uses the plain engines X-S0n.
const IDS := ["S01", "S02", "S03"]
const STEP := 11 # numbers per engine, see `engines` in lib.rs
const LEAVES := [.22, .8, .35] # when the stone leaves or the ram strikes, see MAKES in engines.rs
const PLAIN := [{"release": {"arm": [66]}, "follow": {"arm": [84]}, "idle": {"arm": [82]}, "reach": {"arm": [40]}},
	{"release": {"arm": [112], "counterweight": [-112], "sling": [104]}, "follow": {"arm": [146], "counterweight": [-138], "sling": [150]}, "idle": {"arm": [139], "counterweight": [-139], "sling": [40]}, "reach": {"arm": [60], "counterweight": [-60]}},
	{"back": {"ram": [0, 0, 0, 0, .3, -1.1], "ropes": [48]}, "hit": {"ram": [0, 0, 0, 0, .1, .7], "ropes": [-37]}}]
var sim: BattleSim
var races := ["human", "human"] ## of both teams
var _views: Array[CastleView] = []
var _parts: Array[Dictionary] = [] # name: {nodes: [[node, position, rotation]], now: numbers of the pose, sway, step, radius}
var _made: Array[Dictionary] = [] # {poses, grab, race, stone, team}
var _mats := {}
var _stones: Array[Dictionary] = [] # {node, pos, on}
var _clock := 0.0
var _last := 0

var _due := 0.0
var _turn := 0
func draw(f: float) -> void:
	var now := Time.get_ticks_usec(); var dt := clampf((now - _last) / 1e6, 0, .1); _last = now; _clock += dt
	var e := sim.engines()
	while _views.size() * STEP < e.size(): _add(e, _views.size() * STEP)
	var eye := get_viewport().get_camera_3d().global_position; _turn += 1
	for i in _views.size(): # those far away move in fewer pictures
		var far := _views[i].position.distance_squared_to(eye); var each := 1 if far < 6400.0 else 3 if far < 40000.0 else 8
		if (_turn + i) % each == 0 or _turn < 9: _place(i, e, i * STEP, dt * each)
	_fly(sim.stones(f), e, dt)
	_due -= dt
	if _due > 0.0: return
	_due = .5
	for r: String in _mats: # as wet and white as the castles
		for k in ["wet", "snow"]: _mats[r].set_shader_parameter(k, CastleView.material("H").get_shader_parameter(k))

func _material(race: String) -> ShaderMaterial:
	if not _mats.has(race):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/building.gdshader")
		for k in [["atlas", "atlas_"], ["bumps", "normal_"], ["glow", "glow_"]]: m.set_shader_parameter(k[0], load(Assets.dir(race + "-S") + k[1] + race + ".png"))
		_mats[race] = m
	return _mats[race]

func _add(e: PackedFloat32Array, o: int) -> void:
	var kind := int(e[o]); var team := int(e[o + 1]); var race: String = races[team].left(1).to_upper(); var id: String = race + "-" + IDS[kind]
	if not CastleView.meta().has(id) or not ResourceLoader.exists(Assets.model(id)): race = "X"; id = "X-" + IDS[kind]
	if not CastleView._scenes.has(id): CastleView._scenes[id] = load(Assets.model(id))
	var v := CastleView.new(); v.team = Castles.COLOURS[team]; add_child(v); v.add_piece(id, Vector3.ZERO)
	if race != "X":
		for m: MeshInstance3D in v.pieces[0].node.find_children("*", "MeshInstance3D", true, false): m.material_override = _material(race)
	var meta: Dictionary = CastleView.meta()[id]; var parts := {}; var stone: Mesh = null
	for state in ["intact", "damaged"]: # both have the same moving parts
		for n: Node3D in v.pieces[0].node.get_node(state).find_children("*", "Node3D", true, false):
			var part := String(n.name).trim_suffix("_damaged").rstrip("0123456789.")
			if meta.parts.has(String(n.name).trim_suffix("_damaged")): part = String(n.name).trim_suffix("_damaged") # t1, t2
			if not parts.has(part):
				var p: Dictionary = meta.parts.get(part, {})
				parts[part] = {"nodes": [], "now": PackedFloat32Array([0, 0, 0, 0, 0, 0]), "sway": p.get("sway", []), "step": p.get("step", []), "radius": p.get("radius", 0.0)}
			parts[part].nodes.append([n, n.position, n.rotation])
			if part == "load" and n is MeshInstance3D: stone = n.mesh
	v.position = Vector3(e[o + 2], e[o + 3], e[o + 4]); _views.append(v); _parts.append(parts)
	_made.append({"poses": meta.get("poses", PLAIN[kind]), "grab": meta.get("grab", .12), "race": race, "stone": stone, "team": team})
	if e[o + 6] <= 0.0: v.set_state(0, "rubble")

func _place(i: int, e: PackedFloat32Array, o: int, dt: float) -> void:
	var v := _views[i]; var health := e[o + 6]; var state: String = v.pieces[0].state
	if state == "rubble": return
	if health <= 0.0: v.shatter(0, v.global_position + Vector3(0, 1, 0), 5.0); return
	if health < .5 and state == "intact": v.set_state(0, "damaged")
	v.position = v.position.lerp(Vector3(e[o + 2], e[o + 3], e[o + 4]), .3)
	var x := .8; var a := Vector3(sin(e[o + 5]), 0, cos(e[o + 5])) # lies along the slope
	a.y = clampf((sim.height(v.position.x + a.x * x, v.position.z + a.z * x) - sim.height(v.position.x - a.x * x, v.position.z - a.z * x)) / (2 * x), -.35, .35)
	v.basis = v.basis.orthonormalized().slerp(Basis.looking_at(-a.normalized()), .3)
	var kind := int(e[o]); var t := e[o + 7]; var left := e[o + 8]; var leaves: float = LEAVES[kind]
	var from := "wind"; var to := "wind"; var k := 1.0; var quick := true # between which poses, and whether to follow at once
	if kind == 2:
		if t < .2: from = "rest"; to = "back"; k = smoothstep(0, .2, t)
		elif t < leaves: from = "back"; to = "hit"; k = pow((t - .2) / (leaves - .2), 2)
		else: from = "hit"; to = "rest"; k = smoothstep(leaves, 1.4, t)
	elif t < leaves: to = "release"; k = pow(t / leaves, 1.7)
	elif t < leaves + .35: from = "release"; to = "follow"; k = 1 - pow(1 - (t - leaves) / .35, 2)
	else:
		quick = false
		if t < leaves + .6: from = "follow"; to = "follow"
		elif left > .8: to = "idle"
		elif left > .55: from = "idle"; to = "reach"; k = smoothstep(.8, .55, left)
		elif left > .42: to = "reach"
		elif left > .15: from = "reach"; k = smoothstep(.42, .15, left)
	var poses: Dictionary = _made[i].poses; var p: Dictionary = poses.get(from, {}); var q: Dictionary = poses.get(to, {}); var ease_ := 1.0 if quick else 1 - exp(-dt * 6)
	var phase := i * 1.7; var rolled := e[o + 9]
	for id: String in _parts[i]:
		var part: Dictionary = _parts[i][id]; var now: PackedFloat32Array = part.now; var g: Array = p.get(id, []); var h: Array = q.get(id, [])
		for j in 6:
			var u: float = g[j] if j < g.size() else 0.0; var w: float = h[j] if j < h.size() else 0.0
			now[j] = lerpf(now[j], lerpf(u, w, k if from != to else 1.0), ease_)
		part.now = now
		var r := Vector3(now[0], now[1], now[2]); var at := Vector3(now[3], now[4], now[5])
		if part.sway: # breath
			r.x += part.sway[0] * sin(_clock * part.sway[2] + part.sway[1] + phase)
			if part.sway.size() > 3: r.y += part.sway[3] * sin(_clock * part.sway[2] * .43 + phase)
		if part.step: # walks on roots
			var s: float = TAU * (rolled / part.step[2] + part.step[1]); var going := clampf(absf(rolled) * 2, 0, 1)
			r.x += part.step[0] * sin(s) * going; at.y += .16 * maxf(cos(s), 0) * going
		if part.radius > 0: r.x += rad_to_deg(fmod(rolled / part.radius, TAU))
		elif id.begins_with("wheel") and kind < 3: r.x += rad_to_deg(fmod(rolled / (.68 if kind == 2 else .6), TAU))
		for n: Array in part.nodes:
			n[0].position = n[1] + at; n[0].rotation = n[2] + r * (PI / 180)
			if id == "load": n[0].visible = t < leaves or left < _made[i].grab

## The simulation gives only places: a stone is the nearest one of the last picture, a new one belongs to the engine next to it.
func _fly(s: PackedVector3Array, e: PackedFloat32Array, dt: float) -> void:
	for d in _stones: d.on = false
	for at in s:
		var best: Dictionary = {}; var near := 6.0
		for d in _stones:
			if d.pos != Vector3.INF and not d.on and d.pos.distance_to(at) < near: near = d.pos.distance_to(at); best = d
		if best.is_empty():
			for d in _stones:
				if d.pos == Vector3.INF and not d.on: best = d; break
			if best.is_empty(): best = {"node": MeshInstance3D.new(), "pos": at, "on": true}; add_child(best.node); _stones.append(best)
			var i := -1; near = 1e9
			for j in _views.size():
				var far := _views[j].position.distance_to(at) + (1000.0 if int(e[j * STEP]) == 2 or e[j * STEP + 7] > 3 else 0.0)
				if far < near: near = far; i = j
			if i >= 0:
				best.node.mesh = _made[i].stone; best.node.material_override = CastleView.material("H") if _made[i].race == "X" else _material(_made[i].race)
				best.node.set_instance_shader_parameter("team", Castles.COLOURS[_made[i].team])
		best.on = true; best.pos = at; best.node.position = at; best.node.rotate(Vector3(1, .3, 0).normalized(), dt * 5)
	for d in _stones:
		d.node.visible = d.on
		if not d.on: d.pos = Vector3.INF
