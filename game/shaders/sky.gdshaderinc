// The painted sky as a function of direction: used by the sky itself, water and puddles. Needs noise_map.
uniform vec3 zenith = vec3(0.10, 0.28, 0.60);
uniform vec3 horizon = vec3(0.62, 0.70, 0.72);
uniform vec3 cloud_light = vec3(1.0, 0.94, 0.84);
uniform vec3 cloud_dark = vec3(0.55, 0.62, 0.72);
uniform float cover = 0.45;
uniform float crisp = 0.07; // width of a cloud's edge
uniform vec3 sun_glow = vec3(1.0, 0.75, 0.45);
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);

uniform float rise = 1.0; // light of the sun or moon on the sides of the clouds

global uniform vec2 sky_wind; // how far the wind has carried the clouds, see world_view.gd _drift

float cloud_mass(vec2 p, bool fine) {
	// Small parts go faster than the large ones, so the clouds change their shapes as they pass.
	vec2 w = sky_wind, a = vec2(-w.y, w.x);
	float m = textureLod(noise_map, (p - w) * 0.085, 0.0).r * 0.56 + textureLod(noise_map, (p - w * 1.25 - a * 0.10) * 0.27 + 0.3, 0.0).r * 0.25;
	if (fine) m += textureLod(noise_map, (p - w * 1.45 + a * 0.15) * 0.71, 0.0).r * 0.16 + textureLod(noise_map, (p - w * 1.6) * 1.9 + 0.7, 0.0).g * 0.08;
	else m += 0.12;
	return m;
}

vec3 sky_colour(vec3 d, bool fine) {
	float h = max(d.y, 0.0);
	vec3 col = mix(horizon, zenith, pow(smoothstep(0.0, 0.75, h), 0.6));
	float s = max(dot(d, sun_dir), 0.0);
	float open = 1.0;
	vec2 p = d.xz / (h + 0.16);
	float m = cloud_mass(p, fine);
	float edge = 0.72 - cover * 0.5;
	float k = smoothstep(edge, edge + crisp, m) * smoothstep(0.02, 0.20, h);
	float side = fine ? m - (rise > 0.0 ? cloud_mass(p + sun_dir.xz * 0.30, true) : m) : 0.0;
	float thick = smoothstep(edge + crisp * 0.5, edge + crisp + 0.26, m);
	// Bright towards the sun and where the cloud is thin, dark where it is deep.
	float lit = clamp(1.0 - thick * 1.05 + side * 4.5 * rise, 0.0, 1.0);
	vec3 cl = mix(cloud_dark, cloud_light, lit * lit * (3.0 - 2.0 * lit));
	cl += sun_glow * 0.5 * pow(s, 10.0) * (1.0 - 0.7 * thick);
	col = mix(col, cl, k);
	col += sun_glow * (0.30 * pow(s, 7.0) + 0.45 * pow(s, 60.0)) * (1.0 - 0.55 * k * thick);
	return col;
}
