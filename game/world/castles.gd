class_name Castles extends Node3D
## Draws the castles listed by the simulation: equal pieces share one MultiMesh per part of the castle, with a plainer version further off and one for a whole quarter of the castle far away; the gates have moving doors.
const LETTER := {"human": "H", "elf": "E", "necropolis": "N"}
const COLOURS := [Color(.10, .33, .85), Color(.78, .10, .10)]
const PART := 80.0
const QUARTER := 220.0
const NEAR := 150.0 # metres to the middle of a part, up to which every detail is drawn
const SOFT := 30.0 # metres over which one version melts into the next
static var detail := 1.0 # the film camera asks for more
const FAR := 265.0 # from here to the middle of a quarter its plainest version is enough
const SMALL := ["D05", "D08", "D09", "D10", "D11", "D17", "D18", "D20", "D21", "D22"] # not drawn at all far away
## Pieces that have no model of their own yet.
const INSTEAD := {"N-D06": ["N-B17", Vector3.ONE]}
const LADDER := 8.46 # metres of the model
var _sim: BattleSim
var _walls := {} # number of the piece -> {places: [[MultiMesh, place in it]], id, p, view}
var _state := PackedFloat32Array()
var _next := 0.0
var _ladders: Array[Node3D] = []
var _lit: Array[OmniLight3D] = [] # the lamps of the great buildings
var _gates := {} # number -> {view, hinges, open, whole}

## Lights inside the great buildings: place, colour, reach.
const LAMPS := {
	"N": [[Vector3(0, 6, 1), 34.0], [Vector3(0, 10, -12.5), 48.0], [Vector3(-22, 5, -13), 34.0], [Vector3(22, 5, -13), 34.0], [Vector3(-6, 35, -16), 34.0]],
	"H": [[Vector3(0, 5, 17), 32.0], [Vector3(0, 10, 4), 44.0], [Vector3(0, 9, -9), 40.0], [Vector3(0, 22, -2.8), 32.0]],
	"E": [[Vector3(0, 6, 18), 44.0], [Vector3(14, 90, 0), 36.0], [Vector3(-14, 90, 0), 36.0], [Vector3(0, 36, 18), 36.0]]}
const GLOW := {"N": Color(1, .42, .22), "H": Color(1, .74, .42), "E": Color(1, .80, .45)}

## By day the wide lamps are turned down, so that sunlit walls keep their colour.
func night(share: float) -> void:
	for o in _lit: o.light_energy = o.get_meta("power") * lerpf(.4, 1.0, clampf(share, 0.0, 1.0))

func _lamps(race: String, p: Dictionary) -> void:
	for l: Array in LAMPS[race]:
		var o := OmniLight3D.new(); o.light_color = GLOW[race]; o.light_energy = 3.0 if race == "N" else 1.6; o.set_meta("power", o.light_energy); _lit.append(o); o.omni_range = l[1]; o.omni_attenuation = .8; o.light_specular = .2
		o.distance_fade_enabled = true; o.distance_fade_begin = 90; o.distance_fade_length = 40
		o.position = p.pos + Basis(Vector3.UP, deg_to_rad(p.yaw)) * (l[0] * p.scale); add_child(o)

func build(sim: BattleSim, races: Array) -> void:
	_sim = sim
	var quarters := {}
	var number := -1
	for p: Dictionary in sim.castle_pieces():
		number += 1
		var id: String = LETTER[races[p.team]] + "-" + p.id
		if p.gate >= 0: _doors(id, p); continue
		if p.id == "B18": _lamps(id.left(1), p)
		if INSTEAD.has(id): p.scale *= INSTEAD[id][1]; id = INSTEAD[id][0]
		var key := [id, p.team, Vector2i(floori(p.pos.x / QUARTER), floori(p.pos.z / QUARTER))]
		if not quarters.has(key): quarters[key] = []
		quarters[key].append([number, p])
		if not p.id in ["D14", "D15", "D16"]: _walls[number] = {places = [], id = id, p = p, view = null, gone = false}
	var known := {} # the player walks on what he sees
	for key: Array in quarters:
		var id: String = key[0]; var all: Array = quarters[key]
		if not known.has(id):
			known[id] = true
			if not id.right(3) in ["D14", "D15", "D16", "D21"]: sim.add_shape(id, _mesh(id).get_faces())
		var far: MultiMeshInstance3D = null
		if not id.right(3) in SMALL:
			far = _draw(id, key[1], all, Vector3((key[2].x + .5) * QUARTER, all[0][1].pos.y, (key[2].y + .5) * QUARTER), "lod2")
			far.visibility_range_begin = FAR * detail; far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var parts := {}
		for q: Array in all:
			var at := Vector2i(floori(q[1].pos.x / PART), floori(q[1].pos.z / PART))
			if not parts.has(at): parts[at] = []
			parts[at].append(q)
		for at: Vector2i in parts:
			var middle := Vector3((at.x + .5) * PART, parts[at][0][1].pos.y, (at.y + .5) * PART)
			var plain := _mesh(id, "lod1") != _mesh(id)
			for lod in (["intact", "lod1"] if plain else ["intact"]):
				var n := _draw(id, key[1], parts[at], middle, lod)
				if lod == "lod1": n.visibility_range_begin = NEAR * detail
				elif plain: n.visibility_range_end = NEAR * detail + SOFT; n.visibility_range_end_margin = SOFT; n.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
				if far: n.visibility_parent = n.get_path_to(far)
				elif not (plain and lod == "intact"): n.visibility_range_end = FAR * detail
	sim.close_shapes()

## Many equal pieces around a middle, drawn at once.
func _draw(id: String, team: int, all: Array, middle: Vector3, lod: String) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _mesh(id, lod); mm.instance_count = all.size()
	for i in all.size():
		var p: Dictionary = all[i][1]
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, deg_to_rad(p.yaw)) * Basis.from_scale(p.scale), p.pos - middle))
		if _walls.has(all[i][0]): _walls[all[i][0]].places.append([mm, i])
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.position = middle; n.material_override = CastleView.material(id.left(1))
	n.set_instance_shader_parameter("team", COLOURS[team]); add_child(n)
	return n

static var _meshes := {}
## The mesh of a piece; plainer versions fall back to the next better one.
static func _mesh(id: String, lod := "intact") -> Mesh:
	if not _meshes.has(id):
		if not CastleView._scenes.has(id): CastleView._scenes[id] = load(Assets.model(id)) # kept: the first crack in a wall needs it
		var scene: Node = CastleView._scenes[id].instantiate()
		var n := scene.find_child("intact", true, false)
		var m: MeshInstance3D = n if n is MeshInstance3D else n.find_children("*", "MeshInstance3D", true, false)[0]
		var all := {intact = m.mesh}
		for k in ["lod1", "lod2"]: all[k] = (scene.get_node(k) as MeshInstance3D).mesh if scene.has_node(k) else all["intact" if k == "lod1" else "lod1"]
		_meshes[id] = all
		scene.free()
	return _meshes[id][lod]

func _doors(id: String, p: Dictionary) -> void:
	var v := CastleView.new(); v.team = COLOURS[p.team]; v.position = p.pos; v.rotation_degrees.y = p.yaw; v.scale = p.scale; add_child(v)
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

## Everything that cracks and falls. What had fallen before the battle was loaded lies there at once.
func _break() -> void:
	var now := _sim.walls()
	if now == _state: return
	for k: int in _walls:
		var w: Dictionary = _walls[k]; var old: float = _state[k] if _state else 1.0
		if now[k] >= .65 or now[k] == old or w.gone: continue
		if not w.view:
			var v := CastleView.new(); v.team = COLOURS[w.p.team]; v.position = w.p.pos; v.rotation_degrees.y = w.p.yaw; add_child(v)
			v.add_piece(w.id, Vector3.ZERO); v.pieces[0].node.scale = w.p.scale; w.view = v
			if v.has_state(0, "damaged"): v.set_state(0, "damaged")
			else: v.scar(0) # no cracked model: the piece turns darker
			for q: Array in w.places: q[0].set_instance_transform(q[1], Transform3D(Basis.from_scale(Vector3.ONE * .0001), Vector3(0, -500, 0)))
		if now[k] <= 0.0:
			w.gone = true
			var from: Vector3 = w.p.pos + Basis(Vector3.UP, deg_to_rad(w.p.yaw)) * Vector3(0, 6, 7)
			if w.view.has_state(0, "rubble"):
				if _state: w.view.shatter(0, from, 10.0)
				else: w.view.set_state(0, "rubble")
			else:
				w.view.crumble(0, _sim.height(w.p.pos.x, w.p.pos.z), _state.size() > 0)
	_state = now

func _lean() -> void:
	var l := _sim.ladders()
	while _ladders.size() < l.size() / 7:
		if not CastleView._scenes.has("X-S04"): CastleView._scenes["X-S04"] = load("res://assets/shared/machines/X-S04.glb") # or every new ladder reads the file again
		var scene: Node = CastleView._scenes["X-S04"].instantiate()
		var n := MeshInstance3D.new(); n.mesh = (scene.get_node("intact/ladder") as MeshInstance3D).mesh; n.material_override = CastleView.material("H"); scene.free()
		var upper := n.duplicate(); upper.position.y = LADDER; n.add_child(upper) # two lengths reach the top of a wall
		add_child(n); _ladders.append(n)
	for i in _ladders.size():
		var o := i * 7
		_ladders[i].visible = o < l.size()
		if o >= l.size(): continue
		var foot := Vector3(l[o], l[o + 1], l[o + 2]); var up := Vector3(l[o + 3], l[o + 4], l[o + 5]) - foot
		var wall := Vector3(up.x, 0, up.z).normalized(); var a := lerpf(PI - .04, atan2(up.y, Vector2(up.x, up.z).length()), l[o + 6])
		var along := wall * cos(a) + Vector3.UP * sin(a); var side := wall.cross(Vector3.UP)
		_ladders[i].transform = Transform3D(Basis(side, along * (up.length() + .35) / LADDER / 2.0, side.cross(along)), foot + Vector3(0, .1, 0))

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
