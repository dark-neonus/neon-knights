shader_type spatial;
render_mode cull_disabled;
#include "world.gdshaderinc"
// Rocks, caves, bridges and watchtowers: material of the ground pictures, laid on from three sides in world space, so pieces melt into the cliffs.
// Vertex colour: tint, with baked shade; alpha: how much light gets there (0 deep in a cave).
uniform float layer = 3.0;
uniform float grain = 13.0; // metres of one picture
uniform float tone = 1.0; // for stones without a colour of their own
uniform float mossy = 0.6;
uniform bool natural = true; // takes the colours of the map's rock
uniform bool cut = false; // cave: ends where the hill ends
varying vec3 at;
varying vec3 side;

#include "res://shaders/cloud.gdshaderinc"
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	side = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	cloud = cloud_over((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	if (cut && at.y > ground_height(at.xz) + 0.02) discard;
	vec3 n = normalize(side) * (FRONT_FACING && cut ? -1.0 : 1.0);
	vec3 w = pow(abs(n), vec3(5.0));
	w /= w.x + w.y + w.z;
	float b = texture(noise_map, at.xz / 31.0).g;
	float a = texture(noise_map, at.xz / 190.0).r;
	float y = natural ? at.y + (b - 0.5) * 1.8 + (a - 0.5) * 9.0 : at.y;
	vec4 sx = texture(ground_tex, vec3(at.z / grain, -y / grain, layer));
	vec4 sz = texture(ground_tex, vec3(at.x / grain, -y / grain, layer));
	vec4 sy = texture(ground_tex, vec3(at.xz / (natural ? 5.0 : grain), natural ? 2.0 : layer));
	vec4 t = sx * w.x + sz * w.z + sy * w.y;
	vec3 col = COLOR.rgb * tone;
	if (natural) {
		float band = texture(noise_map, vec2((at.x + at.z) / 310.0, y / 17.0)).r;
		float rib = texture(noise_map, vec2((at.x - at.z) / 34.0, at.y / 260.0)).g;
		col *= mix(rock_low, rock_high, clamp(0.55 * smoothstep(0.34, 0.62, band) + 0.55 * smoothstep(0.35, 0.65, rib), 0.0, 1.0));
	}
	if (cut) col *= 1.7;
	if (natural) {
		col *= (0.30 + 1.4 * t.b) * mix(0.55, 1.0, smoothstep(0.05, 0.35, t.a));
	} else {
		col *= (0.62 + 0.8 * t.b) * mix(0.75, 1.0, smoothstep(0.05, 0.35, t.a));
		// Courses of squared stones on the walls.
		vec2 q = vec2(w.x > w.z ? at.z : at.x, at.y) / vec2(1.05, 0.52);
		q.x += 0.5 * mod(floor(q.y), 2.0);
		vec2 e = min(fract(q), 1.0 - fract(q)) * vec2(1.05, 0.52);
		float fine = smoothstep(70.0, 20.0, length(VERTEX)) * (1.0 - smoothstep(0.35, 0.6, w.y));
		vec2 id = floor(q);
		col *= mix(1.0, (0.80 + 0.40 * fract(sin(dot(id, vec2(12.9, 78.2))) * 437.5)) * mix(0.42, 1.0, smoothstep(0.0, 0.055, min(e.x, e.y) + (t.b - 0.5) * 0.03)), fine);
	}
	float close = natural && near_reach > 0.0 ? smoothstep(near_reach, near_reach * 0.3, length(VERTEX)) : 0.0;
	vec2 fine = vec2(0.0);
	if (close > 0.0) {
		vec2 r = w.y > max(w.x, w.z) ? at.xz / 1.3 : vec2(w.x > w.z ? at.z : at.x, -at.y) / 1.7;
		vec4 tint = vec4(1.0, 1.0, 1.0, 0.5);
		near_ground(tint, fine, r, dFdx(r), dFdy(r), w.y > max(w.x, w.z) && cut ? 1.0 : 3.0, 1.0);
		col *= mix(vec3(1.0), tint.rgb * mix(0.55, 1.12, smoothstep(0.0, 0.55, tint.a)), close);
	}
	float up = n.y + (t.a - 0.5) * 0.5;
	col = mix(col, grass_low * 1.2, mossy * smoothstep(0.55, 0.85, up) * COLOR.a);
	float dead = deadness(at.xz, 0.0);
	col = mix(col, vec3(dot(col, vec3(0.3, 0.55, 0.15))) * vec3(0.36, 0.34, 0.38), dead * 0.85);
	col *= 1.0 - 0.36 * wet * COLOR.a;
	col = mix(col, vec3(0.80, 0.85, 0.92), snow * smoothstep(0.45, 0.80, up) * smoothstep(0.6, 0.95, COLOR.a));
	ALBEDO = col * mix(1.0, shade_of_clouds(at.xz, TIME), COLOR.a);
	vec2 q = (t.xy - 0.5) * 1.6 + fine * 1.1 * close;
	vec3 lean = w.x > max(w.y, w.z) ? vec3(0.0, q.y, q.x) : (w.z > w.y ? vec3(q.x, q.y, 0.0) : vec3(q.x, 0.0, -q.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n + lean * smoothstep(160.0, 30.0, length(VERTEX))), 0.0)).xyz);
	AO = COLOR.a;
	AO_LIGHT_AFFECT = 0.5;
	ROUGHNESS = mix(0.9, 0.7, wet);
	SPECULAR = 0.2;
	LIT(SPECULAR, 0.0, vec3(0.0));
}
