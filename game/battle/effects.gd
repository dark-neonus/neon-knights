class_name Effects extends Node3D
## Short particle bursts for hits, kept in a pool.
const RING := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled;
uniform vec3 colour : source_color;
uniform float power = 1.0;
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p); float a = atan(p.y, p.x);
	float k = smoothstep(0.62, 0.90, r + 0.03 * sin(a * 9.0) + 0.02 * sin(a * 23.0)) * (1.0 - smoothstep(0.92, 1.0, r));
	ALBEDO = colour * k * power * 1.6;
}
"""
var _pool := {}
var _turn := {}

func _ready() -> void:
	_make("blood", 18, Color(.36, .012, .012), 3.2, .022, .55)
	_make("spark", 16, Color(1.0, .72, .3), 5.0, .025, .3, true)
	_make("dust", 12, Color(.50, .43, .33, .5), 1.4, .28, .9)
	_make("ember", 40, Color(1.0, .42, .08), 9.0, .035, .8, true)
	_make("earth", 34, Color(.24, .18, .11), 8.0, .06, .9)
	_make("ice", 46, Color(.72, .88, 1.0), 17.0, .05, .85, true, 16)
	_make("vine", 46, Color(.16, .46, .10), 17.0, .06, .85, false, 16)
	_make("fear", 46, Color(.62, .45, .95), 17.0, .07, .85, true, 16)
	_make("wood", 10, Color(.45, .31, .18), 3.4, .045, .6)

func _make(kind: String, n: int, c: Color, speed: float, size: float, life: float, glow := false, cone := 75.0) -> void:
	var m := ParticleProcessMaterial.new(); m.direction = Vector3.UP; m.spread = cone; m.initial_velocity_min = speed * .35; m.initial_velocity_max = speed
	if cone < 75: m.direction = Vector3(0, .06, 1); m.initial_velocity_min = speed * .5; m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; m.emission_sphere_radius = .4
	m.gravity = Vector3(0, -2 if cone < 75 else -9 if kind != "dust" else .4, 0); m.scale_min = .5; m.scale_max = 1.5; m.color = c
	var fade := Curve.new(); fade.add_point(Vector2(0, 1)); fade.add_point(Vector2(1, 0)); var ct := CurveTexture.new(); ct.curve = fade; m.scale_curve = ct
	var q: PrimitiveMesh = BoxMesh.new() if kind == "wood" else SphereMesh.new()
	if q is SphereMesh: q.radius = size; q.height = size * 2; q.radial_segments = 8 if kind == "dust" else 5; q.rings = 4 if kind == "dust" else 2
	else: q.size = Vector3.ONE * size
	var mat := StandardMaterial3D.new(); mat.vertex_color_use_as_albedo = true; mat.roughness = .7
	if c.a < 1: mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if glow: mat.emission_enabled = true; mat.emission = c; mat.emission_energy_multiplier = 4.0
	q.material = mat
	_pool[kind] = []; _turn[kind] = 0
	for i in 14:
		var p := GPUParticles3D.new(); p.amount = n; p.lifetime = life; p.one_shot = true; p.explosiveness = 1.0; p.emitting = false; p.process_material = m; p.draw_pass_1 = q
		p.visibility_aabb = AABB(Vector3.ONE * -16, Vector3.ONE * 32) if cone < 75 else AABB(Vector3.ONE * -4, Vector3.ONE * 8); p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p); _pool[kind].append(p)

func burst(kind: String, pos: Vector3) -> void:
	var p: GPUParticles3D = _pool[kind][_turn[kind]]
	_turn[kind] = (_turn[kind] + 1) % _pool[kind].size()
	p.position = pos; p.restart(); p.emitting = true

## Breath of ice, vines or fear along a direction.
func chill(pos: Vector3, yaw: float, race: String) -> void:
	var kind: String = {"human": "ice", "elf": "vine", "necropolis": "fear"}[race]
	var p: GPUParticles3D = _pool[kind][_turn[kind]]; _turn[kind] = (_turn[kind] + 1) % _pool[kind].size()
	p.position = pos + Vector3(sin(yaw), 1.6, cos(yaw)); p.rotation.y = yaw; p.restart(); p.emitting = true
	for d in [4.0, 8.0, 12.0]: _ring(pos + Vector3(sin(yaw) * d, .3, cos(yaw) * d), 1.2 + d * .32, {"human": Color(.5, .8, 1), "elf": Color(.3, .8, .2), "necropolis": Color(.6, .35, 1)}[race], .35 + d * .04)

## Ring of thrown earth that runs outwards over the ground.
func wave(pos: Vector3, radius: float) -> void:
	burst("earth", pos + Vector3(0, .2, 0)); burst("dust", pos + Vector3(0, .3, 0))
	for i in 7: burst("dust", pos + Vector3(sin(i * .9) * radius * .6, .3, cos(i * .9) * radius * .6))
	_ring(pos + Vector3(0, .35, 0), radius, Color(1.0, .86, .55), .45)

func blast(pos: Vector3, radius: float, race := "human") -> void:
	burst("ember", pos + Vector3(0, .5, 0))
	for i in 5: burst("ember", pos + Vector3(sin(i * 1.26), .3, cos(i * 1.26)) * Vector3(radius * .55, 1, radius * .55))
	burst("earth", pos + Vector3(0, .2, 0))
	var ball := Fireball.new(.6, true); ball.race = race; ball.fade = .6; ball.position = pos + Vector3(0, .7, 0); add_child(ball)
	var t := create_tween().set_parallel()
	t.tween_property(ball, "scale", Vector3.ONE * radius * .8, .22).set_ease(Tween.EASE_OUT)
	t.tween_property(ball, "fade", 0.0, .42)
	t.chain().tween_callback(ball.queue_free)
	_ring(pos + Vector3(0, .3, 0), radius * 1.25, Fireball.HUES[race][3], .4)

func _ring(pos: Vector3, radius: float, c: Color, time: float) -> void:
	var q := QuadMesh.new(); q.size = Vector2(2, 2); q.orientation = PlaneMesh.FACE_Y
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = RING; m.set_shader_parameter("colour", c)
	q.material = m
	var n := MeshInstance3D.new(); n.mesh = q; n.position = pos; n.scale = Vector3.ONE * .3; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)
	var t := create_tween().set_parallel()
	t.tween_property(n, "scale", Vector3(radius, 1, radius), time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.tween_method(func(v: float): m.set_shader_parameter("power", v), 1.0, 0.0, time)
	t.chain().tween_callback(n.queue_free)
