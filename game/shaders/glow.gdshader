shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
// Card facing the camera at a fire. smoke = 0: warm halo, 1: thin smoke, 2: broad low mist. Drawn so that it survives the fog pass.
#include "fog.gdshaderinc"
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec4 air; uniform vec4 mist; uniform vec3 fog_colour; uniform vec3 fog_above;
uniform float smoke = 0.0;
uniform float strength = 1.0;
uniform vec3 colour = vec3(1.0, 0.42, 0.10);
varying float seed;

void vertex() {
	seed = fract(MODEL_MATRIX[3].x * 0.37 + MODEL_MATRIX[3].z * 0.21);
	vec4 c = MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0);
	vec3 up = smoke > 0.5 ? (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz : vec3(0.0, 1.0, 0.0);
	vec3 v = c.xyz + vec3(1.0, 0.0, 0.0) * VERTEX.x * length(MODEL_MATRIX[0].xyz) + up * VERTEX.y * length(MODEL_MATRIX[1].xyz);
	if (smoke < 0.5) v += normalize(-c.xyz) * min(0.8, -c.z * 0.5);
	POSITION = PROJECTION_MATRIX * vec4(v, 1.0);
	VERTEX = v;
}

void fragment() {
	float z = textureLod(depth_map, SCREEN_UV, 0.0).r;
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float d = length(q.xyz / q.w);
	vec3 ray = normalize((INV_VIEW_MATRIX * vec4(VERTEX, 0.0)).xyz);
	float f = fog_amount(d, ray, CAMERA_POSITION_WORLD.y, z <= 0.0, air, mist);
	float soft = clamp((d - length(VERTEX)) * 1.2 + 0.6, 0.0, 1.0);
	float a;
	vec3 c = colour;
	if (smoke > 1.5) {
		vec2 r = (UV - 0.5) * 2.0;
		float n = texture(noise_map, vec2(UV.x * 0.35 + seed + TIME * 0.006, UV.y * 0.16 + seed * 3.0 - TIME * 0.004)).r;
		a = smoothstep(0.30, 0.62, n) * smoothstep(1.0, 0.25, length(r)) * strength * smoothstep(3.0, 14.0, length(VERTEX));
		soft = clamp((d - length(VERTEX)) * 0.22, 0.0, 1.0);
	} else if (smoke > 0.5) {
		float h = 1.0 - UV.y;
		float n = texture(noise_map, vec2(UV.x * 0.22 + seed + 0.05 * sin(TIME * 0.6 + h * 5.0), UV.y * 0.30 + TIME * 0.055)).r;
		float x = abs(UV.x - 0.5 - 0.18 * h * sin(TIME * 0.35 + seed * 9.0 + h * 2.5));
		a = smoothstep(0.42, 0.68, n) * (1.0 - smoothstep(0.03 + 0.22 * h, 0.10 + 0.38 * h, x)) * smoothstep(0.0, 0.12, h) * (1.0 - h) * strength;
	} else {
		float r = length(UV - 0.5) * 2.0;
		a = (0.55 * pow(max(1.0 - r, 0.0), 2.2) + 0.65 * pow(max(1.0 - r * 2.6, 0.0), 2.0)) * strength * (0.88 + 0.12 * sin(TIME * 9.0 + seed * 40.0) * sin(TIME * 5.3 + seed * 17.0));
		c = mix(c, colour.b > colour.r ? vec3(0.8, 1.3, 1.5) : vec3(1.6, 1.0, 0.45), pow(max(1.0 - r * 3.0, 0.0), 1.5));
	}
	ALBEDO = (c - fog_tint(ray, fog_colour, fog_above, air) * f) / max(1.0 - f, 0.03);
	ALPHA = clamp(a, 0.0, 1.0) * soft;
}
