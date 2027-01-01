shader_type spatial;
render_mode cull_disabled;
// A crest on a waving cloth, see `_crest` in world_props.gd; it waves like prop.gdshader.
uniform sampler2D pic : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	float t = TIME * 3.0 + MODEL_MATRIX[3].x + MODEL_MATRIX[3].z;
	VERTEX.z += UV2.x * (0.30 * sin(t - VERTEX.x * 2.6) + 0.10 * sin(t * 2.3 - VERTEX.x * 5.0 + VERTEX.y * 2.0));
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}
void fragment() {
	vec4 t = texture(pic, UV);
	ALBEDO = t.rgb * 0.8; ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = 0.45; ROUGHNESS = 0.92; SPECULAR = 0.18;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
