shader_type spatial;
render_mode cull_disabled, specular_disabled;
#include "res://shaders/world.gdshaderinc"
// Leaves of trees, bushes and ferns: the texture gives the shape, the colour is painted by height and place.
uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform vec3 dark = vec3(0.05, 0.10, 0.02);
uniform vec3 light = vec3(0.20, 0.30, 0.05);
uniform vec3 other = vec3(0.34, 0.27, 0.04); // colour some of the plants turn to
uniform float base = 2.0; // crown from this height
uniform float top = 7.0;
uniform float autumn = 0.0; // broad leaves turn to rust and gold
uniform float sway = 1.0;
varying vec3 tone;
varying float white;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float r = fract(sin(dot(floor(o.xz), vec2(12.9, 78.2))) * 437.5);
	float h = clamp((VERTEX.y - base) / (top - base), 0.0, 1.0);
	vec3 w = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	tone = mix(dark, mix(light, other, r * r * 0.8), clamp(h * 0.65 + w.y * 0.3 + 0.12, 0.0, 1.0)) * (0.85 + 0.3 * fract(r * 7.0));
	vec3 fall = mix(vec3(0.46, 0.085, 0.015), vec3(0.62, 0.30, 0.025), fract(r * 13.0));
	tone = mix(tone, fall * (0.45 + 0.75 * h), autumn * smoothstep(0.12, 0.24, r) * step(0.05, light.r - light.b * 0.5));
	vec3 silver = mix(vec3(0.07, 0.15, 0.17), vec3(0.40, 0.52, 0.55), h);
	vec3 gold = mix(vec3(0.22, 0.13, 0.02), vec3(0.74, 0.50, 0.10), h);
	tone = mix(tone, r < 0.45 ? silver : (r < 0.75 ? gold : tone * vec3(0.7, 1.15, 1.2)), 0.8 * wonder(o.xz, r * 0.3 - 0.15));
	tone = mix(vec3(dot(tone, vec3(0.3, 0.6, 0.1))), tone, 0.72) * vec3(0.92, 0.80, 0.84); // the dusty greens of old leaves
	tone *= 0.45 + 0.55 * smoothstep(-0.1, 0.55, h + w.y * 0.25); // little light gets under the crown
	tone *= 1.0 - 0.35 * wet;
	white = snow * 0.92 * smoothstep(0.30, 0.75, w.y * 0.75 + h * 0.35 + 0.25 * (fract(VERTEX.x * 3.1 + VERTEX.z * 2.3) - 0.5));
	float s = VERTEX.y * 0.012 * sway;
	VERTEX.x += s * (sin(TIME * 1.1 + o.x * 0.3) + 0.4 * sin(TIME * 4.3 + VERTEX.z * 3.0 + VERTEX.y * 2.0));
	VERTEX.z += s * (0.7 * sin(TIME * 0.9 + o.z * 0.3) + 0.4 * sin(TIME * 3.7 + VERTEX.x * 3.0));
}

void fragment() {
	if (texture(tex, UV).a < 0.45) discard;
	ALBEDO = mix(tone, vec3(0.80, 0.85, 0.92), white);
	ROUGHNESS = 1.0;
	BACKLIGHT = tone * 0.5;
	// Same normal on both sides of a leaf card, so the crown is shaded as one round shape.
	NORMAL = normalize(FRONT_FACING ? NORMAL : -NORMAL);
}
