shader_type spatial;
// Trim sheet with team tint in its alpha (1 - 0.8 * tint), baked shadows in vertex colour, lights in a glow map.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D glow : source_color, filter_linear_mipmap, repeat_enable;
uniform float glow_strength = 2.0;
uniform float wet = 0.0;
uniform float snow = 0.0;
instance uniform float loose = 0.0; // broken stone in the open: the shade baked inside the building no longer holds
// Earth and moss at the foot of the walls; grime 0: none (gallery, engines). The maps come from world_view.gd.
uniform float grime = 0.0;
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform float map_size = 512.0;
uniform vec3 soil = vec3(0.110, 0.074, 0.044);
uniform vec3 moss = vec3(0.060, 0.098, 0.026);
uniform float green = 1.0; // nothing grows on the walls of the dead
varying vec4 at; // place in the world, and metres over the ground
uniform vec3 tint : source_color = vec3(1.0); // old stone of ruins in a forest
instance uniform vec3 team : source_color = vec3(0.15, 0.35, 0.82);

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	at.xyz = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	cloud = cloud_over(at.xyz);
	at.w = grime > 0.0 ? at.y - textureLod(height_map, (at.xz / 4.0 + 0.5) / (map_size / 4.0 + 1.0), 0.0).r : 99.0;
}

void fragment() {
	vec4 t = texture(atlas, UV);
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	ALBEDO = mix(t.rgb, team * (0.35 + 1.5 * l), (1.0 - t.a) / 0.8) * mix(COLOR.rgb, vec3(0.92), loose) * tint;
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	if (at.w < 5.5 && grime > 0.0) {
		vec3 n = texture(noise_map, vec2(at.x + at.z, at.y * 1.6 + at.x - at.z) / 19.0).rgb;
		float k = grime * (1.0 - loose);
		float foot = 1.0 - smoothstep(0.1, 1.0 + 3.6 * smoothstep(0.38, 0.62, n.b), at.w + 2.2 * (l - 0.35));
		ALBEDO = mix(ALBEDO, soil * (0.45 + 1.3 * l), 0.70 * k * foot);
		float grown = smoothstep(0.45, 0.54, n.g * 0.6 + n.b * 0.4 + 0.10 * up + 0.28 * (0.35 - l)) * (1.0 - smoothstep(1.2, 5.5, at.w));
		ALBEDO = mix(ALBEDO, moss * (0.6 + 1.7 * l), 0.72 * k * green * grown);
	}
	ALBEDO *= 1.0 - 0.35 * wet;
	ALBEDO = mix(ALBEDO, vec3(0.80, 0.85, 0.92), snow * smoothstep(0.35, 0.75, up + 0.25 * l) * COLOR.g);
	NORMAL_MAP = texture(bumps, UV).rgb;
	NORMAL_MAP_DEPTH = 0.8;
	EMISSION = texture(glow, UV).rgb * glow_strength + t.rgb * vec3(1.0, 0.45, 0.18) * (1.0 - COLOR.a) * 5.0; // firelight in towers is baked in the alpha
	ROUGHNESS = 0.9 - 0.35 * wet;
	SPECULAR = 0.25;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
