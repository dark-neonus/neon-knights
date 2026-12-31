extends Node3D
## Fire on the field (burning arrows, grass, trees; rules in sim/fire.rs) and what a battle leaves until its end: scorched
## ground, arrows stuck in it, broken shields and blades. Every kind is one MultiMesh of a fixed size, the oldest give way.
const FLAMES := 420 # tongues of fire at once
const LIGHTS := 5 # clusters of fire that ask for a real light, nearest first
const ARROWS := 600
const LITTER := 160 # shields, and as many blades
const HIDE := 80.0 # traces farther away are not drawn
const METRES := 1.5 # one dot of the char map
const WARM := Color(1.0, 0.52, 0.18)

var _flames := MultiMesh.new()
var _stuck: MultiMesh
var _shields: MultiMesh
var _blades: MultiMesh
var _next := [0, 0, 0]
var _char: Image
var _tex: ImageTexture
var _per_metre := 1.0
var _wait := 0.0
var _time := 0.0

func _ready() -> void:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/flame.gdshader")
	var q := QuadMesh.new(); q.center_offset = Vector3(0, .5, 0); q.material = m
	_flames.transform_format = MultiMesh.TRANSFORM_3D; _flames.mesh = q; _flames.instance_count = FLAMES; _flames.visible_instance_count = 0
	_show(_flames)

func _show(mm: MultiMesh) -> void:
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mm.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); add_child(n)

## A small plain thing that lies about. The box of a whole kind is the map, so each one is hidden by the shader when far.
func _thing(mesh: Mesh, colour: Color, count: int) -> MultiMesh:
	var s := Shader.new()
	s.code = "shader_type spatial; render_mode cull_disabled; uniform vec3 tone : source_color; uniform float far; void vertex() { if (distance(MODEL_MATRIX[3].xyz, CAMERA_POSITION_WORLD) > far) { VERTEX = vec3(0.0); } } void fragment() { ALBEDO = tone; ROUGHNESS = 1.0; SPECULAR = 0.1; }"
	var m := ShaderMaterial.new(); m.shader = s; m.set_shader_parameter("tone", colour); m.set_shader_parameter("far", HIDE)
	var a := ArrayMesh.new(); a.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0)); a.surface_set_material(0, m)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = a; mm.instance_count = count; mm.visible_instance_count = 0
	_show(mm)
	return mm

func build(sim: BattleSim) -> void:
	var shaft := BoxMesh.new(); shaft.size = Vector3(.035, .035, .75)
	_stuck = _thing(shaft, Color(.22, .15, .08), ARROWS)
	var disc := CylinderMesh.new(); disc.top_radius = .36; disc.bottom_radius = .36; disc.height = .05; disc.radial_segments = 7; disc.rings = 0
	_shields = _thing(disc, Color(.20, .13, .08), LITTER)
	var blade := BoxMesh.new(); blade.size = Vector3(.08, .03, .85)
	_blades = _thing(blade, Color(.20, .20, .21), LITTER)
	var side := clampi(int(sim.map_size() / METRES), 256, 1024)
	_per_metre = side / sim.map_size()
	_char = Image.create_empty(side, side, false, Image.FORMAT_RG8); _tex = ImageTexture.create_from_image(_char)
	RenderingServer.global_shader_parameter_set("char_map", _tex); RenderingServer.global_shader_parameter_set("char_scale", 1.0 / sim.map_size())

func _exit_tree() -> void: RenderingServer.global_shader_parameter_set("char_scale", 0.0)

func _put(mm: MultiMesh, k: int, t: Transform3D) -> void:
	mm.set_instance_transform(_next[k], t); mm.visible_instance_count = maxi(mm.visible_instance_count, _next[k] + 1); _next[k] = (_next[k] + 1) % mm.instance_count

## A man of this kind has fallen: what he drops stays.
func fallen(sim: BattleSim, at: Vector3, kind: int) -> void:
	if not kind in [0, 1, 4, 5, 7, 11, 12] or randf() > .6: return
	var p := at + Vector3(randf_range(-1.1, 1.1), 0, randf_range(-1.1, 1.1)); p.y = sim.floor(p.x, at.y + .5, p.z)
	var yaw := Basis(Vector3.UP, randf() * TAU)
	if kind in [0, 1, 4] and randf() < .55: _put(_shields, 1, Transform3D(yaw * Basis(Vector3.RIGHT, randf_range(-.25, .25)), p + Vector3(0, .07, 0)))
	else: _put(_blades, 2, Transform3D(yaw, p + Vector3(0, .04, 0)))

## Blackens the ground (red), or a tree (green), around a place.
func _burn(at: Vector3, wide: float, tree: bool, strength: float) -> bool:
	var changed := false; var c := Vector2(at.x, at.z) * _per_metre; var r := wide * _per_metre
	for y in range(maxi(0, int(c.y - r)), mini(_char.get_height(), int(c.y + r) + 1)):
		for x in range(maxi(0, int(c.x - r)), mini(_char.get_width(), int(c.x + r) + 1)):
			var v := clampf((1.0 - Vector2(x + .5, y + .5).distance_to(c) / r) * 2.0, 0.0, 1.0) * strength
			var was := _char.get_pixel(x, y); var now := was
			if tree: now.g = maxf(was.g, v)
			else: now.r = maxf(was.r, v)
			if now.r - was.r > .03 or now.g - was.g > .03: _char.set_pixel(x, y, now); changed = true
	return changed

func draw(sim: BattleSim, effects: Effects, eye: Vector3, f: float, dt: float) -> void:
	_time += dt; _wait -= dt
	var stuck := sim.stuck_arrows()
	for i in range(0, stuck.size(), 6):
		var way := Vector3(stuck[i + 3], stuck[i + 4], stuck[i + 5]).normalized()
		if way.length_squared() < .5: continue
		var b := Basis.looking_at(way, Vector3.UP if absf(way.y) < .98 else Vector3.RIGHT)
		_put(_stuck, 0, Transform3D(b, Vector3(stuck[i], stuck[i + 1], stuck[i + 2]) - way * .22))
	var paint := _wait <= 0.0; var changed := false
	if paint:
		var fires := sim.blazes()
		for i in range(0, fires.size(), 5):
			var kind := int(fires[i + 4])
			changed = _burn(Vector3(fires[i], fires[i + 1], fires[i + 2]), [1.9, 0.9, 3.5][kind], kind == 2, minf(1.0, fires[i + 3] * 1.6)) or changed
	var lights := sim.draw_blazes(_flames, eye, f, _time)
	for i in range(0, lights.size(), 5):
		var at := Vector3(lights[i], lights[i + 1], lights[i + 2]); var flick := 1. + .10 * sin(_time * 11. + at.x) * sin(_time * 6.3 + at.z)
		if i < LIGHTS * 5: effects.fire.add(at, WARM, lights[i + 3] * flick, lights[i + 4], .8)
		else: effects.fire.glow(Vector3(at.x, sim.floor(at.x, at.y, at.z) + .1, at.z), WARM * (.10 * lights[i + 3] * flick * effects.fire.dark), 8.)
	if paint:
		_wait = .5
		if changed: _tex.update(_char)
