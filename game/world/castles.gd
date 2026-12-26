class_name Castles extends Node3D
## Draws the castles listed by the simulation: equal pieces share one MultiMesh per part of the castle; the gates have moving doors.
const LETTER := {"human": "H", "elf": "E", "necropolis": "N"}
const COLOURS := [Color(.10, .33, .85), Color(.78, .10, .10)]
const PART := 60.0
const LADDER := 8.46 # metres of the model
var _sim: BattleSim
var _walls := {} # number of the piece -> {mm, n, at, id, p, view}
var _state := PackedFloat32Array()
var _next := 0.0
var _ladders: Array[Node3D] = []
var _gates := {} # number -> {view, hinges, open, whole}

## Lights inside the great buildings: place, colour, reach.
const LAMPS := {
	"N": [[Vector3(0, 6, 1), 16.0], [Vector3(0, 10, -12.5), 24.0], [Vector3(-22, 5, -13), 16.0], [Vector3(22, 5, -13), 16.0], [Vector3(6, 22, -15), 17.0], [Vector3(-12, 27, -15), 14.0], [Vector3(-6, 35, -16), 15.0], [Vector3(-13, 52, -17), 13.0]],
	"H": [[Vector3(0, 5, 17), 14.0], [Vector3(0, 10, 4), 20.0], [Vector3(0, 9, -9), 18.0], [Vector3(0, 22, -2.8), 15.0], [Vector3(8, 6, -2.8), 13.0], [Vector3(-8, 6, -2.8), 13.0], [Vector3(8.9, 14, 9), 11.0], [Vector3(-8.9, 14, 9), 11.0]],
	"E": [[Vector3(0, 9.5, 12), 15.0], [Vector3(9, 50, 0), 14.0], [Vector3(-9, 50, 0), 14.0]]}
const GLOW := {"N": Color(1, .42, .22), "H": Color(1, .74, .42), "E": Color(1, .80, .45)}

func _lamps(race: String, p: Dictionary) -> void:
	for l: Array in LAMPS[race]:
		var o := OmniLight3D.new(); o.light_color = GLOW[race]; o.light_energy = 4.0 if race == "N" else 2.2; o.omni_range = l[1]; o.omni_attenuation = .8; o.light_specular = .2
		o.distance_fade_enabled = true; o.distance_fade_begin = 90; o.distance_fade_length = 40
		o.position = p.pos + Basis(Vector3.UP, deg_to_rad(p.yaw)) * (l[0] * p.scale); add_child(o)

func build(sim: BattleSim, races: Array) -> void:
	_sim = sim
	var groups := {}
	var number := -1
	for p: Dictionary in sim.castle_pieces():
		number += 1
		var id: String = LETTER[races[p.team]] + "-" + p.id
		if p.gate >= 0: _doors(id, p); continue
		if p.id == "B18": _lamps(id.left(1), p)
		var at := Vector3(floorf(p.pos.x / PART) + .5, 0, floorf(p.pos.z / PART) + .5) * PART
		at.y = p.pos.y
		var key := [id, p.team, at]
		if not groups.has(key): groups[key] = []
		if p.id in ["B01", "B02", "B11", "B12"] or p.id in ["B13", "B14"] and not id.begins_with("N"): _walls[number] = {key = key, n = groups[key].size(), id = id, p = p, view = null}
		groups[key].append(Transform3D(Basis(Vector3.UP, deg_to_rad(p.yaw)) * Basis.from_scale(p.scale), p.pos - at))
	var known := {} # the player walks on what he sees
	for key in groups:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _mesh(key[0]); mm.instance_count = groups[key].size()
		for i in mm.instance_count: mm.set_instance_transform(i, groups[key][i])
		var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.position = key[2]; n.material_override = CastleView.material(key[0].left(1))
		n.set_instance_shader_parameter("team", COLOURS[key[1]]); add_child(n)
		for w: Dictionary in _walls.values():
			if w.key == key: w.mm = mm
		if not known.has(key[0]): known[key[0]] = true; sim.add_shape(key[0], mm.mesh.get_faces())
	sim.close_shapes()

static func _mesh(id: String) -> Mesh:
	var scene: Node = (load(CastleView.DIR + id + ".glb") as PackedScene).instantiate()
	var n := scene.find_child("intact", true, false)
	var m: MeshInstance3D = n if n is MeshInstance3D else n.find_children("*", "MeshInstance3D", true, false)[0]
	var mesh := m.mesh
	scene.free()
	return mesh

func _doors(id: String, p: Dictionary) -> void:
	var v := CastleView.new(); v.team = COLOURS[p.team]; v.position = p.pos; v.rotation_degrees.y = p.yaw; add_child(v)
	v.add_piece(id, Vector3.ZERO)
	var parts: Dictionary = CastleView.meta()[id].parts; var hinges := []
	for k in parts:
		for n: Node3D in v.pieces[0].node.find_children(k + "*", "Node3D", true, false): hinges.append([n, deg_to_rad(parts[k].open_deg)])
	_gates[p.gate] = {view = v, hinges = hinges, open = 0.0, whole = true}

## Materials that show rain and snow.
func weather(wet: float, snow: float) -> void:
	for r in ["H", "N", "E"]:
		if CastleView._mats.has(r):
			CastleView._mats[r].set_shader_parameter("wet", wet); CastleView._mats[r].set_shader_parameter("snow", snow)

## Walls that crack and fall. What had fallen before the battle was loaded lies there at once.
func _break() -> void:
	var now := _sim.walls()
	if now == _state: return
	for k: int in _walls:
		var w: Dictionary = _walls[k]; var old: float = _state[k] if _state else 1.0
		if now[k] >= .65 or now[k] == old: continue
		if not w.view:
			var v := CastleView.new(); v.team = COLOURS[w.p.team]; v.position = w.p.pos; v.rotation_degrees.y = w.p.yaw; add_child(v)
			v.add_piece(w.id, Vector3.ZERO); v.pieces[0].node.scale = w.p.scale; v.set_state(0, "damaged"); w.view = v
			w.mm.set_instance_transform(w.n, Transform3D(Basis.from_scale(Vector3.ONE * .0001), Vector3(0, -500, 0)))
		if now[k] <= 0.0:
			if _state: w.view.shatter(0, w.p.pos + Basis(Vector3.UP, deg_to_rad(w.p.yaw)) * Vector3(0, 2, 4), 8.0)
			else: w.view.set_state(0, "rubble")
	_state = now

func _lean() -> void:
	var l := _sim.ladders()
	while _ladders.size() < l.size() / 7:
		var scene: Node = (load("res://assets/siege/X-S04.glb") as PackedScene).instantiate()
		var n := MeshInstance3D.new(); n.mesh = (scene.get_node("intact/ladder") as MeshInstance3D).mesh; n.material_override = CastleView.material("H"); scene.free()
		add_child(n); _ladders.append(n)
	for i in _ladders.size():
		var o := i * 7
		_ladders[i].visible = o < l.size()
		if o >= l.size(): continue
		var foot := Vector3(l[o], l[o + 1], l[o + 2]); var up := Vector3(l[o + 3], l[o + 4], l[o + 5]) - foot
		var wall := Vector3(up.x, 0, up.z).normalized(); var a := lerpf(PI - .04, atan2(up.y, Vector2(up.x, up.z).length()), l[o + 6])
		var along := wall * cos(a) + Vector3.UP * sin(a); var side := wall.cross(Vector3.UP)
		_ladders[i].transform = Transform3D(Basis(side, along * (up.length() + .35) / LADDER, side.cross(along)), foot + Vector3(0, .1, 0))

func _process(dt: float) -> void:
	_lean(); _next -= dt
	if _next <= 0.0: _next = .15; _break()
	var state := _sim.gates()
	for k: int in _gates:
		var g: Dictionary = _gates[k]
		if not g.whole: continue
		if state[k * 3] <= 0.0:
			g.whole = false; g.view.shatter(0, g.view.global_position + Vector3(0, 2, 3), 6.0); continue
		if state[k * 3] < .5 and g.view.pieces[0].state == "intact": g.view.set_state(0, "damaged")
		var open := move_toward(g.open, state[k * 3 + 1], dt * 1.4)
		if open != g.open:
			g.open = open
			for h in g.hinges: h[0].rotation.y = h[1] * smoothstep(0, 1, open)
