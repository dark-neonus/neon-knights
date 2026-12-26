shader_type spatial;
// Skins a MultiMesh soldier from a baked bone texture.
// CUSTOM0 = bone A, bone B, weight A, weight B.
// INSTANCE_CUSTOM = frame row, team, hit flash, 1 dead or below 0 frozen.
uniform sampler2D bones : filter_nearest, repeat_disable;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform vec3 team_a : source_color = vec3(0.02, 0.1, 0.63);
uniform vec3 team_b : source_color = vec3(0.52, 0.02, 0.02);
varying flat vec3 team;
varying flat float flash;
varying flat float cold;
uniform vec3 chill : source_color = vec3(0.45, 0.72, 1.0);

mat4 bone(int b, int row) {
	vec4 x = texelFetch(bones, ivec2(b * 3, row), 0);
	vec4 y = texelFetch(bones, ivec2(b * 3 + 1, row), 0);
	vec4 z = texelFetch(bones, ivec2(b * 3 + 2, row), 0);
	return transpose(mat4(x, y, z, vec4(0.0, 0.0, 0.0, 1.0)));
}

void vertex() {
	int row = int(INSTANCE_CUSTOM.x + 0.5);
	mat4 m = bone(int(CUSTOM0.x + 0.5), row) * CUSTOM0.z;
	if (CUSTOM0.w > 0.0) {
		m += bone(int(CUSTOM0.y + 0.5), row) * CUSTOM0.w;
	}
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = mat3(m) * NORMAL;
	team = INSTANCE_CUSTOM.y < 0.5 ? team_a : team_b;
	flash = INSTANCE_CUSTOM.z;
	cold = max(-INSTANCE_CUSTOM.w, 0.0);
}

void fragment() {
	// Team colour covers cloth: UV2.x marks whole parts, atlas alpha marks patterns (1 - 0.8 * tint).
	vec4 t = texture(atlas, UV);
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	vec3 c = mix(t.rgb, team * (0.35 + 1.5 * l), k);
	c = mix(c, chill * (0.45 + 1.1 * dot(c, vec3(0.33))), cold * 0.8);
	ALBEDO = mix(c, vec3(1.0, 0.25, 0.2), flash * 0.5);
	ROUGHNESS = 0.8 - 0.5 * cold;
	EMISSION = t.rgb * UV2.y * 1.6; // flames, ice, eyes of the undead
}
