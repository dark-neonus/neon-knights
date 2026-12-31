// Shadows of the clouds, which take light from the sun and moon only, and the lighting that goes with it: a custom
// light() replaces the engine's, so this one does the same work in short (diffuse, back light, rim, one highlight).
// vertex(): cloud = cloud_over(place in the world), one read of the picture that the simulation has too.
// fragment(): LIT(SPECULAR, rim, light from behind) with the values that light() cannot see.
global uniform sampler2D cloud_map : filter_linear, repeat_enable;
#ifndef WIND_SEEN
#define WIND_SEEN
global uniform vec4 world_clouds; // moved by (metres), 1 / metres of one repeat, share of the light taken
#endif
varying float cloud;
varying vec4 lit_back; // light from behind; a: rim
varying float lit_f0; // shine of things that are not metal
global uniform vec3 ground_bounce; // sunlight thrown back by the ground, or the blue of shadows on snow
varying vec3 lit_up; // the sky's direction in the view
varying float lit_glint; // a tiny dry sparkle of snow

#define LIT(spec, rim, back) lit_back = vec4(back, rim); lit_f0 = 0.16 * (spec) * (spec); lit_up = VIEW_MATRIX[1].xyz; lit_glint = 0.0

float cloud_over(vec3 w) { return textureLod(cloud_map, (w.xz - world_clouds.xy) * world_clouds.z, 0.0).r * world_clouds.w; }

void light() {
	float a = LIGHT_IS_DIRECTIONAL ? ATTENUATION * (1.0 - cloud) : ATTENUATION;
	float nl = dot(NORMAL, LIGHT);
	float d = clamp(nl, 0.0, 1.0) / PI;
	if (LIGHT_IS_DIRECTIONAL) { // fills only what the sun does not reach, more from below
		DIFFUSE_LIGHT += LIGHT_COLOR * ground_bounce * ((1.0 - a * clamp(nl * 2.0, 0.0, 1.0)) * (0.6 - 0.4 * dot(NORMAL, lit_up)) / PI);
		SPECULAR_LIGHT += LIGHT_COLOR * (a * lit_glint);
	}
	DIFFUSE_LIGHT += LIGHT_COLOR * a * (d + (vec3(1.0 / PI) - d) * lit_back.rgb);
	float nv = max(dot(NORMAL, VIEW), 0.001);
	if (lit_back.a > 0.0) DIFFUSE_LIGHT += LIGHT_COLOR * a * lit_back.a * pow(1.0 - min(nv, 1.0), (1.0 - ROUGHNESS) * 16.0) * mix(vec3(1.0), ALBEDO, 0.6) / PI;
	if (lit_f0 > 0.0 && nl > 0.0) { // GGX
		vec3 h = normalize(LIGHT + VIEW);
		float al = max(ROUGHNESS * ROUGHNESS, 0.01);
		float nh = max(dot(NORMAL, h), 0.0);
		float q = nh * nh * (al * al - 1.0) + 1.0;
		vec3 f0 = mix(vec3(lit_f0), ALBEDO, METALLIC);
		vec3 f = f0 + (1.0 - f0) * pow(1.0 - max(dot(LIGHT, h), 0.0), 5.0);
		float g = 0.5 / max(mix(2.0 * nl * nv, nl + nv, al), 0.001);
		SPECULAR_LIGHT += LIGHT_COLOR * a * nl * (al * al / (PI * q * q)) * g * f * SPECULAR_AMOUNT;
	}
}
