shader_type spatial;
#include "world.gdshaderinc"
#include "sky.gdshaderinc"
uniform float puddles = 0.0;
uniform float splash = 0.0;
uniform float drift = 0.0; // snow or sand blown along the ground
uniform vec3 drift_tint = vec3(0.88, 0.91, 0.96);
uniform float mud = 0.0; // the ground after rain
uniform float snow_line = 105.0; // height of lasting snow on the mountains
uniform float glints = 1.0; // sparkles of snow near by; off at the lowest quality
// Flat grid chunks lifted by the height map. UV.x = 1 marks skirts that hide cracks between detail levels.
varying vec3 pos;

#include "cloud.gdshaderinc"
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y = ground_height(w.xz) - UV.x * 3.0;
	NORMAL = vec3(0.0, 1.0, 0.0);
	pos = vec3(w.x, VERTEX.y, w.z);
	cloud = cloud_over(pos);
}

void fragment() {
#ifdef CAVES
	if (in_cave(pos)) discard;
#endif
	vec2 p = pos.xz;
	float y = pos.y;
	// Beyond the field the mountains are shaded facet by facet: hard ridges, and cheaper than four height readings.
	vec3 n;
	if (p.x > 0.0 && p.y > 0.0 && p.x < map_size && p.y < map_size) {
		n = ground_normal(p);
	} else {
		n = normalize(cross(dFdy(pos), dFdx(pos)));
		n *= n.y < 0.0 ? -1.0 : 1.0;
		if (n.y < 0.12) n = ground_normal(p); // skirts between detail levels
	}
	float a = texture(noise_map, p / 190.0).r;
	float b = texture(noise_map, p / 31.0).g;
	float c = texture(noise_map, p / 6.1).b;
	float d = texture(noise_map, p.yx / 2.3).g;
	float e = texture(noise_map, p / 0.83).b;
	vec4 mask = ground_mask(p);
	float rough = 0.95;
	vec4 facts = p.x > 0.0 && p.y > 0.0 && p.x < map_size && p.y < map_size ? ground_facts(p) : vec4(1.0);
	// The materials: turf and soil from above, layered rock from its two sides.
	vec4 turf = texture(ground_tex, vec3(p / 5.3, 0.0));
	vec4 soil = texture(ground_tex, vec3(p.yx / 4.7, 2.0));
	vec2 bend = (turf.xy - 0.5) * 0.9;
	// At one's feet: fine pictures of every material over the coarse ones.
	float close = near_reach > 0.0 ? smoothstep(near_reach, near_reach * 0.3, length(VERTEX)) : 0.0;
	vec4 tint = vec4(1.0, 1.0, 1.0, 0.5);
	vec2 fine = vec2(0.0);
	vec2 q = p / 1.3;
	vec2 qx = dFdx(q);
	vec2 qy = dFdy(q);

	vec3 kinds = texture(noise_map, turned(p) / 93.0).rgb;
	// The same turf again, larger and turned: where the two change places nothing repeats.
	turf = mix(turf, texture(ground_tex, vec3(turned(p) / 8.3, 0.0)), smoothstep(0.42, 0.58, b * 0.6 + d * 0.4));
	vec3 col = meadow(a, b, c, mask.g, kinds) * (0.62 + 0.76 * turf.b);
	// Thin places where soil and small stones show through, and dark moss in the lush ones.
	float bald = smoothstep(0.53, 0.60, c * 0.45 + d * 0.25 + kinds.b * 0.30) * (1.0 - 0.6 * mask.g);
	col = mix(col, mix(earth_low, earth_high, d) * (0.45 + 1.1 * soil.b), bald * 0.55);
	float mossy = smoothstep(0.54, 0.62, c * 0.35 + e * 0.15 + kinds.r * 0.50) * (1.0 - bald);
	col = mix(col, grass_low * vec3(0.62, 0.88, 0.60) * (0.7 + 0.6 * d), mossy * 0.45);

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
	vec3 earth = mix(earth_low, earth_high, smoothstep(0.25, 0.75, b * 0.5 + c * 0.5));
	earth *= 0.84 + 0.32 * smoothstep(0.35, 0.65, d * 0.6 + e * 0.4);
	earth *= 0.35 + 1.3 * soil.b;
	earth = mix(earth, vec3(0.072, 0.064, 0.070) * (0.7 + 0.6 * c), dead * 0.93);
	float path = smoothstep(0.34, 0.5, worn + (0.5 - turf.a) * 0.22) * used;
	if (close > 0.0) {
		if (path < 1.0) {
			near_ground(tint, fine, q, qx, qy, 0.0, 1.0);
			near_ground(tint, fine, turned(q) * 0.62, turned(qx) * 0.62, turned(qy) * 0.62, 0.0, smoothstep(0.40, 0.60, b * 0.5 + c * 0.5));
			if (bald > 0.02) near_ground(tint, fine, turned(q) * 0.9, turned(qx) * 0.9, turned(qy) * 0.9, kinds.g > 0.5 ? 2.0 : 1.0, bald * 0.85);
		}
		if (dead > 0.02) near_ground(tint, fine, q * 0.7, qx * 0.7, qy * 0.7, 5.0, dead);
		if (path > 0.0) {
			near_ground(tint, fine, q, qx, qy, 1.0, path);
			path = mix(path, clamp((path - 0.5) * 3.0 + (tint.a - 0.5) * 0.8 + 0.5, 0.0, 1.0), close); // stones, not a blur, end the road
		}
	}
	bend = mix(bend, (soil.xy - 0.5) * 1.3, path);
	col = mix(col, grass_dry * 0.7, smoothstep(0.2, 0.36, worn) * used * 0.7 * (1.0 - dead));
	col = mix(col, earth, path);

	// Beaches, then wet gravel under water.
	float shore = y + (b - 0.5) * 1.4 + (c - 0.5) * 0.5;
	vec3 sand = mix(earth_high * 1.25, earth_high * 1.75, c) * (0.45 + 1.1 * soil.b);
	col = mix(sand * (0.93 + 0.14 * e), col, smoothstep(0.95, 1.35, shore));
	col *= mix(0.42, 1.0, smoothstep(-0.05, 0.28, y));
	if (close > 0.0 && shore < 1.35) near_ground(tint, fine, q, qx, qy, 4.0, 1.0 - smoothstep(0.95, 1.35, shore));

	// Scree and bare soil where it gets steep, then cliffs: layers of rock with upright cracks, grass on every ledge.
	float up = n.y + (b - 0.5) * 0.10 + (c - 0.5) * 0.08;
	float slope = 1.0 - smoothstep(0.80, 0.90, up + (turf.a - 0.5) * 0.10);
	if (slope > 0.0) {
		vec3 bare = mix(earth_low, mix(earth_high, rock_high, 0.55), smoothstep(0.3, 0.7, b * 0.4 + c * 0.6)) * (0.35 + 1.3 * soil.b);
		bare = mix(bare, vec3(dot(bare, vec3(0.3))), dead * 0.9);
		// Scree: pale broken stone in the fans below the cliffs.
		bare = mix(bare, mix(rock_low, rock_high, 0.35 + 0.6 * smoothstep(0.3, 0.7, e)) * (0.6 + 0.8 * d), smoothstep(0.42, 0.62, c * 0.6 + b * 0.4) * smoothstep(9.0, 30.0, y) * (1.0 - dead) * 0.8);
		col = mix(col, bare, slope * 0.85);
		bend = mix(bend, (soil.xy - 0.5) * 1.6, slope);
		if (close > 0.0) near_ground(tint, fine, q * 0.8, qx * 0.8, qy * 0.8, 2.0, slope);
	}
	float cliff = 1.0 - smoothstep(0.66, 0.75, up + (soil.a - 0.5) * 0.12);
	if (cliff > 0.0) cliff *= 1.0 - smoothstep(0.86, 0.96, abs(normalize(cross(dFdx(pos), dFdy(pos))).y)); // flat scraps at the feet of steep walls
	vec3 lean = vec3(bend.x, 0.0, -bend.y);
	vec3 fine_lean = vec3(fine.x, 0.0, -fine.y);
	if (cliff > 0.0) {
		vec2 side = pow(abs(n.xz), vec2(5.0)) + 1e-4;
		side /= side.x + side.y;
		float warp = y + (b - 0.5) * 1.8 + (a - 0.5) * 9.0;
		vec4 sx = texture(ground_tex, vec3(p.y / 13.0, -warp / 13.0, 3.0));
		vec4 sz = texture(ground_tex, vec3(p.x / 13.0, -warp / 13.0, 3.0));
		vec4 st = sx * side.x + sz * side.y;
		vec4 big = side.x > side.y ? texture(ground_tex, vec3(p.y / 41.0, -y / 58.0, 4.0)) : texture(ground_tex, vec3(p.x / 41.0, -y / 58.0, 4.0));
		float band = texture(noise_map, vec2((side.x > side.y ? p.y : p.x) / 310.0, warp / 17.0)).r;
		float rib = texture(noise_map, vec2((side.x > side.y ? p.y : p.x) / 34.0, y / 260.0)).g;
		vec3 rock = mix(rock_low, rock_high, clamp(0.55 * smoothstep(0.34, 0.62, band) + 0.55 * smoothstep(0.35, 0.65, rib), 0.0, 1.0));
		rock *= (0.25 + 1.5 * st.b) * (0.45 + 1.1 * big.b) * mix(0.55, 1.0, smoothstep(0.05, 0.35, st.a));
		// Beds of harder and softer stone, each with a shadow under its lip.
		float bed = fract(warp / 11.0 + rib * 0.6);
		rock *= (0.90 + 0.18 * smoothstep(0.35, 0.55, bed)) * mix(0.80, 1.0, smoothstep(0.0, 0.16, bed));
		// Green low down, bare and paler higher up.
		float height = smoothstep(30.0, 110.0, y + (a - 0.5) * 40.0);
		rock = mix(rock, mix(rock, vec3(dot(rock, vec3(0.33))), 0.45) * 1.2, height);
		rock = mix(rock, grass_low * 1.1, 0.55 * smoothstep(0.52, 0.64, up + (big.a - 0.5) * 0.25) * (1.0 - height)); // moss
		rock = mix(rock, rock * vec3(0.30, 0.29, 0.33), dead);
		rock = mix(rock, rock * vec3(0.75, 1.0, 1.05), elf * 0.7);
		col = mix(col, rock, cliff);
		vec2 t = (st.xy - 0.5) * 1.7 + (big.xy - 0.5) * 1.1;
		lean = mix(lean, side.x > side.y ? vec3(0.0, t.y, t.x) : vec3(t.x, t.y, 0.0), cliff);
		rough = 0.85;
		if (close > 0.0) {
			vec2 r = vec2(side.x > side.y ? p.y : p.x, -y) / 1.7;
			near_ground(tint, fine, r, side.x > side.y ? vec2(dFdx(p.y), -dFdx(y)) / 1.7 : vec2(dFdx(p.x), -dFdx(y)) / 1.7, side.x > side.y ? vec2(dFdy(p.y), -dFdy(y)) / 1.7 : vec2(dFdy(p.x), -dFdy(y)) / 1.7, 3.0, cliff);
			fine_lean = mix(fine_lean, side.x > side.y ? vec3(0.0, fine.y, fine.x) : vec3(fine.x, fine.y, 0.0), cliff);
		}
	}

	// Old snow on the high crests: it lies on the gentler faces and in streaks down the gullies.
	float cap = smoothstep(snow_line, snow_line + 30.0, y + (a - 0.5) * 50.0 + (c - 0.5) * 16.0) * smoothstep(0.42, 0.66, up + (soil.b - 0.5) * 0.5) * (1.0 - dead);
	col = mix(col, vec3(0.62, 0.66, 0.74) * (0.88 + 0.24 * d), cap);

	if (close > 0.0) {
		col *= mix(vec3(1.0), tint.rgb * mix(0.55, 1.12, smoothstep(0.0, 0.55, tint.a)), close);
		lean += fine_lean * 1.1 * close;
	}
	float damp = wet * smoothstep(-0.1, 0.1, y);
	col *= 1.0 - 0.42 * damp;
	float mire = mud * smoothstep(-0.1, 0.1, y) * smoothstep(0.80, 0.95, n.y) * smoothstep(0.30, 0.55, b * 0.6 + d * 0.4 + 0.45 * mud - 0.2);
	col = mix(col, vec3(0.15, 0.080, 0.032) * (0.6 + 0.8 * c), 0.85 * mire);
	rough = mix(rough, 0.55, mire);
	rough = mix(rough, mix(0.88, 0.60 + 0.3 * tint.a, close), damp); // water stands between the stones
	float puddle = damp * smoothstep(0.56, 0.60, 1.0 - b - (tint.a - 0.5) * 0.10 * close + (path - 0.6) * 0.18 + (c - 0.5) * 0.22 + (d - 0.5) * 0.16 + (puddles + 0.12 * mud - 0.5) * 0.12) * smoothstep(0.985, 0.996, n.y);
	puddle *= step(0.01, puddles);
	rough = mix(rough, 0.42, puddle);
	col = mix(col * (1.0 - 0.45 * puddle), vec3(0.085, 0.048, 0.022), 0.6 * puddle * mud); // muddy water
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
	if (close > 0.0 && white > 0.0) {
		vec4 grains = vec4(1.0, 1.0, 1.0, tint.a);
		vec2 dent = vec2(0.0);
		near_ground(grains, dent, q * 0.6, qx * 0.6, qy * 0.6, 6.0, 1.0);
		col *= mix(vec3(1.0), max(grains.rgb, vec3(0.8)), close * white);
		lean = mix(lean, vec3(dent.x, 0.0, -dent.y) * 2.2, close * white);
	}
	if (drift > 0.0) {
		vec2 g = vec2(dot(p, vec2(0.93, 0.36)), dot(p, vec2(-0.36, 0.93)));
		float s = texture(noise_map, vec2(g.x / 46.0 - TIME * 0.32, g.y / 5.0 + b * 0.3)).g * 0.6 + texture(noise_map, vec2(g.x / 17.0 - TIME * 0.75, g.y / 1.9)).b * 0.4;
		col = mix(col, drift_tint, drift * smoothstep(0.50, 0.64, s));
	}
	col *= 1.0 - 0.50 * mask.a;

	float ash = charred(pos.xz).r;
	if (ash > 0.0) { col = mix(col, vec3(0.036, 0.029, 0.022), smoothstep(0.05, 0.6, ash * (0.5 + noise(pos.xz / 5.0).r)) * 0.75); }
	ALBEDO = col;
	EMISSION = mirror;
	ROUGHNESS = rough;
	SPECULAR = mix(0.12, 0.18, puddle);
	// Valleys, feet of cliffs and the ground beside walls and trunks get less light from the sky.
	AO = pow(facts.r, 1.5) * (1.0 - 0.35 * mask.a);
	AO_LIGHT_AFFECT = 0.45;
	float near = smoothstep(260.0, 40.0, length(VERTEX)) * (1.0 - 0.7 * white);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n + lean * near), 0.0)).xyz);
	LIT(SPECULAR, 0.0, vec3(0.0));
	if (glints > 0.0 && white > 0.5 && damp < 0.1) { // a few grains that catch the sun, within some metres
		vec3 cell = vec3(floor(p * 22.0), floor(dot(VIEW, VIEW_MATRIX[0].xyz) * 9.0 + dot(VIEW, VIEW_MATRIX[1].xyz) * 7.0));
		float h = fract(sin(dot(cell.xy, vec2(12.9898, 78.233))) * 43758.5453);
		lit_glint = step(0.994, h) * step(0.35, fract(h * 91.7 + cell.z * 0.37)) * smoothstep(14.0, 3.0, length(VERTEX)) * white * 0.45;
	}
}
