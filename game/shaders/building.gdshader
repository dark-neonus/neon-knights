shader_type spatial;
// Trim sheet with team tint in its alpha (1 - 0.8 * tint), baked shadows in vertex colour, lights in a glow map.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D glow : source_color, filter_linear_mipmap, repeat_enable;
uniform float glow_strength = 2.0;
uniform float wet = 0.0;
uniform float snow = 0.0;
instance uniform float loose = 0.0; // broken stone in the open: the shade baked inside the building no longer holds
uniform vec3 tint : source_color = vec3(1.0); // old stone of ruins in a forest
instance uniform vec3 team : source_color = vec3(0.15, 0.35, 0.82);

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec4 t = texture(atlas, UV);
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	ALBEDO = mix(t.rgb, team * (0.35 + 1.5 * l), (1.0 - t.a) / 0.8) * mix(COLOR.rgb, vec3(0.92), loose) * tint;
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	ALBEDO *= 1.0 - 0.35 * wet;
	ALBEDO = mix(ALBEDO, vec3(0.80, 0.85, 0.92), snow * smoothstep(0.35, 0.75, up + 0.25 * l) * COLOR.g);
	NORMAL_MAP = texture(bumps, UV).rgb;
	NORMAL_MAP_DEPTH = 0.8;
	EMISSION = texture(glow, UV).rgb * glow_strength + t.rgb * vec3(1.0, 0.45, 0.18) * (1.0 - COLOR.a) * 5.0; // firelight in towers is baked in the alpha
	ROUGHNESS = 0.9 - 0.35 * wet;
	SPECULAR = 0.25;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
