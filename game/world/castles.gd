class_name Castles extends Node3D
## Draws the castles listed by the simulation: equal pieces share one MultiMesh per part of the castle; the gates have moving doors.
const LETTER := {"human": "H", "elf": "E", "necropolis": "N"}
const COLOURS := [Color(.10, .33, .85), Color(.78, .10, .10)]
const PART := 60.0
var _sim: BattleSim
var _gates := {} # number -> {view, hinges, open, whole}

func build(sim: BattleSim, races: Array) -> void:
	_sim = sim
	var groups := {}
	for p: Dictionary in sim.castle_pieces():
		var id: String = LETTER[races[p.team]] + "-" + p.id
		if p.gate >= 0: _doors(id, p); continue
		var at := Vector3(floorf(p.pos.x / PART) + .5, 0, floorf(p.pos.z / PART) + .5) * PART
		at.y = p.pos.y
		var key := [id, p.team, at]
		if not groups.has(key): groups[key] = []
		groups[key].append(Transform3D(Basis(Vector3.UP, deg_to_rad(p.yaw)) * Basis.from_scale(p.scale), p.pos - at))
	var known := {} # the player walks on what he sees
	for key in groups:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _mesh(key[0]); mm.instance_count = groups[key].size()
		for i in mm.instance_count: mm.set_instance_transform(i, groups[key][i])
		var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.position = key[2]; n.material_override = CastleView.material(key[0].left(1))
		n.set_instance_shader_parameter("team", COLOURS[key[1]]); add_child(n)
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

func _process(dt: float) -> void:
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
