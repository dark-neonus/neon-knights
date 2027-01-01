class_name StoneGate extends Node3D
## A gate of the story (sim/ember.rs): a broken ring of standing stones about a swirl of light, in the colour of the people whose Ember burns in it.
const EMBER := {"human": Color(1, .45, .1), "elf": Color(.55, 1, .75), "necropolis": Color(.2, 1, .35)}
const PORTAL := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 tint : source_color; uniform float power = 0.0;
float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p);
	if (r > 1.0) discard;
	float a = TIME * 0.25 + 2.6 * (1.0 - r); vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * p;
	float s = n(q * 3.0 + TIME * 0.11) * 0.6 + n(q * 7.0 - TIME * 0.17) * 0.4;
	float e = smoothstep(1.0, 0.82, r);
	ALBEDO = tint * (0.22 + 1.1 * s * s + 0.3 * smoothstep(0.55, 0.95, r));
	ALPHA = clamp((0.45 + 0.65 * s * s + 0.2 * smoothstep(0.55, 0.95, r)) * e * power, 0.0, 0.93);
}
"""


var _t := 0.0
var _portal: ShaderMaterial
var _rune: StandardMaterial3D
var _spark: StandardMaterial3D
var _lamps: Array[OmniLight3D] = []
var _sparks: CPUParticles3D
var _colour := Color(1, .45, .1)
var _now := 0.0 # how bright it burns
var want := 0.0 # how bright it should
var pulse := 0.0 # somebody steps out

## `ground`: height of the land at x, z of the world, or none for a gate on a plain. `size`: metres above the ground.
func raise(ground: Callable, size: float, colour: Color, marks := 41) -> void:
	_colour = colour
	var R: float = size / 1.46
	var centre := Vector3(0, R * .34, 0)
	var rng := RandomNumberGenerator.new(); rng.seed = marks
	var stones := SurfaceTool.new(); stones.begin(Mesh.PRIMITIVE_TRIANGLES)
	var runes := SurfaceTool.new(); runes.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 11
	for i: int in count:
		var a: float = TAU * float(i) / float(count) + PI * .5 + rng.randf_range(-.04, .04)
		if i == 1: continue # the break in the ring
		var at: Vector3 = centre + Vector3(cos(a), sin(a), 0) * R
		if at.y < -R * .3: continue
		var dim := Vector3(TAU * R / count * rng.randf_range(1.0, 1.12), R * rng.randf_range(.25, .34), R * rng.randf_range(.2, .28))
		var place := Transform3D(Basis.from_euler(Vector3(0, rng.randf_range(-.08, .08), a - PI * .5 + rng.randf_range(-.07, .07))), at + Vector3(0, 0, rng.randf_range(-.03, .03) * R))
		stones.append_from(_rock(dim, rng), 0, place)
		for side: float in [-1.0, 1.0]:
			for k: int in 4:
				var box := BoxMesh.new(); box.size = Vector3(dim.y * .06, dim.y * rng.randf_range(.18, .42), dim.z * .08)
				var bar := Transform3D(Basis(Vector3(0, 0, 1), float(rng.randi_range(-2, 2)) * PI / 5.0), Vector3(rng.randf_range(-.16, .16) * dim.y, rng.randf_range(-.14, .14) * dim.y, side * dim.z * .56))
				runes.append_from(box, 0, place * bar)
	for i: int in 7: # the fallen stone and some rubble at the foot
		var big: float = R * (.26 if i == 0 else rng.randf_range(.07, .14))
		var sx: float = rng.randf_range(.82, 1.25) * R * (1.0 if i % 2 == 0 else -1.0)
		var sz: float = rng.randf_range(.12, .34) * R * (1.0 if i % 3 != 0 else -1.0)
		var w: Vector3 = transform * Vector3(sx, 0, sz)
		var y: float = float(ground.call(w.x, w.z)) - position.y if ground.is_valid() else 0.0
		stones.append_from(_rock(Vector3(big * 1.5, big * .7, big), rng), 0, Transform3D(Basis.from_euler(Vector3(rng.randf_range(-.3, .3), rng.randf() * TAU, rng.randf_range(-.3, .3))), Vector3(sx, y + big * .12, sz)))
	var stone := ShaderMaterial.new(); stone.shader = load("res://shaders/gate_stone.gdshader"); stone.set_shader_parameter("ground_tex", load("res://assets/shared/props/X-P20_ground.webp"))
	stone.set_shader_parameter("near_tex", load("res://assets/shared/props/X-P21_near.webp")); stone.set_shader_parameter("noise_map", _noise())
	_rune = StandardMaterial3D.new(); _rune.albedo_color = Color(.07, .07, .08); _rune.emission_enabled = true
	for part: Array in [[stones, stone], [runes, _rune]]:
		var node := MeshInstance3D.new(); node.mesh = (part[0] as SurfaceTool).commit(); node.material_override = part[1]; add_child(node)
	var disc := MeshInstance3D.new(); var quad := QuadMesh.new(); quad.size = Vector2.ONE * R * 1.78; disc.mesh = quad
	var shader := Shader.new(); shader.code = PORTAL; _portal = ShaderMaterial.new(); _portal.shader = shader
	disc.material_override = _portal; disc.position = centre; disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(disc)
	for side: float in [-1.0, 1.0]:
		var lamp := OmniLight3D.new(); lamp.omni_range = size * 2.0; lamp.omni_attenuation = 1.1; lamp.position = centre + Vector3(0, R * .1, side * R * .5)
		lamp.distance_fade_enabled = true; lamp.distance_fade_begin = 160; lamp.distance_fade_length = 60; add_child(lamp); _lamps.append(lamp)
	_sparks = CPUParticles3D.new(); var dot := SphereMesh.new(); dot.radius = size * .004; dot.height = size * .008; dot.radial_segments = 4; dot.rings = 2
	_spark = StandardMaterial3D.new(); _spark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; dot.material = _spark
	_sparks.mesh = dot; _sparks.amount = 50; _sparks.lifetime = 6.0; _sparks.preprocess = 6.0; _sparks.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_sparks.emission_box_extents = Vector3(R * .7, R * .55, R * .2); _sparks.direction = Vector3.UP; _sparks.spread = 70.0; _sparks.gravity = Vector3(0, .12, 0)
	_sparks.initial_velocity_min = .2; _sparks.initial_velocity_max = .9; _sparks.position = centre; add_child(_sparks)
	paint(colour); _show(_level(0.0))

func paint(c: Color) -> void:
	_colour = c; _portal.set_shader_parameter("tint", c); _rune.emission = c; _spark.albedo_color = c.lightened(.3)
	for lamp: OmniLight3D in _lamps: lamp.light_color = c

static var _spots: ImageTexture
static func _noise() -> ImageTexture:
	if not _spots:
		var f := FastNoiseLite.new(); f.seed = 9; f.frequency = .02; f.fractal_octaves = 4
		var img := f.get_seamless_image(128, 128); img.convert(Image.FORMAT_RGB8); img.generate_mipmaps(); _spots = ImageTexture.create_from_image(img)
	return _spots

func _rock(dim: Vector3, rng: RandomNumberGenerator) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	var key: int = rng.randi()
	var grey: float = rng.randf_range(.27, .37)
	var n := 3
	for axis: int in 3:
		for sign: int in [-1, 1]:
			for i: int in n:
				for j: int in n:
					var q: Array[Vector3] = []
					for o: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
						var v := Vector3.ZERO
						v[axis] = .5 * sign
						v[(axis + 1) % 3] = float(i + o.x) / n - .5
						v[(axis + 2) % 3] = float(j + o.y) / n - .5
						var h: int = hash([key, Vector3i((v * 60.0).round())])
						var jit := Vector3(float(h % 101), float((h / 101) % 101), float((h / 10201) % 101)) / 100.0 - Vector3.ONE * .5
						var edge: int = int(absf(v.x) > .49) + int(absf(v.y) > .49) + int(absf(v.z) > .49)
						q.append((v * (1.0 - .07 * (edge - 1)) + jit * .15) * dim)
					var order: Array = [0, 1, 2, 0, 2, 3] if sign < 0 else [0, 2, 1, 0, 3, 2]
					var shade: float = grey * rng.randf_range(.95, 1.05)
					var colour := Color(shade, shade, shade * 1.06)
					if not (axis == 1 and sign > 0 and rng.randf() < .7): rng.randf() # keeps the shapes of the stones; moss is the shader's
					for k: int in order:
						st.set_color(colour)
						st.add_vertex(q[k])
	st.generate_normals()
	return st.commit()


func _level(dt: float) -> float:
	_now = move_toward(_now, want, dt * .7); pulse = maxf(pulse - dt * 1.4, 0.0)
	return _now * (1.0 + .5 * pulse)

func _show(k: float) -> void:
	var flicker: float = 1.0 + .06 * sin(_t * 3.1) + .04 * sin(_t * 7.7)
	_portal.set_shader_parameter("power", k)
	_rune.emission_energy_multiplier = 2.2 * k * flicker
	for lamp: OmniLight3D in _lamps: lamp.light_energy = 2.6 * k * flicker; lamp.visible = k > .01
	_sparks.visible = k > .05

func _process(dt: float) -> void:
	_t += dt; _show(_level(dt))
