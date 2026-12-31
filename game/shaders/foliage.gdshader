shader_type spatial;
render_mode cull_disabled, specular_disabled;
#include "res://shaders/world.gdshaderinc"
// Leaves of trees, bushes and ferns: the texture gives the shape, the colour is painted by height and place.
uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform vec3 dark = vec3(0.05, 0.10, 0.02);
uniform vec3 pale = vec3(0.20, 0.30, 0.05);
uniform vec3 other = vec3(0.34, 0.27, 0.04); // colour some of the plants turn to
uniform float base = 2.0; // crown from this height
uniform float top = 7.0;
uniform float autumn = 0.0; // broad leaves turn to rust and gold
uniform float sway = 1.0;
varying vec3 paint;
varying float white;
varying float burnt; // by the fire of a battle
varying float big; // crowns of the giant trees are common crowns many times enlarged

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	big = smoothstep(2.5, 4.5, length(MODEL_MATRIX[0].xyz));
	float r = fract(sin(dot(floor(o.xz), vec2(12.9, 78.2))) * 437.5);
	float h = clamp((VERTEX.y - base) / (top - base), 0.0, 1.0);
	vec3 w = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	vec3 tone = mix(dark, mix(pale, other, r * r * 0.8), clamp(h * 0.65 + w.y * 0.3 + 0.12, 0.0, 1.0)) * (0.85 + 0.3 * fract(r * 7.0));
	vec3 fall = mix(vec3(0.46, 0.085, 0.015), vec3(0.62, 0.30, 0.025), fract(r * 13.0));
	tone = mix(tone, fall * (0.45 + 0.75 * h), autumn * smoothstep(0.12, 0.24, r) * step(0.05, pale.r - pale.b * 0.5));
	vec3 silver = mix(vec3(0.07, 0.15, 0.17), vec3(0.40, 0.52, 0.55), h);
	vec3 gold = mix(vec3(0.22, 0.13, 0.02), vec3(0.74, 0.50, 0.10), h);
	tone = mix(tone, r < 0.45 ? silver : (r < 0.75 ? gold : tone * vec3(0.7, 1.15, 1.2)), 0.8 * wonder(o.xz, r * 0.3 - 0.15));
	tone = mix(vec3(dot(tone, vec3(0.3, 0.6, 0.1))), tone, 0.72) * vec3(0.92, 0.80, 0.84); // the dusty greens of old leaves
	tone *= 0.45 + 0.55 * smoothstep(-0.1, 0.55, h + w.y * 0.25); // little light gets under the crown
	tone *= 1.0 - 0.35 * wet;
	burnt = charred(o.xz).g;
	tone = mix(tone, vec3(0.018, 0.013, 0.010), burnt);
	paint = tone;
	white = snow * 0.92 * smoothstep(0.30, 0.75, w.y * 0.75 + h * 0.35 + 0.25 * (fract(VERTEX.x * 3.1 + VERTEX.z * 2.3) - 0.5));
	float s = VERTEX.y * 0.012 * sway;
	VERTEX.x += s * (sin(TIME * 1.1 + o.x * 0.3) + 0.4 * sin(TIME * 4.3 + VERTEX.z * 3.0 + VERTEX.y * 2.0));
	VERTEX.z += s * (0.7 * sin(TIME * 0.9 + o.z * 0.3) + 0.4 * sin(TIME * 3.7 + VERTEX.x * 3.0));
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec4 leaf = texture(tex, UV);
	float lit = 1.0;
	if (big > 0.0) {
		// Leaves of common size all over the wide card: dense inside, so that nothing shines through, loose at its edge.
		vec2 q = UV * 4.0;
		vec4 fine = textureGrad(tex, fract(q), dFdx(q), dFdy(q)); vec4 more = textureGrad(tex, fract(q.yx * 0.83 + 0.37), dFdx(q.yx) * 0.83, dFdy(q.yx) * 0.83);
		float body = textureLod(tex, UV, 4.5).a;
		leaf.a = mix(leaf.a, max(fine.a, more.a) * 0.45 + smoothstep(0.10, 0.60, body) * 0.62, big);
		lit = mix(1.0, 0.55 + 0.55 * fine.a * (0.6 + fine.g) + 0.25 * more.a, big);
		// A card right before the eye would be a wall.
		if (length(VERTEX) < 5.0 * fract(sin(dot(floor(FRAGCOORD.xy), vec2(12.9, 78.2))) * 437.5) + 1.0) discard;
	}
	if (leaf.a < 0.45 + 0.45 * burnt) discard; // a burnt crown is thin
	// The leaf pictures are flat: each leaf is rounded from its own outline, light on the upper edge and dark on the lower, darker at its middle.
	float far = length(VERTEX);
	if (far < 90.0) {
		float body = textureLod(tex, UV, 3.0).a;
		float above = textureLod(tex, UV + vec2(0.010, -0.028), 3.0).a;
		float form = clamp((body - above) * 1.5, -0.45, 0.45) + 0.16 - 0.30 * body * body;
		lit *= 1.0 + form * (1.0 - smoothstep(45.0, 90.0, far)) * (1.0 - big);
	}
	vec3 tone = paint * lit;
	ALBEDO = mix(tone, vec3(0.80, 0.85, 0.92), white);
	ROUGHNESS = 1.0;
	BACKLIGHT = tone * (0.5 + 0.4 * big);
	EMISSION = tone * vec3(0.8, 1.0, 1.1) * 0.035 * big;
	// Same normal on both sides of a leaf card, so the crown is shaded as one round shape.
	NORMAL = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	LIT(0.0, 0.0, BACKLIGHT);
}
