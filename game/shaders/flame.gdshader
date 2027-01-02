shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Tongues of fire on cards that stand upright and turn to the eye: torches, camp fires, burning men, tails of fireballs.
#include "fire.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform float fade = 1.0;
instance uniform vec4 tint = vec4(0.0); // another colour of fire, and how much of it
varying flat float who;
varying vec3 out_way;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	who = fract(o.x * 0.37 + o.z * 0.71) * 17.0 + float(INSTANCE_ID % 64) * 3.7;
	vec3 to = INV_VIEW_MATRIX[3].xyz - o;
	vec3 z = normalize(vec3(to.x, 0.001, to.z));
	vec3 v = o + cross(vec3(0, 1, 0), z) * VERTEX.x * length(MODEL_MATRIX[0]) + vec3(0, 1, 0) * VERTEX.y * length(MODEL_MATRIX[1]);
	out_way = v - INV_VIEW_MATRIX[3].xyz;
	VERTEX = (VIEW_MATRIX * vec4(v, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
void fragment() {
	vec4 f = tongue(vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y), who, TIME);
	f.rgb = mix(f.rgb, tint.rgb * tint.rgb * (0.55 + 0.55 * f.g) + 0.30 * smoothstep(0.9, 1.7, f.g), tint.a);
	float z = textureLod(depth_map, SCREEN_UV, 0.0).r;
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	ALBEDO = through_fog(f.rgb, normalize(out_way), length(q.xyz / q.w), z <= 0.0, CAMERA_POSITION_WORLD.y);
	ALPHA = clamp(f.a * fade, 0.0, 1.0);
}
