shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, unshaded, shadows_disabled;
// Ghosts of the crowd: see-through, bright along the outline, fading towards the hem. Same data as soldier.gdshader.
uniform sampler2D bones : filter_nearest, repeat_disable;
uniform sampler2D atlas : source_color, filter_linear_mipmap;
uniform vec3 team_a : source_color = vec3(0.030, 0.140, 0.38);
uniform vec3 team_b : source_color = vec3(0.38, 0.024, 0.020);
uniform vec3 chill : source_color = vec3(0.45, 0.72, 1.0);
instance uniform float shine = 1.0; // see soldier.gdshader
uniform vec3 pale : source_color = vec3(0.62, 0.90, 0.84);
varying flat vec3 team;
varying flat vec3 state; // hit, dead, frozen
varying vec2 at; // height above the ground at rest, own time
varying float thin; // skirt and sleeves

mat4 bone(int b, int row) {
	return transpose(mat4(texelFetch(bones, ivec2(b * 3, row), 0), texelFetch(bones, ivec2(b * 3 + 1, row), 0), texelFetch(bones, ivec2(b * 3 + 2, row), 0), vec4(0.0, 0.0, 0.0, 1.0)));
}

void vertex() {
	int row = int(INSTANCE_CUSTOM.x + 0.5);
	mat4 m = bone(int(CUSTOM0.x + 0.5), row) * CUSTOM0.z;
	if (CUSTOM0.w > 0.0) m += bone(int(CUSTOM0.y + 0.5), row) * CUSTOM0.w;
	at = vec2(VERTEX.y, TIME + float(INSTANCE_ID % 97) * 1.7);
	thin = max(smoothstep(0.17, 0.24, abs(VERTEX.x)), smoothstep(1.02, 0.92, VERTEX.y));
	float loose = smoothstep(1.0, 0.1, VERTEX.y);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	VERTEX.xz += loose * 0.05 * vec2(sin(at.y * 2.3 + VERTEX.y * 6.0), cos(at.y * 1.9 + VERTEX.y * 5.0));
	NORMAL = normalize(mat3(m) * NORMAL);
	team = INSTANCE_CUSTOM.y < 0.5 ? team_a : team_b;
	state = vec3(INSTANCE_CUSTOM.z, max(INSTANCE_CUSTOM.w, 0.0), max(-INSTANCE_CUSTOM.w, 0.0));
}

void fragment() {
	vec4 t = texture(atlas, UV);
	float dye = max(UV2.x, (1.0 - t.a) / 0.8);
	float light = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	float mist = 0.5 + 0.5 * sin(at.x * 9.0 - at.y * 1.6 + 2.0 * sin(UV.x * 90.0 + at.y));
	vec3 c = pale * (0.16 + 0.62 * light * COLOR.r);
	c = mix(c, team * (0.5 + 1.6 * light) + pale * 0.06, dye * 0.85);
	c = mix(c, chill * 0.8, state.z * 0.7);
	c += pale * (0.95 * rim + 0.10 * mist) * mix(0.6, 1.0, shine) + t.rgb * UV2.y * (UV2.y > 0.45 ? 1.6 : 0.0) * shine;
	float black = (1.0 - smoothstep(0.008, 0.03, light)) * (1.0 - dye); // mourning cloth stays black, only its outline shines
	c = mix(c, t.rgb + pale * (0.30 * rim + 0.012), black);
	float solid = 1.0 - step(0.02, abs(UV2.y - 0.1)); // faces: their own planes of light and shade, hardly see-through
	c = mix(c, light * vec3(1.25, 1.75, 1.3) + pale * 0.22 * rim, solid);
	ALBEDO = mix(c, vec3(1.0, 0.35, 0.3), state.x * 0.5);
	float hem = smoothstep(0.02, 0.95, at.x);
	float dark = 1.0 - smoothstep(0.02, 0.10, light); // eyes and mouth stay deep
	ALPHA = clamp((0.30 + 0.16 * mist * hem + 0.60 * rim + 0.45 * dark + 0.12 * dye) * hem + step(0.45, UV2.y) * 0.5 * hem + 0.35 * black * hem, 0.0, 0.94) * (1.0 - 0.55 * state.y);
	ALPHA *= 1.0 - 0.38 * black * thin; // the mourner's skirt and sleeves let more through
	ALPHA = mix(ALPHA, 0.95 * (1.0 - 0.55 * state.y), solid);
	ALPHA *= smoothstep(0.6, 1.0, length(VERTEX)); // a ghost that walks through the player does not veil his view
}
