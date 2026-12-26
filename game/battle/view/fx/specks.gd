extends MultiMeshInstance3D
## Every spark, puff, drop and splinter of the battle in one draw call. A speck is written once when it is born;
## where it is later follows from its age in the shader. The oldest give way when there are too many.
enum { SPARK, GLOW, FIRE, SMOKE, DROP, SHARD, WISP, LEAF }
const MOST := 6000
const CODE := """
shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://shaders/fire.gdshaderinc"
uniform float now;
uniform sampler2D marks : filter_linear_mipmap;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
varying flat vec4 look; // kind, share of its life, heat, seed
varying flat vec3 tone;
varying vec3 eye;
void vertex() {
	vec3 v0 = MODEL_MATRIX[0].xyz; vec3 a = MODEL_MATRIX[1].xyz; vec3 b = MODEL_MATRIX[2].xyz;
	float age = now - INSTANCE_CUSTOM.x; float u = age / max(INSTANCE_CUSTOM.y, 0.001);
	int kind = int(b.z + 0.5); tone = COLOR.rgb; look = vec4(b.z, u, INSTANCE_CUSTOM.z, b.y);
	vec3 at = MODEL_MATRIX[3].xyz + v0 * (1.0 - exp(-a.z * age)) / a.z + vec3(0.0, 0.5 * b.x * age * age, 0.0);
	vec3 v = v0 * exp(-a.z * age) + vec3(0.0, b.x * age, 0.0);
	float size = mix(a.x, a.y, 1.0 - (1.0 - u) * (1.0 - u));
	vec3 c = (VIEW_MATRIX * vec4(at, 1.0)).xyz; vec2 q = UV * 2.0 - 1.0; q.y = -q.y;
	if (kind == 0 || kind == 4) {
		vec3 d = mat3(VIEW_MATRIX) * v; vec2 way = d.xy - c.xy * (d.z / min(c.z, -0.1)); float l = length(way);
		way = l > 0.001 ? way / l : vec2(0.0, 1.0);
		c.xy += way * q.y * size * (1.0 + min(l * (kind == 0 ? 0.55 : 0.22), 9.0)) + vec2(-way.y, way.x) * q.x * size;
	} else {
		float s = b.y * 6.28 + age * (fract(b.y * 7.7) - 0.5) * (kind == 5 || kind == 7 ? 14.0 : 0.9);
		c.xy += mat2(vec2(cos(s), sin(s)), vec2(-sin(s), cos(s))) * q * size;
	}
	VERTEX = c; NORMAL = vec3(0.0, 0.0, 1.0); eye = c;
	POSITION = u < 0.0 || u > 1.0 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECTION_MATRIX * vec4(c, 1.0);
}
void fragment() {
	int kind = int(look.x + 0.5); float u = look.y; vec2 p = UV * 2.0 - 1.0; float r = length(p); vec3 add = vec3(0.0); vec3 c = tone; float a = 0.0;
	vec2 tile = (vec2(mod(floor(look.w * 16.0), 4.0), 2.0) + clamp(UV, 0.01, 0.99)) * 0.25;
	float day = clamp(dot(world_above, vec3(0.33)) * 1.1, 0.22, 1.0);
	float z = textureLod(depth_map, SCREEN_UV, 0.0).r; vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); q.xyz /= q.w;
	float soft = clamp((eye.z - q.z) * 1.6, 0.0, 1.0) * clamp(-eye.z * 0.9 - 0.25, 0.0, 1.0);
	if (kind == 0) { float k = max(0.0, 1.0 - p.x * p.x) * smoothstep(1.0, 0.2, abs(p.y)); add = mix(tone, vec3(1.0), k * k * 0.5) * k * look.z * (1.0 - u * u); }
	else if (kind == 1) { float k = max(0.0, 1.0 - r); add = tone * k * k * k * look.z * (1.0 - u) * soft; }
	else if (kind == 2) { // burns from white through its own colour to smoke
		vec4 m = texture(marks, tile); float n = m.r * (0.55 + 0.9 * fire_noise(p * 3.0 + vec2(look.w * 40.0, -u * 3.0)));
		a = smoothstep(u * 0.85, u * 0.85 + 0.22, n) * soft; float t = clamp((1.0 - u * 1.45) * 1.25 - (1.0 - m.g) * 0.7, 0.0, 1.0);
		add = (mix(tone * 0.35, tone, smoothstep(0.0, 0.4, t)) + vec3(1.0, 0.75, 0.4) * pow(t, 3.0) * 1.2) * t * look.z * a; c = vec3(0.035, 0.03, 0.03) * (0.6 + m.g) * day; a *= 0.9 * smoothstep(1.0, 0.55, u);
	}
	else if (kind == 3) { vec4 m = texture(marks, tile); a = clamp(m.r * 1.5 - u * 0.4, 0.0, 1.0) * look.z * smoothstep(0.0, 0.08, u) * smoothstep(1.0, 0.35, u) * soft; c = tone * (0.35 + 0.9 * m.g) * day; }
	else if (kind == 4) { a = smoothstep(1.0, 0.7, r); c = tone * day * (0.75 + 1.4 * smoothstep(0.5, 0.0, length(p - vec2(-0.3, 0.2)))); }
	else if (kind == 5) { float k = abs(p.x) * 2.1 + abs(p.y); a = smoothstep(1.0, 0.9, k) * smoothstep(1.0, 0.8, u); c = tone * day * (0.55 + 0.6 * step(0.0, p.x)) ; add = tone * look.z * a * smoothstep(0.6, 1.0, k); }
	else if (kind == 6) { float w = fire_noise(vec2(p.x * 2.0 + look.w * 30.0, p.y * 1.5 + u * 3.0)); float k = max(0.0, 1.0 - length(p + vec2((w - 0.5) * 1.3, 0.0))); add = tone * k * k * look.z * smoothstep(0.0, 0.15, u) * (1.0 - u) * soft; }
	else { vec4 m = texture(marks, vec2(0.75 + UV.x * 0.25, 0.75 + UV.y * 0.25)); a = m.r * smoothstep(1.0, 0.8, u); c = tone * m.g * day; add = tone * look.z * a; }
	if (a > 0.003) c = through_fog(c, normalize((INV_VIEW_MATRIX * vec4(eye, 0.0)).xyz), length(q.xyz), z <= 0.0, CAMERA_POSITION_WORLD.y);
	ALBEDO = max(c, vec3(0.0)) * a + add; ALPHA = a; PREMUL_ALPHA_FACTOR = 1.0;
}
"""
var now := 0.
var _next := 0
var _mat := ShaderMaterial.new()


func _init() -> void:
	_mat.shader = Shader.new(); _mat.shader.code = CODE; _mat.set_shader_parameter("marks", preload("res://battle/view/fx/marks.png")); _mat.render_priority = 1
	var q := QuadMesh.new(); q.size = Vector2.ONE; q.material = _mat
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.use_colors = true; multimesh.use_custom_data = true; multimesh.mesh = q; multimesh.instance_count = MOST
	for i in MOST: multimesh.set_instance_custom_data(i, Color(-99, .01, 0, 0))
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(dt: float) -> void:
	now += dt; _mat.set_shader_parameter("now", now)


## size: from birth to end; heat: brightness of what glows, cover of smoke.
func add(kind: int, at: Vector3, v: Vector3, c: Color, life: float, size: float, end: float, drag := 1., pull := 0., heat := 1., wait := 0.) -> void:
	multimesh.set_instance_transform(_next, Transform3D(v, Vector3(size, end, maxf(drag, .01)), Vector3(pull, randf(), kind), at))
	multimesh.set_instance_color(_next, c); multimesh.set_instance_custom_data(_next, Color(now + wait, life, heat, 0))
	_next = (_next + 1) % MOST
