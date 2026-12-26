class_name EnginesView extends Node3D
## Draws catapults, trebuchets and rams with their moving parts, and the stones in the air.
const IDS := ["X-S01", "X-S02", "X-S03"]
const STEP := 11 # numbers per engine, see `engines` in lib.rs
var sim: BattleSim
var _views: Array[CastleView] = []
var _parts: Array[Dictionary] = []
var _stones := MultiMesh.new()

func _ready() -> void:
	var ball := SphereMesh.new(); ball.radius = .42; ball.height = .8; ball.radial_segments = 9; ball.rings = 5
	var m := StandardMaterial3D.new(); m.albedo_color = Color(.36, .34, .32); m.roughness = 1.0; ball.material = m
	_stones.transform_format = MultiMesh.TRANSFORM_3D; _stones.mesh = ball; _stones.instance_count = 32; _stones.visible_instance_count = 0
	var n := MultiMeshInstance3D.new(); n.multimesh = _stones; n.custom_aabb = AABB(Vector3(0, -50, 0), Vector3(2100, 600, 2100)); add_child(n)

func draw(f: float) -> void:
	var e := sim.engines()
	while _views.size() * STEP < e.size(): _add(e, _views.size() * STEP)
	for i in _views.size(): _place(i, e, i * STEP)
	var s := sim.stones(f); _stones.visible_instance_count = mini(s.size(), 32)
	for i in _stones.visible_instance_count: _stones.set_instance_transform(i, Transform3D(Basis(Vector3(1, .3, 0).normalized(), s[i].x + s[i].z), s[i]))

func _add(e: PackedFloat32Array, o: int) -> void:
	var v := CastleView.new(); v.team = Castles.COLOURS[int(e[o + 1])]; add_child(v); v.add_piece(IDS[int(e[o])], Vector3.ZERO)
	var parts := {}
	for state in ["intact", "damaged"]: # both have the same moving parts
		for n: Node3D in v.pieces[0].node.get_node(state).find_children("*", "Node3D", true, false):
			var id := String(n.name).trim_suffix("_damaged").rstrip("0123456789."); if not parts.has(id): parts[id] = []
			parts[id].append([n, n.position, n.rotation])
	v.position = Vector3(e[o + 2], e[o + 3], e[o + 4]); _views.append(v); _parts.append(parts)
	if e[o + 6] <= 0.0: v.set_state(0, "rubble")

func _turn(i: int, part: String, angle: float) -> void:
	for p: Array in _parts[i].get(part, []): p[0].rotation.x = p[2].x + angle

func _place(i: int, e: PackedFloat32Array, o: int) -> void:
	var v := _views[i]; var health := e[o + 6]; var state: String = v.pieces[0].state
	if state == "rubble": return
	if health <= 0.0: v.shatter(0, v.global_position + Vector3(0, 1, 0), 5.0); return
	if health < .5 and state == "intact": v.set_state(0, "damaged")
	v.position = v.position.lerp(Vector3(e[o + 2], e[o + 3], e[o + 4]), .3)
	var x := .8; var a := Vector3(sin(e[o + 5]), 0, cos(e[o + 5])) # lies along the slope
	a.y = clampf((sim.height(v.position.x + a.x * x, v.position.z + a.z * x) - sim.height(v.position.x - a.x * x, v.position.z - a.z * x)) / (2 * x), -.35, .35)
	v.basis = v.basis.orthonormalized().slerp(Basis.looking_at(-a.normalized()), .3)
	var t := e[o + 7]; var load := e[o + 8]
	match int(e[o]):
		0:
			var k := 1.0 - pow(1.0 - clampf(t / .25, 0, 1), 2) if t < .8 else smoothstep(.12, .8, load) # flies up, is wound back while it is loaded
			_turn(i, "arm", deg_to_rad(82) * k); _turn(i, "winch", k * TAU * 4); _show(i, "load", t > .8 and load < .12)
		1:
			var k := smoothstep(0, 1, clampf(t / .95, 0, 1)) if t < 2.0 else smoothstep(.10, .85, load)
			var swing := sin(maxf(t - .9, 0) * 4) * .12 * exp(-maxf(t - .9, 0)) if t < 4.0 else 0.0
			var arm := deg_to_rad(150) * k + swing
			_turn(i, "arm", arm); _turn(i, "counterweight", -arm); _turn(i, "sling", deg_to_rad(150) * k if t < 2.0 else 0.0); _show(i, "load", t < .8 or load < .1)
		2:
			var z := 0.0
			if t < .2: z = -1.1 * smoothstep(0, .2, t)
			elif t < .38: z = lerpf(-1.1, .7, pow((t - .2) / .18, 2))
			elif t < 1.4: z = .7 * (1 - smoothstep(.38, 1.4, t))
			for p: Array in _parts[i].get("ram", []): p[0].position = p[1] + Vector3(0, 1 - cos(asin(z / 1.15)), z)
			_turn(i, "ropes", -asin(clampf(z, -.9, .9)))
	var r := .68 if int(e[o]) == 2 else .6
	for w in ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]: _turn(i, w, e[o + 9] / r)

func _show(i: int, part: String, on: bool) -> void:
	for p: Array in _parts[i].get(part, []): p[0].visible = on
