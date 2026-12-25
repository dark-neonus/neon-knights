shader_type spatial;
varying vec3 wpos;
varying vec3 wnormal;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }
float n(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}
void vertex() { wpos = VERTEX + NODE_POSITION_WORLD; wnormal = NORMAL; }
void fragment() {
	float a = n(wpos.xz * 0.05); float b = n(wpos.xz * 1.3);
	vec3 grass = mix(vec3(0.16, 0.25, 0.06), vec3(0.32, 0.33, 0.10), a) * (0.85 + 0.3 * b);
	vec3 sand = vec3(0.55, 0.42, 0.22) * (0.9 + 0.2 * b);
	vec3 rock = vec3(0.24, 0.21, 0.19) * (0.7 + 0.6 * n(wpos.xz * 0.4 + wpos.y));
	vec3 c = mix(sand, grass, smoothstep(1.0, 4.0, wpos.y + a * 2.0));
	ALBEDO = mix(rock, c, smoothstep(0.72, 0.86, normalize(wnormal).y));
	ROUGHNESS = 0.95;
}
