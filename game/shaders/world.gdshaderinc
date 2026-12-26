// Shared by terrain, grass and water: height, paths and painted ground colour, all from world coordinates.
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform sampler2D path_map : filter_linear, repeat_disable; // R path, G woods, B trampled camp ground, A soft shadow under trees and tents
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform float map_size = 512.0;
uniform float wet = 0.0;
uniform float snow = 0.0;
uniform float cloud_shade = 0.0;
uniform vec3 dead_a = vec3(0.0); // middle and radius of the land around a castle of the Necropolis
uniform vec3 dead_b = vec3(0.0);
uniform vec3 elf_a = vec3(0.0); // the same for the Elves
uniform vec3 elf_b = vec3(0.0);

vec3 noise(vec2 p) { return textureLod(noise_map, p, 0.0).rgb; }

float ground_height(vec2 p) {
	float y = textureLod(height_map, (p / 4.0 + 0.5) / (map_size / 4.0 + 1.0), 0.0).r;
	// Hills go on beyond the edge of the map, rivers and sea stay open.
	float d = length(max(abs(p - map_size * 0.5) - map_size * 0.5, 0.0));
	if (d > 0.0) {
		y += smoothstep(0.5, 30.0, y) * smoothstep(0.0, 160.0, d) * (15.0 + 0.05 * d + 120.0 * (noise(p / 900.0).r - 0.35) + 60.0 * (noise(p / 310.0).r - 0.5));
	}
	return y;
}

vec3 ground_normal(vec2 p) {
	const float e = 3.0;
	return normalize(vec3(ground_height(p - vec2(e, 0.0)) - ground_height(p + vec2(e, 0.0)), 2.0 * e,
		ground_height(p - vec2(0.0, e)) - ground_height(p + vec2(0.0, e))));
}

vec4 ground_mask(vec2 p) { return textureLod(path_map, p / map_size, 0.0); }

// a, b, c: noise at 190 m, 31 m and 6 m.
vec3 meadow(float a, float b, float c, float woods) {
	vec3 g = mix(vec3(0.082, 0.145, 0.032), vec3(0.150, 0.215, 0.048), smoothstep(0.38, 0.55, a * 0.55 + b * 0.45));
	g = mix(g, vec3(0.300, 0.292, 0.085), smoothstep(0.54, 0.68, a * 0.6 + b * 0.4) * 0.85);
	g = mix(g, vec3(0.070, 0.088, 0.030), woods * 0.75);
	return g * (0.86 + 0.28 * c);
}

// 1 where nothing lives any more.
float deadness(vec2 p, float ragged) {
	float a = dead_a.z > 0.0 ? 1.0 - smoothstep(0.82, 1.12, distance(p, dead_a.xy) / dead_a.z + ragged) : 0.0;
	float b = dead_b.z > 0.0 ? 1.0 - smoothstep(0.82, 1.12, distance(p, dead_b.xy) / dead_b.z + ragged) : 0.0;
	return max(a, b);
}

float wonder(vec2 p, float ragged) {
	float a = elf_a.z > 0.0 ? 1.0 - smoothstep(0.70, 1.10, distance(p, elf_a.xy) / elf_a.z + ragged) : 0.0;
	float b = elf_b.z > 0.0 ? 1.0 - smoothstep(0.70, 1.10, distance(p, elf_b.xy) / elf_b.z + ragged) : 0.0;
	return max(a, b);
}

float shade_of_clouds(vec2 p, float t) {
	return 1.0 - cloud_shade * smoothstep(0.48, 0.62, noise((p + t * vec2(6.0, 2.5)) / 620.0).r);
}
