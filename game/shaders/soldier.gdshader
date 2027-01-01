shader_type spatial;
// Skins a MultiMesh soldier from a baked bone texture.
// CUSTOM0 = bone A, bone B, weight A, weight B.
// INSTANCE_CUSTOM = frame row, team, hit flash, 1 dead or below 0 frozen.
uniform sampler2D bones : filter_nearest, repeat_disable;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D beasts : source_color, filter_linear_mipmap_anisotropic; // creatures with a picture of their own: their UVs lie below the atlas, y from 1 to 3; the last row is the hero's
uniform sampler2D lent : source_color, filter_linear_mipmap_anisotropic; // the other one of beasts and kit, for a weapon taken over from such a unit: u is 2 higher
const vec3 FIST_R = vec3(-0.8188, 1.4239, -0.07); // the right fist in the pose the meshes are made in
uniform bool own_picture = false; // units built from the kit of their people: its picture is in the place of beasts
uniform float kit_row = 0.25; // height of a row of four cells on a kit picture
uniform vec2 surface[40]; // roughness and metalness of each of its cells
uniform sampler2D shade : filter_linear_mipmap, hint_default_white; // baked shade of the hero from close by, CUSTOM1 is the place on it
uniform bool mapped = false; // baked maps of its own (kit/unit_maps.py): R occlusion, G relief, B colour factor / 2, A roughness
uniform sampler2D maps : filter_linear_mipmap_anisotropic;
uniform float relief = 0.05; // metres that the whole range of G stands for, deeper than baked so that it shows from a few steps
uniform sampler2D crest : source_color, filter_linear_mipmap_anisotropic, repeat_disable, hint_default_transparent; // of his commander, for the banners on backs: there u is 4 higher (unit_library.gd)
varying vec2 own_uv; // place on the maps; 0 on the coarse levels, which never read them
uniform vec3 team_a : source_color = vec3(0.064, 0.116, 0.250); // dark navy
uniform vec3 team_b : source_color = vec3(0.250, 0.050, 0.042); // wine red
varying flat vec3 team;
varying vec2 near;
varying flat float flash;
varying flat float cold;
varying flat float who;
uniform vec3 chill : source_color = vec3(0.45, 0.72, 1.0);
instance uniform float shine = 1.0; // how strongly the glowing parts of this kind of unit shine (army.gd)

mat4 bone(int b, int row) {
	vec4 x = texelFetch(bones, ivec2(b * 3, row), 0);
	vec4 y = texelFetch(bones, ivec2(b * 3 + 1, row), 0);
	vec4 z = texelFetch(bones, ivec2(b * 3 + 2, row), 0);
	return transpose(mat4(x, y, z, vec4(0.0, 0.0, 0.0, 1.0)));
}

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	near = CUSTOM1.xy;
	own_uv = CUSTOM1.zw;
	int row = int(INSTANCE_CUSTOM.x + 0.5);
	mat4 m = bone(int(CUSTOM0.x + 0.5), row) * CUSTOM0.z;
	if (CUSTOM0.w > 0.0) {
		m += bone(int(CUSTOM0.y + 0.5), row) * CUSTOM0.w;
	}
	if (CUSTOM0.x == 10.0 && CUSTOM0.y == 14.0) { // the middle of a bowstring (kit/core.py): into the right hand while it draws
		m = bone(10, row);
		vec3 pull = transpose(mat3(m)) * ((bone(14, row) * vec4(FIST_R, 1.0)).xyz - m[3].xyz) - VERTEX;
		float back = dot(pull, vec3(-0.9858, -0.0045, 0.1677)); // behind the string, towards the archer
		float side = abs(dot(pull, vec3(-0.0036, 1.0, 0.0062))), along = abs(dot(pull, vec3(0.1677, -0.0055, 0.9858)) - 0.08);
		VERTEX += pull * smoothstep(0.0, 0.08, back) * (1.0 - smoothstep(0.6, 0.75, back)) * (1.0 - smoothstep(0.22, 0.34, side)) * (1.0 - smoothstep(0.22, 0.36, along));
	}
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = mat3(m) * NORMAL;
	who = float(INSTANCE_ID % 97) * 1.7;
	// Flames lick upwards: COLOR.b runs from 0 at the root to 1 at the tip. Meshes without baked colours are white.
	float lick = UV2.y > 0.0 && COLOR.g < 0.99 ? COLOR.b * COLOR.b : 0.0;
	if (lick > 0.0) {
		float t = TIME * 9.0 + who;
		VERTEX += lick * vec3(sin(t + VERTEX.y * 7.0) * 0.045, 0.05 + 0.07 * sin(t * 1.7 + VERTEX.x * 9.0) * sin(t * 0.63), cos(t * 0.8 + VERTEX.y * 6.0) * 0.045);
	}
	team = INSTANCE_CUSTOM.y < 0.5 ? team_a : team_b;
	flash = INSTANCE_CUSTOM.z;
	cold = max(-INSTANCE_CUSTOM.w, 0.0);
	cloud = cloud_over(MODEL_MATRIX[3].xyz); // the whole man at once
}

void fragment() {
	SPECULAR = 0.5;
	if (UV2.y > 0.0 && dot(VERTEX, VERTEX) < 0.8) discard; // a neighbour's glowing arrow or eyes right at the player's eye would smear a streak across the view
	// Team colour covers cloth: UV2.x marks whole parts, atlas alpha marks patterns (1 - 0.8 * tint).
	bool arms = UV.x > 3.0;
	bool borrowed = UV.x > 1.5 && !arms;
	vec2 uv = borrowed ? UV - vec2(2.0, 0.0) : UV;
	vec2 half_uv = vec2(uv.x, (uv.y - 1.0) / 2.0), dx = dFdx(UV) * vec2(1.0, 0.5), dy = dFdy(UV) * vec2(1.0, 0.5);
	vec4 t;
	vec4 sign_on = vec4(0.0);
	if (arms) { sign_on = texture(crest, UV - vec2(4.0, 0.0)); uv.y = 0.0; t = vec4(vec3(0.42), 0.2); }
	else if (uv.y <= 1.0) t = textureGrad(atlas, uv, dFdx(UV), dFdy(UV));
	else if (borrowed) t = textureGrad(lent, half_uv, dx, dy);
	else t = textureGrad(beasts, half_uv, dx, dy);
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	vec3 dyed = team * (0.30 + 1.9 * l); // deep dye: folds and wear of the cloth stay, light places fade a little
	dyed = mix(dyed, vec3(dot(dyed, vec3(0.3, 0.59, 0.11))) * vec3(1.15, 1.08, 0.95), 0.18 + 0.25 * smoothstep(0.35, 0.8, l));
	dyed *= mix(1.0, COLOR.a * COLOR.a, 0.8); // the hems of the cloth are dirty
	vec3 c = mix(t.rgb, dyed, k);
	c = mix(c, sign_on.rgb * 0.8, sign_on.a);
	c = mix(c, chill * (0.45 + 1.1 * dot(c, vec3(0.33))), cold * 0.8);
	bool baked = COLOR.g < 0.99 || COLOR.b < 0.99;
	float open = baked ? near.x > 0.0 ? textureGrad(shade, near, dFdx(near), dFdy(near)).r : COLOR.r : 1.0;
	bool own = mapped && own_uv.x > 0.0;
	vec4 m = own ? texture(maps, own_uv) : vec4(1.0, 0.5, 0.5, 0.8);
	if (own) {
		float f = mix(m.b * 2.0, 1.0, UV2.y);
		c *= f * mix(vec3(1.0, 0.93, 0.82), vec3(1.0), smoothstep(0.55, 0.95, f)); // what is much darker is dirt: a little brown
		open = m.r;
		c *= mix(vec3(0.24, 0.21, 0.24), vec3(1.0), smoothstep(0.25, 1.0, open));
	}
	if (baked && !own) {
		c = mix(c, c * 1.45 + 0.025, COLOR.g * 0.45); // worn edges
		c *= mix(vec3(0.20, 0.165, 0.19), vec3(1.0), smoothstep(0.12, 0.98, open)); // hidden places, a little warm
	}
	c *= COLOR.a; // darker towards the ground (units on a kit; 1 elsewhere)
	ALBEDO = mix(c, c * vec3(1.15, 0.72, 0.68) + vec3(0.02, 0.0, 0.0), flash); // a hint only, he is not painted red
	ROUGHNESS = 0.8 - 0.5 * cold;
	if (!own_picture && !borrowed && uv.y > 2.5 && uv.x > 0.5) { // sheet of the hero: gold and engraved plate shine, his face and hair a little
		bool plate = uv.y > 2.75 && !(uv.x > 0.75 && uv.y > 2.875);
		ROUGHNESS = plate ? 0.36 : 0.62; METALLIC = plate ? 0.45 : 0.0; SPECULAR = plate ? 0.6 : 0.4;
	}
	if (own_picture && !borrowed && !arms && uv.y > 1.0) {
		int cell = clamp(int((UV.y - 1.0) / 2.0 / kit_row) * 4 + int(UV.x * 4.0), 0, 39);
		ROUGHNESS = surface[cell].x - 0.5 * cold; METALLIC = surface[cell].y;
		if (near.x > 0.0) { // close by: the picture's own light and dark as a slight relief, no extra reads
			float h = l * 0.0035;
			vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX), r1 = cross(sy, NORMAL), r2 = cross(NORMAL, sx);
			float det = dot(sx, r1);
			NORMAL = normalize(abs(det) * NORMAL - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2));
		}
	}
	if (own) { // the relief, on a frame made from how the picture's UV runs over the face, as on the giants
		ROUGHNESS = max(m.a, 0.66) - 0.5 * cold; METALLIC *= 0.4;
		vec2 px = 1.0 / vec2(textureSize(maps, 0));
		float hu = (texture(maps, own_uv + vec2(px.x, 0.0)).g - texture(maps, own_uv - vec2(px.x, 0.0)).g) * relief / (2.0 * px.x);
		float hv = (texture(maps, own_uv + vec2(0.0, px.y)).g - texture(maps, own_uv - vec2(0.0, px.y)).g) * relief / (2.0 * px.y);
		vec3 dp1 = dFdx(VERTEX), dp2 = dFdy(VERTEX), r1 = cross(dp2, NORMAL), r2 = cross(NORMAL, dp1);
		vec2 du1 = dFdx(own_uv), du2 = dFdy(own_uv);
		float det = dot(dp1, r1);
		vec3 grad = sign(det) * (r1 * (du1.x * hu + du1.y * hv) + r2 * (du2.x * hu + du2.y * hv));
		NORMAL = normalize(abs(det) * NORMAL - grad);
	}
	AO = open * open * (1.6 - 0.6 * open); AO_LIGHT_AFFECT = 0.5; // also in the sun, so that the shape reads
	RIM = 0.35 * open; RIM_TINT = 0.6; // light catches the outline and lifts men off the ground behind
	float fire = UV2.y > 0.0 && COLOR.g < 0.99 ? COLOR.b : 0.0;
	float beat = fire > 0.0 ? 0.75 + 0.45 * sin(TIME * 13.0 + who - fire * 9.0) * sin(TIME * 7.1 + who * 2.0 - fire * 5.0) : 1.0;
	EMISSION = mix(t.rgb, t.rgb * t.rgb * 1.3, fire * 0.7) * UV2.y * 1.6 * beat * (1.0 + 0.5 * (1.0 - fire) * step(0.001, fire)) * shine; // flames, ice, eyes of the undead
	LIT(SPECULAR, RIM, vec3(0.0));
}
