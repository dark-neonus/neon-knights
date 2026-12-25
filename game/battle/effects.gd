class_name Effects extends Node3D
## Short particle bursts for hits, kept in a pool.
var _pool := {}
var _turn := {}

func _ready() -> void:
	_make("blood", 14, Color(.42, .02, .02), 3.2, .05, .55)
	_make("spark", 16, Color(1.0, .72, .3), 5.0, .025, .3, true)
	_make("dust", 12, Color(.50, .43, .33, .5), 1.4, .28, .9)
	_make("wood", 10, Color(.45, .31, .18), 3.4, .045, .6)

func _make(kind: String, n: int, c: Color, speed: float, size: float, life: float, glow := false) -> void:
	var m := ParticleProcessMaterial.new(); m.direction = Vector3.UP; m.spread = 75; m.initial_velocity_min = speed * .35; m.initial_velocity_max = speed
	m.gravity = Vector3(0, -9 if kind != "dust" else .4, 0); m.scale_min = .5; m.scale_max = 1.5; m.color = c
	var fade := Curve.new(); fade.add_point(Vector2(0, 1)); fade.add_point(Vector2(1, 0)); var ct := CurveTexture.new(); ct.curve = fade; m.scale_curve = ct
	var q: PrimitiveMesh = SphereMesh.new() if kind == "dust" else BoxMesh.new()
	if q is SphereMesh: q.radius = size; q.height = size * 2; q.radial_segments = 8; q.rings = 4
	else: q.size = Vector3.ONE * size
	var mat := StandardMaterial3D.new(); mat.vertex_color_use_as_albedo = true; mat.roughness = .7
	if c.a < 1: mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if glow: mat.emission_enabled = true; mat.emission = c; mat.emission_energy_multiplier = 4.0
	q.material = mat
	_pool[kind] = []; _turn[kind] = 0
	for i in 14:
		var p := GPUParticles3D.new(); p.amount = n; p.lifetime = life; p.one_shot = true; p.explosiveness = 1.0; p.emitting = false; p.process_material = m; p.draw_pass_1 = q
		p.visibility_aabb = AABB(Vector3.ONE * -4, Vector3.ONE * 8); p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p); _pool[kind].append(p)

func burst(kind: String, pos: Vector3) -> void:
	var p: GPUParticles3D = _pool[kind][_turn[kind]]
	_turn[kind] = (_turn[kind] + 1) % _pool[kind].size()
	p.position = pos; p.restart(); p.emitting = true
