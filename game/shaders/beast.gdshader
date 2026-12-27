shader_type spatial;
// A beast with real bones (beast_view.gd). Same atlas and vertex colours as soldier.gdshader.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D beasts : source_color, filter_linear_mipmap_anisotropic; // creatures with a picture of their own: their UVs lie below the atlas, y from 1 to 3; the last row is the hero's
uniform bool near = false; // the beast alone, from close by: its skin in full size with folds and fur
uniform sampler2D skin : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic;
uniform float gloss = 0.12;
uniform bool own_picture = false; // built from the kit: kit.png in the place of beasts, roughness and metal by its cells
uniform vec2 surface[40];
uniform float kit_row = 0.125;
uniform vec3 team : source_color = vec3(0.02, 0.1, 0.63);

void fragment() {
	bool hide = UV.y > 1.0;
	vec4 t;
	if (hide && near) {
		vec2 at = (UV - vec2(0.5, 1.0)) * 2.0;
		t = vec4(texture(skin, at).rgb, 1.0);
		NORMAL_MAP = texture(bumps, at).rgb; NORMAL_MAP_DEPTH = 1.0;
	} else t = UV.y > 1.0 ? textureGrad(beasts, vec2(UV.x, (UV.y - 1.0) / 2.0), dFdx(UV) * vec2(1.0, 0.5), dFdy(UV) * vec2(1.0, 0.5)) : textureGrad(atlas, UV, dFdx(UV), dFdy(UV));
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	vec3 c = mix(t.rgb, team * (0.35 + 1.5 * dot(t.rgb, vec3(0.3, 0.59, 0.11))), k);
	bool baked = COLOR.g < 0.99 || COLOR.b < 0.99;
	float open = baked ? (hide ? COLOR.r : max(COLOR.r, 0.5)) : 1.0; // the deck has a floor one can see
	if (baked) {
		c = mix(c, c * 1.45 + 0.025, COLOR.g * 0.45);
		c *= mix(vec3(0.20, 0.165, 0.19), vec3(1.0), smoothstep(0.12, 0.98, open));
	}
	ALBEDO = c; ROUGHNESS = hide && near ? 0.8 - gloss : 0.8;
	if (own_picture && hide) {
		int cell = clamp(int((UV.y - 1.0) / 2.0 / kit_row) * 4 + int(UV.x * 4.0), 0, 39);
		ROUGHNESS = surface[cell].x; METALLIC = surface[cell].y;
	}
	AO = open * open * (1.6 - 0.6 * open); AO_LIGHT_AFFECT = 0.5; // also in the sun, so that the shape reads
	RIM = 0.35 * open; RIM_TINT = 0.6;
	EMISSION = t.rgb * UV2.y * 1.6;
}
