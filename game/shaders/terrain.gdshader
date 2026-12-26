shader_type spatial;
#include "world.gdshaderinc"
#include "sky.gdshaderinc"
uniform float puddles = 0.0;
uniform float splash = 0.0;
uniform float drift = 0.0; // snow blown along the ground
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
	vec4 mask = ground_mask(p);
	float rough = 0.95;

	vec3 col = meadow(a, b, c, mask.g) * (0.9 + 0.2 * d);

	float dead = deadness(p, (b - 0.5) * 0.45 + (c - 0.5) * 0.15);
	if (dead > 0.0) {
		vec3 ash = mix(vec3(0.040, 0.037, 0.043), vec3(0.080, 0.073, 0.080), smoothstep(0.3, 0.7, b * 0.5 + c * 0.5));
		ash = mix(ash, vec3(0.105, 0.108, 0.060), smoothstep(0.55, 0.66, c * 0.6 + d * 0.4) * 0.6); // moss
		col = mix(col, ash * (0.8 + 0.4 * e), dead);
		col *= 1.0 - 0.75 * dead * (1.0 - smoothstep(0.012, 0.035, abs(c * 0.7 + b * 0.3 - 0.5))); // cracks
	}
	float elf = wonder(p, (b - 0.5) * 0.5 + (c - 0.5) * 0.2);
	if (elf > 0.0) {
		vec3 moss = mix(vec3(0.030, 0.105, 0.062), vec3(0.085, 0.190, 0.075), smoothstep(0.3, 0.7, c * 0.6 + d * 0.4));
		moss = mix(moss, vec3(0.26, 0.21, 0.34), smoothstep(0.60, 0.68, d * 0.6 + b * 0.4) * 0.45); // small flowers
		col = mix(col, moss * (0.8 + 0.4 * e), elf * 0.85);
	}

	// Camp ground and paths: worn earth with ragged edges.
	float worn = max(mask.r, mask.b * 0.62) + (b - 0.5) * 0.45 + (c - 0.5) * 0.35;
	float used = step(0.02, mask.r + mask.b);
	vec3 earth = mix(vec3(0.185, 0.125, 0.068), vec3(0.275, 0.195, 0.108), smoothstep(0.25, 0.75, b * 0.5 + c * 0.5));
	earth *= 0.84 + 0.32 * smoothstep(0.35, 0.65, d * 0.6 + e * 0.4);
	// Small stones and trodden straw.
	earth = mix(earth, vec3(0.30, 0.255, 0.19), smoothstep(0.72, 0.76, e * 0.75 + d * 0.25) * 0.6);
	earth = mix(earth, vec3(0.072, 0.064, 0.070) * (0.7 + 0.6 * c), dead * 0.93);
	float path = smoothstep(0.34, 0.5, worn) * used;
	col = mix(col, vec3(0.20, 0.19, 0.055), smoothstep(0.2, 0.36, worn) * used * 0.7 * (1.0 - dead));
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
	rock = mix(rock, rock * vec3(0.22, 0.215, 0.25), dead);
	col = mix(col, rock, 1.0 - smoothstep(0.74, 0.80, up));

	float damp = wet * smoothstep(-0.1, 0.1, y);
	col *= 1.0 - 0.42 * damp;
	rough = mix(rough, 0.88, damp);
	float puddle = damp * smoothstep(0.56, 0.60, 1.0 - b + (path - 0.6) * 0.18 + (c - 0.5) * 0.22 + (d - 0.5) * 0.16 + (puddles - 0.5) * 0.12) * smoothstep(0.985, 0.996, n.y);
	puddle *= step(0.01, puddles);
	rough = mix(rough, 0.42, puddle);
	col *= 1.0 - 0.45 * puddle;
	vec3 mirror = vec3(0.0);
	// Veins of light run through the moss of the Elves.
	mirror += dead * (1.0 - path) * vec3(0.55, 0.045, 0.012) * (1.0 - smoothstep(0.003, 0.014, abs(c * 0.7 + b * 0.3 - 0.5))) * smoothstep(0.52, 0.66, a);
	mirror += elf * (1.0 - path) * vec3(0.03, 0.30, 0.24) * (1.0 - smoothstep(0.004, 0.022, abs(b * 0.75 + c * 0.25 - 0.5))) * smoothstep(0.42, 0.62, a) * (0.7 + 0.3 * sin(TIME * 0.8 + a * 40.0));
	if (puddle > 0.0) {
		vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
		vec3 r = reflect(-v, normalize(vec3((c - 0.5) * 0.04, 1.0, (d - 0.5) * 0.04)));
		mirror = sky_colour(normalize(vec3(r.x, max(r.y, 0.03), r.z)), false) * puddle * (0.05 + 0.50 * pow(1.0 - clamp(v.y, 0.0, 1.0), 3.0));
	}
	if (splash > 0.0) {
		vec2 g = p * 6.0;
		vec3 drop = texelFetch(noise_map, ivec2(mod(floor(g), 256.0)), 0).rgb;
		float age = fract(TIME * 1.6 + drop.r * 7.0 + drop.b * 5.0);
		float ring = abs(length(fract(g) - 0.5) - age * 0.42);
		mirror += splash * 0.13 * step(drop.g, 0.46) * (1.0 - age) * (0.35 + 0.65 * puddle) * smoothstep(20.0, 5.0, length(VERTEX)) * (1.0 - smoothstep(0.02, 0.06, ring));
	}

	float white = snow * smoothstep(0.62, 0.80, up) * smoothstep(0.15, 0.7, shore) * (1.0 - path * smoothstep(0.75, 0.3, b * 0.5 + c * 0.5) * 0.9);
	col = mix(col, mix(vec3(0.44, 0.54, 0.72), vec3(0.86, 0.89, 0.93), smoothstep(0.32, 0.56, b * 0.5 + c * 0.3 + d * 0.2)), white);
	rough = mix(rough, 0.8, white);
	if (drift > 0.0) {
		vec2 g = vec2(dot(p, vec2(0.93, 0.36)), dot(p, vec2(-0.36, 0.93)));
		float s = texture(noise_map, vec2(g.x / 46.0 - TIME * 0.32, g.y / 5.0 + b * 0.3)).g * 0.6 + texture(noise_map, vec2(g.x / 17.0 - TIME * 0.75, g.y / 1.9)).b * 0.4;
		col = mix(col, vec3(0.88, 0.91, 0.96), drift * smoothstep(0.50, 0.64, s));
	}
	col *= 1.0 - 0.62 * mask.a;

	ALBEDO = col * shade_of_clouds(p, TIME);
	EMISSION = mirror;
	ROUGHNESS = rough;
	SPECULAR = mix(0.12, 0.18, puddle);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
