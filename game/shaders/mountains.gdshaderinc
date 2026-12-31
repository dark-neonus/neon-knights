// Mountains beyond the field: sharp crests with gullies between them. world_view.gd _beyond() is the same sum.
// `q`: distance beyond the edge of the map.
float crest(float v) { return 1.0 - abs(v * 2.0 - 1.0); }

float mountains(vec2 p, float d) {
	float a = crest(texture(noise_map, p / 1500.0).r);
	float b = crest(texture(noise_map, p / 620.0).g);
	float c = crest(texture(noise_map, p / 230.0).b);
	float high = a * a * (0.45 + 0.75 * b * b) + 0.16 * c * a + 0.10 * b * c;
	return smoothstep(0.0, 160.0, d) * (10.0 + 0.04 * d) + smoothstep(30.0, 320.0, d) * mix(150.0, 250.0, smoothstep(600.0, 3000.0, map_size)) * high;
}
