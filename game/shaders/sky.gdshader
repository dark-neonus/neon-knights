shader_type sky;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform vec3 zenith = vec3(0.10, 0.28, 0.60);
uniform vec3 horizon = vec3(0.62, 0.70, 0.72);
uniform vec3 cloud_light = vec3(1.0, 0.94, 0.84);
uniform vec3 cloud_dark = vec3(0.55, 0.62, 0.72);
uniform float cover = 0.45;
uniform vec3 sun_glow = vec3(1.0, 0.75, 0.45);

void sky() {
	vec3 d = EYEDIR;
	float h = max(d.y, 0.0);
	vec3 col = mix(horizon, zenith, pow(smoothstep(0.0, 0.75, h), 0.6));
	float s = max(dot(d, LIGHT0_DIRECTION), 0.0);
	col += sun_glow * (0.35 * pow(s, 6.0) + 0.5 * pow(s, 64.0));
	if (d.y > 0.0) {
		vec2 p = d.xz / (d.y + 0.16);
		float c = textureLod(noise_map, p * 0.8, 0.0).b * 0.10;
		float m = textureLod(noise_map, p * 0.085, 0.0).r * 0.62 + textureLod(noise_map, p * 0.27 + 0.3, 0.0).r * 0.28 + c;
		// Second sample towards the sun: bright rims, shaded bellies.
		vec2 q = p + LIGHT0_DIRECTION.xz * 0.35;
		float m2 = textureLod(noise_map, q * 0.085, 0.0).r * 0.62 + textureLod(noise_map, q * 0.27 + 0.3, 0.0).r * 0.28 + c;
		float edge = 0.72 - cover * 0.5;
		float k = smoothstep(edge, edge + 0.07, m);
		vec3 cl = mix(cloud_dark, cloud_light, smoothstep(-0.06, 0.07, m - m2 + 0.02));
		cl = mix(cl, cloud_dark, smoothstep(edge + 0.10, edge + 0.32, m) * 0.6);
		col = mix(col, cl, k * smoothstep(0.02, 0.22, h));
		col += sun_glow * smoothstep(0.9994, 0.9997, s) * 6.0 * (1.0 - k);
	}
	COLOR = col;
}
