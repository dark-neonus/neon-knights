shader_type spatial;
render_mode cull_disabled, specular_disabled;
// Old wood without a picture: UV.x runs across a beam and UV.y along it, in metres, with its own offset for every piece. The colour comes from the vertices.
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void fragment() {
	vec2 p = UV; float near = clamp(1.0 - length(VERTEX) / 90.0, 0.0, 1.0);
	float bend = (noise(p * vec2(3.0, 1.1)) - 0.5) * 0.09;
	float knot = smoothstep(0.80, 0.97, noise(p * vec2(6.0, 1.7) + 31.0));
	float x = p.x + bend + knot * 0.03;
	float rings = noise(vec2(x * 46.0, p.y * 1.6)) * 0.6 + noise(vec2(x * 120.0, p.y * 3.5)) * 0.4;
	float crack = smoothstep(0.74, 0.86, noise(vec2(x * 30.0 + 9.0, p.y * 0.9)));
	float worn = noise(p * vec2(1.6, 0.7) + 77.0);
	vec3 c = COLOR.rgb * mix(1.0, mix(0.62, 1.30, rings), near);
	c = mix(c, vec3(dot(c, vec3(0.34))) * vec3(1.10, 1.06, 1.0), 0.50 * worn); // greyed by weather
	c *= 1.0 - 0.62 * crack * near - 0.45 * knot * near;
	ALBEDO = c; ROUGHNESS = 1.0;
}
