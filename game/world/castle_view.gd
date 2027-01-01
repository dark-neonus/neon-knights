class_name CastleView extends Node3D
## Reference loader: places the pieces of a layout, switches their state and throws their chunks.
static var _scenes := {}
static var _mats := {}
static var _ground := {} # what the foot of the walls needs to know of the land; empty: clean walls
static var _meta := {}
var pieces: Array[Dictionary] = []  # {id, node, state}
var team := Color(0.15, 0.35, 0.82)
var _flying: Array[Dictionary] = []

static func meta() -> Dictionary:
	if _meta.is_empty():
		_meta = Assets.list("buildings"); _meta.merge(Assets.list("machines"))
	return _meta

static func material(race: String) -> ShaderMaterial:
	if not _mats.has(race):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/building.gdshader")
		for k in [["atlas", "atlas_"], ["bumps", "normal_"], ["glow", "glow_"]]:
			m.set_shader_parameter(k[0], load(Assets.dir(race + "-B") + k[1] + race + ".png"))
		_mats[race] = m; _soil(race)
	return _mats[race]

## Earth and moss at the foot of all walls, by the land they stand on. Empty: none.
static func stand_on(ground: Dictionary) -> void:
	_ground = ground
	for race: String in _mats: _soil(race)

static func _soil(race: String) -> void:
	var m: ShaderMaterial = _mats[race]
	for k: String in _ground: m.set_shader_parameter(k, _ground[k])
	m.set_shader_parameter("grime", 1.0 if _ground else 0.0); m.set_shader_parameter("green", 0.0 if race == "N" else 1.0)
	if not _ground: m.set_shader_parameter("height_map", null); m.set_shader_parameter("noise_map", null)

## race "" keeps the layout's own race; "H", "N" or "E" rebuilds the same castle in another style.
func load_layout(path: String, race := "") -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	for p in data.pieces:
		add_piece((race if race else String(p.id).left(1)) + String(p.id).substr(1), Vector3(p.pos[0], p.pos[1], p.pos[2]), p.yaw)

func add_piece(id: String, pos: Vector3, yaw := 0.0) -> int:
	if not _scenes.has(id):
		_scenes[id] = load(Assets.model(id))
	var n: Node3D = _scenes[id].instantiate()
	n.position = pos
	n.rotation_degrees.y = yaw
	add_child(n)
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		m.material_override = material("H" if id.begins_with("X-") else id.left(1))
		m.set_instance_shader_parameter("team", team)
	pieces.append({id = id, node = n, state = ""})
	set_state(pieces.size() - 1, "intact")
	return pieces.size() - 1

## state: "intact", "damaged", "rubble" or "" to hide everything. No effects.
func set_state(i: int, state: String) -> void:
	pieces[i].state = state
	for n: Node3D in pieces[i].node.get_children(): n.visible = n.name == state

func has_state(i: int, state: String) -> bool:
	return pieces[i].node.has_node(state)

## Damage of a model without a cracked version.
static var _soot: StandardMaterial3D
func scar(i: int) -> void:
	if not _soot:
		_soot = StandardMaterial3D.new(); _soot.albedo_color = Color(0, 0, 0, .35); _soot.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; _soot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for m: MeshInstance3D in pieces[i].node.find_children("*", "MeshInstance3D", true, false): m.material_overlay = _soot

## A model without a rubble version goes: a heap of stones stays on the ground at height `ground`. `live`: it falls now.
func crumble(i: int, ground: float, live: bool) -> void:
	var size: Array = meta()[pieces[i].id].size
	var node: Node3D = pieces[i].node
	if live: _topple(i, node.global_position + node.global_basis.z, ground)
	node.visible = false; pieces[i].state = "rubble"
	var at := node.global_position
	var wide := Vector2(minf(size[0] * node.scale.x, 24.0), minf(size[2] * node.scale.z, 24.0))
	var heap := Heap.make(wide, clampf(size[1] * .14, .3, 3.5), String(pieces[i].id).left(1))
	add_child(heap); heap.global_position = Vector3(at.x, ground, at.z); heap.global_rotation.y = node.global_rotation.y
	if not live: return
	_dust(Vector3(at.x, ground, at.z), [wide.x, minf(size[1], 30.0), wide.y])
	for n in clampi(int(size[0] * size[1] / 25.0), 3, 24):
		var f := MeshInstance3D.new(); f.mesh = heap.multimesh.mesh; f.scale = Vector3.ONE * randf_range(.5, 1.4)
		add_child(f)
		f.global_position = Vector3(at.x, ground, at.z) + Vector3(randf_range(-.5, .5) * wide.x, randf_range(1.0, maxf(size[1] * .8, 2.0)), randf_range(-.5, .5) * wide.y)
		_flying.append({node = f, v = Vector3(randf_range(-3, 3), randf_range(-1, 3), randf_range(-3, 3)), spin = Vector3(randf_range(-2, 2), randf_range(-1, 1), randf_range(-2, 2)), life = randf_range(3.0, 4.5), r = .5, floor = ground})

## Turns a piece to rubble; its chunks fly away from `from`, bounce once or twice and sink.
func shatter(i: int, from: Vector3, power := 7.0) -> void:
	_topple(i, from, 0.0)
	set_state(i, "rubble")
	for m: MeshInstance3D in pieces[i].node.get_node("rubble").find_children("*", "MeshInstance3D", true, false) if pieces[i].node.has_node("rubble") else []: m.set_instance_shader_parameter("loose", .6)
	var chunks: Node = pieces[i].node.get_node_or_null("chunks")
	for c: MeshInstance3D in chunks.get_children() if chunks else []: # small pieces only fall to dust
		var f: MeshInstance3D = c.duplicate()
		add_child(f)
		f.global_transform = c.global_transform
		f.material_override = c.material_override
		f.set_instance_shader_parameter("team", team); f.set_instance_shader_parameter("loose", .85)
		var d := f.global_position - from
		var v := d.normalized() * power * randf_range(0.5, 1.2) / (1.0 + d.length() * 0.12)
		v.y = absf(v.y) * 0.6 + randf_range(0.5, 3.5)
		_flying.append({node = f, v = v, spin = Vector3(randf_range(-2, 2), randf_range(-1, 1), randf_range(-2, 2)), life = randf_range(3.0, 4.5), r = f.get_aabb().size.length() * 0.22})
	_dust(pieces[i].node.global_position, meta()[pieces[i].id].size)

## What stood there goes down with a roar: the whole body leans outwards and sinks into its own dust.
const SINK := 2.1 # seconds for a tower; low things are quicker
var _sinking: Array = [] # {node, t, long, high, lean, from}
func _topple(i: int, from: Vector3, ground: float) -> void:
	var node: Node3D = pieces[i].node; var size: Array = meta()[pieces[i].id].size; var high: float = size[1] * node.scale.y
	var body := node.get_node_or_null("damaged") as Node3D
	if not body: body = node.get_node_or_null("intact")
	if not body or high < 5.0: return
	var b: Node3D = body.duplicate(); add_child(b); b.global_transform = body.global_transform; b.visible = true
	for m: MeshInstance3D in b.find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("team", team)
	var away := node.global_position - from; away.y = 0.0
	_sinking.append({node = b, t = 0.0, long = SINK * clampf(sqrt(high / 25.0), .55, 1.3), high = high, lean = -Vector3.UP.cross(away.normalized()) if away.length() > .1 else Vector3.RIGHT, from = b.global_transform, wide = [size[0] * node.scale.x, high, size[2] * node.scale.z], puffs = 0})

func _sink(dt: float) -> void:
	for s in _sinking:
		s.t += dt; var k: float = minf(s.t / s.long, 1.0); var q := k * k
		var n: Node3D = s.node; var f: Transform3D = s.from
		var shake := Vector3(sin(s.t * 47.0), 0, cos(s.t * 39.0)) * .10 * (1.0 - k)
		n.global_transform = Transform3D(Basis(s.lean, .20 * q) * f.basis, f.origin + shake - Vector3(0, s.high * 1.05 * q, 0))
		if s.puffs < 3 and k > .22 * (s.puffs + 1): s.puffs += 1; _dust(f.origin, s.wide)
		if k >= 1.0: n.queue_free()
	_sinking = _sinking.filter(func(s: Dictionary) -> bool: return s.t < s.long)

func _process(dt: float) -> void:
	if _sinking: _sink(dt)
	for f in _flying:
		var n: MeshInstance3D = f.node
		f.life -= dt
		f.v.y -= 12.0 * dt
		n.position += f.v * dt
		if f.spin.length() > .05: n.rotate(f.spin.normalized(), f.spin.length() * dt)
		var low: float = f.r + f.get("floor", 0.0)
		if n.position.y < low and f.v.y < 0.0 and f.life > 1.0:
			n.position.y = low
			f.v *= Vector3(0.45, -0.22, 0.45)
			f.spin *= 0.4
		elif f.life < 1.0:
			f.v = Vector3(0, -1.2, 0)
		if f.life < 0.0:
			n.queue_free()
	_flying = _flying.filter(func(f): return f.life >= 0.0)

## One for all clouds: made anew, its shader was compiled at the first fallen wall and held up that frame.
static var _quad: QuadMesh
static func _puff() -> QuadMesh:
	if _quad: return _quad
	var q := QuadMesh.new()
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	g.gradient = Gradient.new()
	g.gradient.set_color(0, Color(1, 1, 1, 0.55))
	g.gradient.set_color(1, Color(1, 1, 1, 0))
	m.albedo_texture = g
	q.material = m
	q.size = Vector2(3.5, 3.5)
	_quad = q
	return q

func _dust(at: Vector3, size: Array) -> void:
	var p := CPUParticles3D.new()
	p.mesh = _puff()
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(size[0] * .5 + 2.0, size[1] * .25, size[2] * .5 + 5.0) # out of the walls, not only inside them
	var big := clampf(size[1] / 14.0, 1.0, 2.6) # a tower raises more than a hut
	p.amount = int(34 * big)
	p.lifetime = 2.6 + .7 * big
	p.one_shot = true
	p.explosiveness = 0.9
	p.direction = Vector3.UP
	p.spread = 80.0
	p.gravity = Vector3(0, -0.4, 0)
	p.initial_velocity_min = 1.0
	p.initial_velocity_max = 4.0
	p.damping_min = 1.0
	p.damping_max = 2.0
	p.scale_amount_min = 0.9 * big
	p.scale_amount_max = 2.9 * big
	var fade := Gradient.new()
	fade.set_color(0, Color(0.72, 0.66, 0.58, 0.8))
	fade.set_color(1, Color(0.72, 0.66, 0.58, 0.0))
	p.color_ramp = fade
	add_child(p); p.global_position = at + Vector3(0, size[1] * 0.25, 0) # `at` is a place in the world, this node stands at the piece
	p.finished.connect(p.queue_free)
	p.emitting = true
