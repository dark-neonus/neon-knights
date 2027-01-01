shader_type spatial;
// Old standing stones of the gates: the rock of the ground pictures laid on from three sides, cracks, and moss on top and in damp places.
// Vertex colour: how pale the stone is. Coordinates of the gate itself, so it looks the same on a field and on the title page.
uniform sampler2DArray ground_tex : filter_linear_mipmap_anisotropic, repeat_enable; // xy lean, z light and dark, w height
uniform sampler2DArray near_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform vec3 moss : source_color = vec3(0.25, 0.31, 0.15);
uniform float grain = 5.0; // metres of one picture
varying vec3 at;
varying vec3 side;

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	at = VERTEX;
	side = NORMAL;
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 n = normalize(side);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec3 p = at / grain;
	vec4 t = texture(ground_tex, vec3(p.z, -p.y, 3.0)) * w.x + texture(ground_tex, vec3(p.x, -p.y, 3.0)) * w.z + texture(ground_tex, vec3(p.xz, 3.0)) * w.y;
	vec2 q = (w.x > max(w.y, w.z) ? at.zy : (w.y > w.z ? at.xz : at.xy)) / 1.6;
	vec4 fine = texture(near_tex, vec3(q, 3.0));
	float wide = texture(noise_map, (q + 0.37 * at.z) / 4.3).g;
	vec3 col = pow(COLOR.rgb, vec3(2.2)) * 1.5 * (0.40 + 1.25 * t.b) * mix(0.50, 1.0, smoothstep(0.05, 0.35, t.a));
	col *= mix(vec3(0.72), vec3(1.25), smoothstep(0.1, 0.8, fine.a));
	col *= mix(vec3(0.82, 0.86, 0.95), vec3(1.12, 1.04, 0.92), smoothstep(0.35, 0.65, wide));
	float grown = smoothstep(0.50, 0.66, wide * 0.75 + 0.30 * n.y + (t.a - 0.5) * 0.30 + 0.16);
	col = mix(col, moss * (0.45 + 1.0 * t.b), 0.85 * grown);
	ALBEDO = col;
	vec2 b = (t.xy - 0.5) * 1.5;
	vec3 lean = w.x > max(w.y, w.z) ? vec3(0.0, b.y, b.x) : (w.z > w.y ? vec3(b.x, b.y, 0.0) : vec3(b.x, 0.0, -b.y));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(n + lean), 0.0)).xyz);
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
