// Mountains beyond the field: sharp crests with gullies between them. world_view.gd _beyond() is the same sum.
// `q`: distance beyond the edge of the map.
float crest(float v) { return 1.0 - abs(v * 2.0 - 1.0); }

float mountains(vec2 p, float d) {
	float a = crest(texture(noise_map, p / 1500.0).r);
	float b = crest(texture(noise_map, p / 1000.0).g);
	float c = crest(texture(noise_map, p / 420.0).b);
	// Massifs with gaps between them: not one even wall.
	float massif = 0.2 + 1.1 * smoothstep(0.35, 0.68, texture(noise_map, p / 2900.0 + vec2(0.37)).r);
	float high = massif * a * a * a * (0.35 + 0.8 * b * b) + 0.09 * c * a;
	return smoothstep(0.0, 160.0, d) * (10.0 + 0.04 * d) + smoothstep(30.0, 320.0, d) * mix(150.0, 240.0, smoothstep(600.0, 3000.0, map_size)) * high;
}
