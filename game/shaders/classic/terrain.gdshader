shader_type spatial;
#include "res://shaders/classic/world.gdshaderinc"
// Flat grid chunks lifted by the height map. UV.x = 1 marks skirts that hide cracks between detail levels.
varying vec3 pos;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y = ground_height(w.xz) - UV.x * 3.0;
	NORMAL = vec3(0.0, 1.0, 0.0);
	pos = vec3(w.x, VERTEX.y, w.z);
}

void fragment() {
	vec2 p = pos.xz;
	float y = pos.y;
	vec3 n = ground_normal(p);
	float a = texture(noise_map, p / 190.0).r;
	float b = texture(noise_map, p / 31.0).g;
	float c = texture(noise_map, p / 6.1).b;
	float d = texture(noise_map, p.yx / 2.3).g;
	float e = texture(noise_map, p / 0.83).b;
	vec3 mask = ground_mask(p);
	float rough = 0.95;

	vec3 col = meadow(a, b, c, mask.g) * (0.9 + 0.2 * d);

	// Camp ground and paths: worn earth with ragged edges.
	float worn = max(mask.r, mask.b * 0.62) + (b - 0.5) * 0.45 + (c - 0.5) * 0.35;
	float used = step(0.02, mask.r + mask.b);
	vec3 earth = mix(vec3(0.185, 0.125, 0.068), vec3(0.275, 0.195, 0.108), smoothstep(0.25, 0.75, b * 0.5 + c * 0.5));
	earth *= 0.84 + 0.32 * smoothstep(0.35, 0.65, d * 0.6 + e * 0.4);
	// Small stones and trodden straw.
	earth = mix(earth, vec3(0.30, 0.255, 0.19), smoothstep(0.72, 0.76, e * 0.75 + d * 0.25) * 0.6);
	float path = smoothstep(0.34, 0.5, worn) * used;
	col = mix(col, vec3(0.20, 0.19, 0.055), smoothstep(0.2, 0.36, worn) * used * 0.7);
	col = mix(col, earth, path);

	// Beaches, then wet gravel under water.
	float shore = y + (b - 0.5) * 1.4 + (c - 0.5) * 0.5;
	vec3 sand = mix(vec3(0.44, 0.34, 0.19), vec3(0.56, 0.46, 0.28), c) * (0.92 + 0.16 * d);
	col = mix(sand * (0.93 + 0.14 * e), col, smoothstep(0.95, 1.35, shore));
	col *= mix(0.52, 1.0, smoothstep(-0.05, 0.28, y));

	// Rock in painted bands on steep slopes.
	float up = n.y + (b - 0.5) * 0.16 + (c - 0.5) * 0.10;
	float flank = abs(n.x) > abs(n.z) ? p.y : p.x;
	float crack = texture(noise_map, vec2(flank / 27.0, y / 21.0)).g;
	float band = texture(noise_map, vec2(flank / 150.0, y / 11.0 + b * 0.25)).r;
	vec3 rock = mix(vec3(0.135, 0.125, 0.120), vec3(0.330, 0.300, 0.255), smoothstep(0.32, 0.66, band * 0.45 + crack * 0.55));
	rock *= 0.88 + 0.24 * c;
	col = mix(col, rock, 1.0 - smoothstep(0.74, 0.80, up));

	float damp = wet * smoothstep(-0.1, 0.1, y);
	col *= 1.0 - 0.42 * damp;
	rough = mix(rough, 0.55, damp);
	float puddle = damp * smoothstep(0.55, 0.62, 1.0 - b + (path - 0.6) * 0.18) * smoothstep(0.985, 0.996, n.y);
	rough = mix(rough, 0.08, puddle);
	col *= 1.0 - 0.35 * puddle;

	float white = snow * smoothstep(0.62, 0.80, up) * smoothstep(0.15, 0.7, shore) * (1.0 - path * smoothstep(0.75, 0.3, b * 0.5 + c * 0.5) * 0.9);
	col = mix(col, mix(vec3(0.60, 0.68, 0.80), vec3(0.86, 0.89, 0.93), smoothstep(0.3, 0.6, b * 0.5 + c * 0.5)), white);
	rough = mix(rough, 0.8, white);

	ALBEDO = col * shade_of_clouds(p, TIME);
	ROUGHNESS = rough;
	SPECULAR = mix(0.15, 0.5, damp);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
