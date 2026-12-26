class_name Fireball extends Node3D
## Ball of flames: in the hero's hand, in flight, and as the burst.
const CODE := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled;
uniform float fade = 1.0;
uniform vec3 deep = vec3(0.75, 0.06, 0.005);
uniform vec3 middle = vec3(1.0, 0.32, 0.03);
uniform vec3 hot = vec3(1.0, 0.86, 0.45);
float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9, 78.2, 37.7))) * 43758.5); }
float noise(vec3 p) {
	vec3 i = floor(p); vec3 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
varying vec3 at;
void vertex() { at = NORMAL; VERTEX *= 0.8 + 0.5 * noise(NORMAL * 2.5 - vec3(0.0, TIME * 6.0, 0.0)); }
void fragment() {
	float n = noise(at * 3.5 - vec3(0.0, TIME * 5.0, 0.0)) * 0.6 + noise(at * 8.0 - vec3(0.0, TIME * 9.0, 0.0)) * 0.4;
	float rim = abs(dot(NORMAL, VIEW));
	float k = clamp(rim * 1.35 - n * 0.6, 0.0, 1.0);
	vec3 c = mix(deep, middle, smoothstep(0.1, 0.45, k));
	ALBEDO = mix(c, hot, smoothstep(0.45, 0.85, k)) * 1.7;
	ALPHA = smoothstep(0.02, 0.4, k) * min(1.0, fade * (1.1 + n) - (1.0 - fade) * n);
}
"""
## Fire of each people: common fire, the sun of the elves, soul fire.
const HUES := {"human": [Vector3(.75, .06, .005), Vector3(1, .32, .03), Vector3(1, .86, .45), Color(1, .5, .15)], "elf": [Vector3(.75, .30, .01), Vector3(1, .70, .10), Vector3(1, 1, .72), Color(1, .8, .35)],
	"necropolis": [Vector3(.01, .28, .16), Vector3(.06, .95, .42), Vector3(.75, 1, .85), Color(.25, 1, .55)]}
var race := "human":
	set(v):
		if v == race: return
		race = v; for i in 3: _mat.set_shader_parameter(["deep", "middle", "hot"][i], HUES[v][i])
		if _light: _light.light_color = HUES[v][3]
var fade := 1.0:
	set(v):
		fade = v; _mat.set_shader_parameter("fade", v)
		if _light: _light.light_energy = 5.0 * v
var _mat := ShaderMaterial.new()
var _light: OmniLight3D
static var _shader: Shader

func _init(radius: float, light := false) -> void:
	if not _shader: _shader = Shader.new(); _shader.code = CODE
	_mat.shader = _shader
	var s := SphereMesh.new(); s.radius = radius; s.height = radius * 2; s.radial_segments = 20; s.rings = 12; s.material = _mat
	var m := MeshInstance3D.new(); m.mesh = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	if light: _light = OmniLight3D.new(); _light.light_color = Color(1, .5, .15); _light.light_energy = 5.0; _light.omni_range = 12; add_child(_light)
