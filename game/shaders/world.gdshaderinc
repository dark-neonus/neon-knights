// Shared by terrain, grass and water: height, paths and painted ground colour, all from world coordinates.
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform sampler2D path_map : filter_linear, repeat_disable; // R path, G woods, B trampled camp ground, A soft shadow under trees and tents
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform sampler2D ground_map : filter_linear, repeat_disable; // light from the sky, high grass, slope along x and z
uniform sampler2DArray near_tex : filter_linear_mipmap_anisotropic, repeat_enable; // the ground at one's feet, see assets_src/props/near_ground.py
uniform sampler2DArray near_side : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float near_reach = 30.0; // metres; 0: none
uniform sampler2DArray ground_tex : filter_linear_mipmap_anisotropic, repeat_enable; // see assets_src/props/ground_texture.py
// Colours of the map: grass in shade, in light and dry; earth; rock dark and light.
uniform vec3 grass_low = vec3(0.060, 0.098, 0.026);
uniform vec3 grass_high = vec3(0.128, 0.165, 0.044);
uniform vec3 grass_dry = vec3(0.285, 0.245, 0.088);
uniform vec3 earth_low = vec3(0.110, 0.074, 0.044);
uniform vec3 earth_high = vec3(0.250, 0.176, 0.105);
uniform vec3 rock_low = vec3(0.085, 0.082, 0.086);
uniform vec3 rock_high = vec3(0.330, 0.305, 0.265);
uniform float map_size = 512.0;
// What fire has blackened, see battle/view/blaze.gd: red the ground, green the trees.
global uniform sampler2D char_map : filter_linear, repeat_disable, hint_default_black;
global uniform float char_scale;
vec2 charred(vec2 p) { return char_scale > 0.0 ? textureLod(char_map, p * char_scale, 0.0).rg : vec2(0.0); }
uniform float wet = 0.0;
uniform float snow = 0.0;
uniform float cloud_shade = 0.0;
uniform vec3 dead_a = vec3(0.0); // middle and radius of the land around a castle of the Necropolis
uniform vec3 dead_b = vec3(0.0);
uniform vec3 elf_a = vec3(0.0); // the same for the Elves
uniform vec3 elf_b = vec3(0.0);

vec3 noise(vec2 p) { return textureLod(noise_map, p, 0.0).rgb; }

#include "res://shaders/mountains.gdshaderinc"
float ground_height(vec2 p) {
	float y = textureLod(height_map, (p / 4.0 + 0.5) / (map_size / 4.0 + 1.0), 0.0).r;
	// Hills go on beyond the edge of the map, rivers and sea stay open.
	float d = length(max(abs(p - map_size * 0.5) - map_size * 0.5, 0.0));
	if (d > 0.0) {
		y += smoothstep(0.5, 30.0, y) * mountains(p, d);
	}
	return y;
}

vec4 ground_facts(vec2 p) { return textureLod(ground_map, (p / 4.0 + 0.5) / (map_size / 4.0 + 1.0), 0.0); }

vec3 ground_normal(vec2 p) {
	if (p.x > 0.0 && p.y > 0.0 && p.x < map_size && p.y < map_size) {
		vec2 s = ground_facts(p).zw;
		return normalize(vec3(s.x, 1.0, s.y));
	}
	const float e = 5.0;
	return normalize(vec3(ground_height(p - vec2(e, 0.0)) - ground_height(p + vec2(e, 0.0)), 2.0 * e,
		ground_height(p - vec2(0.0, e)) - ground_height(p + vec2(0.0, e))));
}

vec4 ground_mask(vec2 p) { return textureLod(path_map, p / map_size, 0.0); }

// Where the meadow changes its kind: three noises at some 90 m, turned so that they never run along the others.
vec2 turned(vec2 p) { return vec2(p.x * 0.80 - p.y * 0.60, p.x * 0.60 + p.y * 0.80); }
// a, b, c: noise at 190 m, 31 m and 6 m; k: noise of the kinds: lush clover, straw, russet heath.
vec3 meadow(float a, float b, float c, float woods, vec3 k) {
	vec3 g = mix(grass_low, grass_high, smoothstep(0.38, 0.55, a * 0.55 + b * 0.45));
	g = mix(g, grass_dry, smoothstep(0.52, 0.66, a * 0.6 + b * 0.4) * 0.85);
	k += (b - 0.5) * 0.22 + (c - 0.5) * 0.10; // ragged edges
	g = mix(g, grass_low * vec3(0.80, 0.98, 0.95), smoothstep(0.50, 0.62, k.r) * 0.75);
	g = mix(g, grass_dry * vec3(0.88, 0.90, 0.85), smoothstep(0.52, 0.64, k.g) * 0.50);
	g = mix(g, mix(earth_high, grass_dry, 0.35) * vec3(0.80, 0.70, 0.62), smoothstep(0.53, 0.65, k.b) * 0.42);
	g = mix(g, grass_low * vec3(0.95, 0.75, 0.9), woods * 0.75);
	return g * (0.80 + 0.40 * c);
}

// 1 where nothing lives any more.
float deadness(vec2 p, float ragged) {
	float a = dead_a.z > 0.0 ? 1.0 - smoothstep(0.55, 1.10, distance(p, dead_a.xy) / dead_a.z + ragged) : 0.0;
	float b = dead_b.z > 0.0 ? 1.0 - smoothstep(0.55, 1.10, distance(p, dead_b.xy) / dead_b.z + ragged) : 0.0;
	return max(a, b);
}

float wonder(vec2 p, float ragged) {
	float a = elf_a.z > 0.0 ? 1.0 - smoothstep(0.50, 1.10, distance(p, elf_a.xy) / elf_a.z + ragged) : 0.0;
	float b = elf_b.z > 0.0 ? 1.0 - smoothstep(0.50, 1.10, distance(p, elf_b.xy) / elf_b.z + ragged) : 0.0;
	return max(a, b);
}

float shade_of_clouds(vec2 p, float t) {
	return 1.0 - cloud_shade * smoothstep(0.48, 0.62, noise((p + t * vec2(6.0, 2.5)) / 620.0).r);
}

#ifdef CAVES
uniform vec4 cave_a[4]; // middle, direction
uniform vec4 cave_b[4]; // half length, bend, floor at both mouths
uniform vec4 cave_c = vec4(0.0); // number, half width, height of the vault

// Is a place inside the free room of a cave?
bool in_cave(vec3 q) {
	for (int i = 0; i < int(cave_c.x); i++) {
		vec2 o = q.xz - cave_a[i].xy;
		float a = dot(o, cave_a[i].zw) / cave_b[i].x;
		if (abs(a) >= 1.0) continue;
		float d = abs(o.y * cave_a[i].z - o.x * cave_a[i].w - cave_b[i].y * sin(PI * a)) / cave_c.y;
		float h = (q.y - mix(cave_b[i].z, cave_b[i].w, a * 0.5 + 0.5)) / cave_c.z;
		if (d * d + h * h < 1.0 && h > 0.0) return true;
	}
	return false;
}
#endif

// One material of the near ground: layer 0 grass, 1 road, 2 scree, 3 rock, 4 sand, 5 ash, 6 snow. Pictures 1.3 m wide.
// Lays it over what is there: `over` says how much, and stones stand out where two of them meet.
void near_ground(inout vec4 tint, inout vec2 lean, vec2 q, vec2 dx, vec2 dy, float layer, float over) {
	vec4 t = textureGrad(near_tex, vec3(q, layer), dx, dy);
	vec2 s = textureGrad(near_side, vec3(q, layer), dx, dy).xy * 2.0 - 1.0;
	float k = over >= 1.0 ? 1.0 : clamp((over * 2.0 - 1.0 + (t.a - tint.a) * 0.7) * 4.0 + 0.5, 0.0, 1.0);
	tint = mix(tint, vec4(t.rgb * t.rgb * 4.0, t.a), k);
	lean = mix(lean, s, k);
}
