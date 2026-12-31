shader_type spatial;
render_mode cull_disabled, world_vertex_coords, specular_disabled;
#include "world.gdshaderinc"
// One still MultiMesh that wraps around the camera, so grass costs no processor time.
// UV.y: 0 at the root, 1 at the tip. INSTANCE_CUSTOM: four random numbers.
uniform float span = 40.0;
uniform float hole = 0.0; // Nothing nearer than this: filled by the denser ring.
uniform float height = 1.0;
uniform float flower = 0.0;
uniform float tips = 0.0; // sunlit tips
uniform float tall = 0.0; // 1: only the high grass a man can hide in
varying vec3 tone;
varying vec3 up;

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 local = VERTEX - o;
	vec2 p = o.xz + span * round((CAMERA_POSITION_WORLD.xz - o.xz) / span);
	float far = distance(p, CAMERA_POSITION_WORLD.xz);
	vec4 r = INSTANCE_CUSTOM;
	float y = ground_height(p);
	vec4 mask = ground_mask(p);
	float a = noise(p / 190.0).r;
	float b = noise(p / 31.0).g;
	float c = noise(p / 6.1).b;
	float worn = max(mask.r, mask.b * 0.8) + (b - 0.5) * 0.45 + (c - 0.5) * 0.35;
	vec3 n = ground_normal(p);
	float k = 1.0 - smoothstep(0.30 * span, 0.5 * span, far + r.x * 0.12 * span);
	if (hole > 0.0) k *= smoothstep(hole * 0.8, hole, far);
	k *= 1.0 - smoothstep(0.16, 0.42, worn + r.y * 0.1) * step(0.02, mask.r + mask.b);
	k *= smoothstep(1.2, 1.9, y + (b - 0.5) * 1.4) * smoothstep(0.78, 0.86, n.y);
	k *= 0.55 + 0.75 * smoothstep(0.35, 0.65, c * 0.5 + b * 0.5);
	k *= mix(1.0, smoothstep(0.48, 0.6, b * 0.6 + a * 0.4), flower);
	float dead = deadness(p, (b - 0.5) * 0.7 + (c - 0.5) * 0.25);
	float elf = wonder(p, (b - 0.5) * 0.5 + (c - 0.5) * 0.2);
	k = mix(k, max(k, 0.75 * step(0.45, r.z)), flower * elf * smoothstep(1.2, 1.9, y) * (1.0 - step(0.3, mask.r + mask.b)));
	k *= 1.0 - dead * (0.80 + 0.20 * smoothstep(0.3, 0.6, r.z)) ;
	k *= mix(1.0, 1.0 - flower, step(0.3, dead));
	k *= 1.0 - 0.55 * snow;
	float field = ground_facts(p).g;
	k = tall > 0.0 ? k * smoothstep(0.35, 0.8, field + (r.y - 0.5) * 0.4) * 1.15 : k * (1.0 - 0.6 * field * step(0.4, r.y));
	k *= mix(1.0, smoothstep(0.7, 2.6, far), tall); // none in the eye
	if (k < 0.12) {
		VERTEX = vec3(0.0, -1000.0, 0.0);
	} else {
		float gust = noise((p + TIME * vec2(7.0, 3.0)) / 47.0).r - 0.45;
		float t = UV.y * UV.y;
		local.y *= k * height;
		local.xz += (vec2(0.9, 0.4) * gust + 0.05 * sin(TIME * 2.6 + r.x * 40.0 + p)) * t * height * k;
		VERTEX = vec3(p.x, y - 0.03, p.y) + local * vec3(1.0, 1.0 - 0.75 * charred(p).r, 1.0); // burnt short
	}
	up = n;
	tone = meadow(a, b, c, mask.g, noise(turned(p) / 93.0).rgb) * (1.0 - 0.42 * wet) * mix(0.72, 1.42 + 0.3 * r.z, UV.y);
	tone += tips * grass_dry * 0.55 * UV.y * UV.y * UV.y;
	tone = mix(tone, mix(grass_dry, grass_high, 0.55 * r.z * (1.0 - UV.y * 0.6)) * vec3(0.95, 0.92, 1.0) * mix(0.14, 1.35, UV.y * UV.y * 0.5 + UV.y * 0.5) * (0.70 + 0.5 * r.y) * (1.0 - 0.42 * wet), tall * 0.75);
	tone = mix(tone, vec3(0.110, 0.104, 0.098) * (0.5 + 0.9 * UV.y), dead * 0.9);
	tone = mix(tone, mix(vec3(0.03, 0.10, 0.06), vec3(0.16, 0.36, 0.25), UV.y * UV.y), elf * 0.75);
	vec3 petal = r.w < 0.4 ? vec3(0.85, 0.82, 0.70) : (r.w < 0.75 ? vec3(0.80, 0.55, 0.06) : vec3(0.42, 0.28, 0.66));
	petal = mix(petal, r.w < 0.4 ? vec3(0.62, 0.85, 1.0) : (r.w < 0.75 ? vec3(1.0, 0.78, 0.25) : vec3(0.72, 0.45, 1.0)), elf);
	tone = mix(tone, petal, flower * step(0.9, UV.y));
	tone = mix(tone, vec3(0.80, 0.84, 0.90), snow * (0.35 + 0.45 * UV.y));
	tone = mix(tone, vec3(0.022, 0.018, 0.014), min(1.0, charred(p).r * 1.4));
	tone *= (1.0 - 0.50 * mask.a) * mix(0.40, 1.0, pow(ground_facts(p).r, 1.5));
	cloud = cloud_over(vec3(p.x, 0.0, p.y));
}

void fragment() {
	ALBEDO = tone;
	ROUGHNESS = 1.0;
	// Lit like the ground it stands on, so it melts into the meadow.
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	LIT(0.0, 0.0, vec3(0.0));
}
