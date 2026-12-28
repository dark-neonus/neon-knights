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

uniform bool mapped = false; // baked maps of its own (kit/beast_maps.py): R occlusion, G relief, B colour factor / 2, A roughness
uniform sampler2D maps : filter_linear_mipmap_anisotropic;
uniform float relief = 0.6; // metres that the whole range of G stands for

varying vec3 rise; // height above the feet, how far the surface looks up, how far it looks down
varying vec2 own_uv;

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	float up = normalize(NORMAL).y;
	rise = vec3(VERTEX.y, max(up, 0.0), max(-up, 0.0));
	own_uv = CUSTOM0.xy;
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	SPECULAR = 0.5;
	bool hide = UV.y > 1.0;
	vec4 t;
	if (hide && near) {
		vec2 at = (UV - vec2(0.5, 1.0)) * 2.0;
		t = vec4(texture(skin, at).rgb, 1.0);
		NORMAL_MAP = texture(bumps, at).rgb; NORMAL_MAP_DEPTH = 1.0;
	} else t = UV.y > 1.0 ? textureGrad(beasts, vec2(UV.x, (UV.y - 1.0) / 2.0), dFdx(UV) * vec2(1.0, 0.5), dFdy(UV) * vec2(1.0, 0.5)) : textureGrad(atlas, UV, dFdx(UV), dFdy(UV));
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	vec3 dyed = team * (0.30 + 1.9 * l); // the same deep dye as on the men
	dyed = mix(dyed, vec3(dot(dyed, vec3(0.3, 0.59, 0.11))) * vec3(1.15, 1.08, 0.95), 0.18 + 0.25 * smoothstep(0.35, 0.8, l));
	vec3 c = mix(t.rgb, dyed, k);
	bool baked = COLOR.g < 0.99 || COLOR.b < 0.99;
	float open = baked ? (hide ? COLOR.r : max(COLOR.r, 0.5)) : 1.0; // the deck has a floor one can see
	vec4 own = mapped ? texture(maps, own_uv) : vec4(1.0, 0.5, 0.5, 0.8);
	if (mapped) open = 1.0; // the maps say it better than the corners
	if (baked && !mapped) {
		c = mix(c, c * 1.45 + 0.025, COLOR.g * 0.45);
		c *= mix(vec3(0.46, 0.42, 0.46), vec3(1.0), smoothstep(0.12, 0.98, open)); // softer than on the men: their shadows are as wide as houses
	}
	// Wide faces have few corners to carry the baked shade: the form is drawn by where they look and how high they are.
	float form = mix(1.0, 0.72, smoothstep(0.05, 0.85, rise.z)) * mix(0.94, 1.12, rise.y); // belly and undersides dark, back light
	form *= mix(0.82, 1.0, smoothstep(0.0, 0.6, rise.x)); // dust and shade of the ground on the legs
	c *= mix(vec3(form * 0.96, form * 0.97, mix(form, 1.0, 0.12)), vec3(1.0), UV2.y); // shade a little cool; what glows stays
	if (mapped) {
		c *= mix(own.b * 2.0, 1.0, UV2.y);
		open = own.r;
		c *= mix(vec3(0.55, 0.52, 0.55), vec3(1.0), smoothstep(0.2, 0.95, open));
	}
	ALBEDO = c; ROUGHNESS = hide && near ? 0.8 - gloss : 0.8;
	if (own_picture && hide) {
		int cell = clamp(int((UV.y - 1.0) / 2.0 / kit_row) * 4 + int(UV.x * 4.0), 0, 39);
		ROUGHNESS = surface[cell].x; METALLIC = surface[cell].y;
		float h = l * 0.05; // the picture's own light and dark as relief, as on the men but seven times as large
		vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX), r1 = cross(sy, NORMAL), r2 = cross(NORMAL, sx);
		float det = dot(sx, r1);
		NORMAL = normalize(abs(det) * NORMAL - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2));
	}
	if (mapped) {
		ROUGHNESS = max(own.a, 0.66); METALLIC *= 0.4; // shell and armour dull: rough relief in the sun glitters like gold
		// the relief, on a frame made from how the picture's UV runs over the face (no tangents needed, follows the skin)
		vec2 px = 1.0 / vec2(textureSize(maps, 0));
		float hu = (texture(maps, own_uv + vec2(px.x, 0.0)).g - texture(maps, own_uv - vec2(px.x, 0.0)).g) * relief / (2.0 * px.x);
		float hv = (texture(maps, own_uv + vec2(0.0, px.y)).g - texture(maps, own_uv - vec2(0.0, px.y)).g) * relief / (2.0 * px.y);
		vec3 dp1 = dFdx(VERTEX), dp2 = dFdy(VERTEX), r1 = cross(dp2, NORMAL), r2 = cross(NORMAL, dp1);
		vec2 du1 = dFdx(own_uv), du2 = dFdy(own_uv);
		float det = dot(dp1, r1);
		vec3 grad = sign(det) * (r1 * (du1.x * hu + du1.y * hv) + r2 * (du2.x * hu + du2.y * hv));
		NORMAL = normalize(abs(det) * NORMAL - grad);
	}
	AO = mix(0.45, 1.0, open * open * (1.6 - 0.6 * open)); AO_LIGHT_AFFECT = 0.5; // also in the sun, so that the shape reads
	RIM = 0.35 * open; RIM_TINT = 0.6;
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	EMISSION = t.rgb * UV2.y * 1.6 + c * (0.035 + 0.05 * facing) * open; // light thrown back by the ground: the form reads on the side away from the sun
	LIT(SPECULAR, 0.0, vec3(0.0));
}
