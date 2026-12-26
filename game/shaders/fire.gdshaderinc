// One tongue of living flame on an upright card, and the undoing of the fog that is laid over the whole screen later.
#include "fog.gdshaderinc"
global uniform vec4 world_air;
global uniform vec4 world_mist;
global uniform vec3 world_fog;
global uniform vec3 world_above;
uniform vec3 deep = vec3(0.75, 0.06, 0.005);
uniform vec3 middle = vec3(1.0, 0.32, 0.03);
uniform vec3 hot = vec3(1.0, 0.86, 0.45);

// Without sin(): rounding differs between neighbouring cells there and tears the flame.
float fire_hash(vec2 p) { vec3 q = fract(mod(p, 289.0).xyx * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float fire_noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(fire_hash(i), fire_hash(i + vec2(1, 0)), f.x), mix(fire_hash(i + vec2(0, 1)), fire_hash(i + vec2(1, 1)), f.x), f.y);
}
// p: x from -1 to 1, y from 0 at the root to 1. Returns colour and cover.
vec4 tongue(vec2 p, float who, float t) {
	float y = p.y;
	p.x += (fire_noise(vec2(who, y * 1.8 - t * 2.1)) - 0.5) * 0.9 * y; // the whole tongue bends
	float n = fire_noise(vec2(p.x * 2.4 + who, y * 2.4 - t * 3.2)) * 0.55 + fire_noise(vec2(p.x * 5.5 - who, y * 4.6 - t * 5.4)) * 0.30 + fire_noise(vec2(p.x * 11.0 + who * 2.0, y * 9.0 - t * 8.0)) * 0.15;
	float wide = 0.62 * pow(1.0 - y, 0.75) * smoothstep(-0.12, 0.22, y) + 0.001; // drop shape
	float k = 1.0 - abs(p.x) / wide;
	k = k * (1.0 - 0.35 * y) + (n - 0.62) * (0.7 + 1.3 * y); // torn towards the tip
	vec3 c = mix(deep, middle, smoothstep(0.02, 0.32, k));
	c = mix(c, hot, smoothstep(0.38, 0.80, k - 0.25 * y));
	float a = smoothstep(0.0, 0.16, k) * smoothstep(1.0, 0.80, abs(p.x)) * smoothstep(1.0, 0.86, y) * smoothstep(0.0, 0.05, y);
	return vec4(c * (1.7 + 0.5 * n), a * (0.92 - 0.25 * y));
}
// Colour that is still right once the fog has been laid over what lies behind.
vec3 through_fog(vec3 c, vec3 ray, float d, bool sky, float eye) {
	float f = fog_amount(d, ray, eye, sky, world_air, world_mist);
	return (c - fog_tint(ray, world_fog, world_above, world_air) * f) / max(1.0 - f, 0.02);
}
