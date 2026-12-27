shader_type sky;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
#include "sky.gdshaderinc"
uniform vec4 disc = vec4(1.0, 0.8, 0.5, 0.0); // sun or moon seen through the clouds
uniform float moon = 1.0; // its size
uniform float stars = 0.0;
uniform float aurora = 0.0;

vec3 star_field(vec3 d) {
	vec3 p = d * 170.0; vec3 c = floor(p);
	vec3 r = fract(sin(vec3(dot(c, vec3(12.99, 78.23, 37.72)), dot(c, vec3(39.35, 11.14, 83.16)), dot(c, vec3(73.16, 52.24, 9.15)))) * 43758.5);
	float far = length(p - c - 0.3 - 0.4 * r);
	return mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.85, 0.65), r.y) * step(0.986, r.x) * smoothstep(0.24, 0.04, far) * (0.3 + 1.1 * r.z * r.z);
}

vec3 northern_lights(vec3 d) {
	vec2 p = d.xz / (max(d.y, 0.0) + 0.22);
	vec3 sum = vec3(0.0);
	// Folded curtains: narrow lines on the ground plan, drawn out upwards.
	for (int i = 0; i < 6; i++) {
		float up = float(i) / 6.0; vec2 q = p * (1.0 + up * 0.22);
		float fold = textureLod(noise_map, q * 0.045 + vec2(TIME * 0.0016, 0.0), 0.0).r + 0.25 * textureLod(noise_map, q * 0.17 - vec2(0.0, TIME * 0.003), 0.0).r;
		float line = smoothstep(0.10, 0.0, abs(fold - 0.62));
		float rays = 0.45 + 0.9 * textureLod(noise_map, vec2(q.x + q.y, q.x - q.y) * 0.55, 0.0).g;
		sum += mix(vec3(0.05, 0.62, 0.30), vec3(0.32, 0.10, 0.52), up) * line * rays * (1.0 - up * 0.7);
	}
	return sum * 0.30 * smoothstep(0.03, 0.25, d.y);
}

void sky() {
	vec3 col = sky_colour(EYEDIR, true);
	if (stars + aurora > 0.0 && EYEDIR.y > 0.0) {
		float edge = 0.72 - cover * 0.5;
		float open = 1.0 - smoothstep(edge - 0.04, edge + crisp, cloud_mass(EYEDIR.xz / (EYEDIR.y + 0.16), true)) * smoothstep(0.02, 0.20, EYEDIR.y);
		if (stars > 0.0) col += star_field(EYEDIR) * stars * open * smoothstep(0.02, 0.25, EYEDIR.y);
		if (aurora > 0.0) col += northern_lights(EYEDIR) * aurora * (0.25 + 0.75 * open);
	}
	float r = 0.00055 * moon * moon;
	COLOR = mix(col, disc.rgb, disc.a * smoothstep(1.0 - r * 1.18, 1.0 - r * 0.82, dot(EYEDIR, sun_dir)));
}
