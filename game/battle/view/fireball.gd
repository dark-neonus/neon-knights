class_name Fireball extends Node3D
## Ball of flames: in the hero's hand, in flight, and as the burst.
const CODE := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled;
uniform float fade = 1.0;
#include "res://shaders/fire.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
float hash(vec3 p) { p = fract(mod(p, 289.0) * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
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
	float z = textureLod(depth_map, SCREEN_UV, 0.0).r;
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	ALBEDO = through_fog(mix(c, hot, smoothstep(0.45, 0.85, k)) * 1.7, normalize((INV_VIEW_MATRIX * vec4(VERTEX, 0.0)).xyz), length(q.xyz / q.w), z <= 0.0, CAMERA_POSITION_WORLD.y);
	ALPHA = clamp(smoothstep(0.02, 0.4, k) * min(1.0, fade * (1.1 + n) - (1.0 - fade) * n), 0.0, 1.0);
}
"""
## Fire of each people: common fire, the sun of the elves, soul fire.
const HUES := {"human": [Vector3(.75, .06, .005), Vector3(1, .32, .03), Vector3(1, .86, .45), Color(1, .5, .15)], "elf": [Vector3(.75, .30, .01), Vector3(1, .70, .10), Vector3(1, 1, .72), Color(1, .8, .35)],
	"necropolis": [Vector3(.01, .28, .16), Vector3(.06, .95, .42), Vector3(.75, 1, .85), Color(.25, 1, .55)]}
var race := "human":
	set(v):
		if v == race: return
		race = v
		for m: ShaderMaterial in [_mat, _tail]:
			for i in 3: m.set_shader_parameter(["deep", "middle", "hot"][i], HUES[v][i])
		if _light: _light.light_color = HUES[v][3]
var fade := 1.0:
	set(v):
		fade = v; _mat.set_shader_parameter("fade", v); _tail.set_shader_parameter("fade", v)
		if _light: _light.light_energy = 5.0 * v
var _mat := ShaderMaterial.new()
var _tail := ShaderMaterial.new() # tongues that rise from the ball, or trail behind it in flight
var _light: OmniLight3D
static var _shader: Shader
static var _held: Array[Shader] = [] # the same two, drawn in the front of the depth range like the hand around them

## Light of the fire in a hand.
func glow(energy: float) -> void:
	if _light: _light.light_energy = energy
## How far the flame rises above the ball.
func tongue(k: float) -> void:
	_up.visible = k > .05; _up.scale = Vector3(1, k, 1)
var _up: MeshInstance3D

func _init(radius: float, light := false, held := false) -> void:
	if not _shader: _shader = Shader.new(); _shader.code = CODE
	if held and not _held:
		var near := " POSITION.z = mix(POSITION.w, POSITION.z, 0.25);"
		for code: String in [CODE.replace("TIME * 6.0, 0.0)); }", "TIME * 6.0, 0.0)); POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);" + near + " }"), load("res://shaders/flame.gdshader").code.replace("POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);", "POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);" + near).replace("\"fire.gdshaderinc", "\"res://shaders/fire.gdshaderinc")]:
			var s := Shader.new(); s.code = code; _held.append(s)
	_mat.shader = _held[0] if held else _shader
	var s := SphereMesh.new(); s.radius = radius; s.height = radius * 2; s.radial_segments = 20; s.rings = 12; s.material = _mat
	var m := MeshInstance3D.new(); m.mesh = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	_tail.shader = _held[1] if held else load("res://shaders/flame.gdshader")
	var q := QuadMesh.new(); q.size = Vector2(radius * 2.6, radius * 4.2); q.center_offset = Vector3(0, radius * 1.5, 0); q.material = _tail
	var up := MeshInstance3D.new(); _up = up; up.mesh = q; up.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(up)
	if light: # what it leaves behind on its way
		var p := GPUParticles3D.new(); p.amount = 22; p.lifetime = .45; p.local_coords = false; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var w := ParticleProcessMaterial.new(); w.direction = Vector3.UP; w.spread = 30; w.initial_velocity_min = .4; w.initial_velocity_max = 1.6; w.gravity = Vector3(0, 2.5, 0); w.scale_min = .35; w.scale_max = .8
		var thin := Curve.new(); thin.add_point(Vector2(0, 1)); thin.add_point(Vector2(1, .15)); var ct := CurveTexture.new(); ct.curve = thin; w.scale_curve = ct
		p.process_material = w; p.draw_pass_1 = q; p.visibility_aabb = AABB(Vector3.ONE * -20, Vector3.ONE * 40); add_child(p)
	if light: _light = OmniLight3D.new(); _light.light_color = Color(1, .5, .15); _light.light_energy = 5.0; _light.omni_range = 12; add_child(_light)
	if held: _light = OmniLight3D.new(); _light.light_color = HUES.human[3]; _light.light_energy = .3; _light.omni_range = 3.5; add_child(_light)
