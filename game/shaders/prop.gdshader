shader_type spatial;
render_mode cull_disabled;
// Solid things: rocks, trunks, far trees, camp goods. Colour = texture x vertex colour (if paint = 1).
// UV2.x = how much a vertex waves in the wind (banners, tent flaps).
uniform sampler2D tex : source_color, hint_default_white, filter_linear_mipmap;
uniform vec3 tint = vec3(1.0);
uniform float paint = 0.0;
uniform float grey = 0.0; // takes colour out of the texture
uniform float vary = 0.0; // brightness difference between instances
uniform vec3 turn = vec3(1.0); // colour change that some of the instances have
uniform float snow = 0.0;
uniform float wet = 0.0;
uniform float glow = 0.0;
uniform float leafy = 0.0; // far tree: snow lies on the whole crown
uniform float broad = 0.0; // far tree that turns to rust and gold in autumn, like foliage.gdshader
uniform float autumn = 0.0;
uniform float trunk = 0.0; // bark: darker towards the root
uniform float trunk_dark = 0.0;
varying vec3 tone;
varying float up;

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float r = fract(sin(dot(floor(o.xz), vec2(12.9, 78.2))) * 437.5);
	tone = tint * mix(vec3(1.0), COLOR.rgb, paint) * mix(vec3(1.0), turn, r * r * 0.8) * (1.0 + vary * (fract(r * 7.0) - 0.5));
	vec3 fall = mix(vec3(0.46, 0.085, 0.015), vec3(0.62, 0.30, 0.025), fract(r * 13.0)) * clamp(COLOR.g * 3.2, 0.35, 1.2);
	tone = mix(tone, fall, broad * autumn * smoothstep(0.12, 0.24, r) * step(COLOR.r * 1.02, COLOR.g));
	tone *= mix(1.0, (0.45 + 0.55 * smoothstep(0.0, 2.2, VERTEX.y)) * (1.0 - trunk_dark), trunk);
	float t = TIME * 3.0 + o.x + o.z;
	VERTEX.z += UV2.x * (0.30 * sin(t - VERTEX.x * 2.6) + 0.10 * sin(t * 2.3 - VERTEX.x * 5.0 + VERTEX.y * 2.0));
	up = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 c = texture(tex, UV).rgb;
	c = mix(c, vec3(dot(c, vec3(0.3, 0.59, 0.11))), grey) * tone;
	c *= 1.0 - 0.38 * wet;
	EMISSION = c * glow;
	ALBEDO = mix(c, vec3(0.82, 0.86, 0.92), snow * mix(smoothstep(0.42, 0.78, up), 0.85 * smoothstep(-0.55, 0.25, up), leafy) * (1.0 - min(glow, 1.0)));
	ROUGHNESS = mix(0.92, 0.75, wet);
	SPECULAR = 0.18;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
