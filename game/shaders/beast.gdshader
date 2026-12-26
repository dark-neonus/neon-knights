shader_type spatial;
// A beast with real bones (beast_view.gd). Same atlas and vertex colours as soldier.gdshader.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform vec3 team : source_color = vec3(0.02, 0.1, 0.63);

void fragment() {
	vec4 t = texture(atlas, UV);
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	vec3 c = mix(t.rgb, team * (0.35 + 1.5 * dot(t.rgb, vec3(0.3, 0.59, 0.11))), k);
	bool baked = COLOR.g < 0.99 || COLOR.b < 0.99;
	float open = baked ? COLOR.r : 1.0;
	if (baked) {
		c = mix(c, c * 1.45 + 0.025, COLOR.g * 0.45);
		c *= mix(vec3(0.34, 0.30, 0.32), vec3(1.0), smoothstep(0.05, 0.95, open));
	}
	ALBEDO = c; ROUGHNESS = 0.8;
	AO = open; AO_LIGHT_AFFECT = 0.3;
	RIM = 0.35 * open; RIM_TINT = 0.6;
	EMISSION = t.rgb * UV2.y * 1.6;
}
