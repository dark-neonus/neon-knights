shader_type spatial;
render_mode cull_disabled;
#include "world.gdshaderinc"
#include "sky.gdshaderinc"
uniform sampler2D ripple_map : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float sparkle = 0.0;
uniform vec3 shallow = vec3(0.045, 0.27, 0.28);
uniform vec3 deep = vec3(0.008, 0.100, 0.165);
uniform float rain = 0.0;
uniform vec4 falls_at[8]; // foot of the waterfalls: x, z, reach; number of all in the first
uniform sampler2D seen_depth : hint_depth_texture, filter_nearest;
uniform bool trees = true; // what stands on the bank is seen in the water
varying vec2 pos;

float eye_depth(vec2 uv, mat4 back) {
	vec4 p = back * vec4(uv * 2.0 - 1.0, textureLod(seen_depth, uv, 0.0).r, 1.0);
	return -p.z / p.w;
}

// How much of a dark bank is seen. Only the depth is read: a copy of the whole picture for its colours would cost 0.5 ms everywhere.
// Follows the mirrored look through the picture itself: fourteen steps, each longer than the last, then the place between the last two. Nothing off the screen can be found.
float banks(vec3 from, vec3 way, mat4 lens, mat4 back, float luck) {
	float l = 0.6 + 0.12 * luck; float last = 0.0;
	for (int i = 0; i < 14; i++) {
		vec3 p = from + way * l;
		if (p.z > -0.3) break;
		vec4 q = lens * vec4(p, 1.0);
		vec2 uv = q.xy / q.w * 0.5 + 0.5;
		if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) break;
		float behind = -p.z - eye_depth(uv, back);
		if (behind > 0.0 && behind < 1.0 + l * 0.35) {
			float in_front = last; float inside = l;
			for (int k = 0; k < 4; k++) {
				float m = (in_front + inside) * 0.5; p = from + way * m; q = lens * vec4(p, 1.0); vec2 at = q.xy / q.w * 0.5 + 0.5;
				if (-p.z > eye_depth(at, back)) { inside = m; uv = at; } else in_front = m;
			}
			vec2 rim = smoothstep(vec2(0.0), vec2(0.08), uv) * smoothstep(vec2(0.0), vec2(0.08), 1.0 - uv);
			return rim.x * rim.y;
		}
		last = l; l *= 1.42;
	}
	return 0.0;
}

void vertex() { pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }

void fragment() {
	float depth = -ground_height(pos);
	if (depth < -0.12) discard;
	float t = TIME;
	float a = texture(noise_map, pos / 5.5 + vec2(t * 0.021, t * 0.034)).g;
	float b = texture(noise_map, pos / 3.4 - vec2(t * 0.037, t * 0.012)).g;
	float c = texture(noise_map, pos / 41.0 + vec2(-t * 0.008, t * 0.011)).r;
	float w = a + b;
	vec2 r1 = texture(ripple_map, pos / 7.0 + vec2(t * 0.019, t * 0.031)).xy * 2.0 - 1.0;
	vec2 r2 = texture(ripple_map, pos.yx / 2.9 - vec2(t * 0.043, t * 0.017)).xy * 2.0 - 1.0;
	vec2 rr = r1 + r2 * 0.8;
	vec3 n = normalize(vec3(rr.x * 0.16, 1.0, rr.y * 0.16));
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fres = 0.02 + 0.46 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0); // weak: a full mirror looks like metal
	vec3 r = reflect(-v, n);
	vec3 mirror = sky_colour(normalize(vec3(r.x, max(abs(r.y), 0.04), r.z)), false);
	if (trees && fres > 0.05 && VERTEX.z > -140.0) {
		vec3 calm = normalize(vec3(rr.x * 0.05, 1.0, rr.y * 0.05)); // the ripples of the sky would tear it to pieces
		float bank = banks(VERTEX, normalize((VIEW_MATRIX * vec4(reflect(-v, calm), 0.0)).xyz), PROJECTION_MATRIX, INV_PROJECTION_MATRIX, fract(w * 7.0));
		mirror = mix(mirror, dot(horizon, vec3(0.33)) * vec3(0.20, 0.23, 0.15), bank * 0.85 * smoothstep(140.0, 90.0, -VERTEX.z));
	}

	vec3 col = mix(shallow, deep, smoothstep(0.1, 1.25, depth + (c - 0.5) * 0.5));
	// Painted ripples: flat lighter and darker patches with crisp edges.
	col = mix(col, vec3(dot(col, vec3(0.3, 0.5, 0.2))), rain * 0.5);
	col *= 1.0 - 0.07 * smoothstep(0.90, 0.94, 1.95 - w - c * 0.2);
	col += vec3(0.020, 0.035, 0.035) * smoothstep(1.12, 1.16, w);
	// River water: muted green-blue, greyer under a grey or snowy sky.
	col = mix(vec3(dot(col, vec3(0.3, 0.5, 0.2))), col, 0.62 - 0.27 * snow) * vec3(1.06, 0.96, 0.86);
	col *= 0.50 + 0.45 * clamp(dot(horizon, vec3(0.6)), 0.0, 1.0);
	mirror = mix(mirror, col * 2.2 * dot(mirror, vec3(0.6)) / max(dot(col, vec3(0.6)), 0.02) * 0.45, 0.22); // takes on the water's own colour
	mirror += sun_glow * sparkle * 5.0 * smoothstep(0.965, 0.985, dot(normalize(vec3(-v.x, v.y, -v.z) + vec3(rr.x, 0.0, rr.y) * 0.55), sun_dir));
	// Foam: one line at the shore and one that wanders in and out.
	float edge = depth + (w - 1.0) * 0.22;
	float wave = 0.22 + 0.13 * sin(t * 0.9 + c * 14.0);
	float foam = 1.0 - smoothstep(0.03, 0.06, edge);
	foam = max(foam, (1.0 - smoothstep(0.01, 0.03, abs(edge - wave))) * 0.55);
	// White water where a brook falls in.
	for (int i = 0; i < int(falls_at[0].w); i++) {
		float far = distance(pos, falls_at[i].xy) / falls_at[i].z;
		if (far < 1.0) foam = max(foam, smoothstep(0.75 + far * 0.5, 0.95 + far * 0.45, w * 0.5 + 0.30 + 0.12 * sin(far * 26.0 - t * 5.0)));
	}
	col = mix(col, vec3(0.80, 0.87, 0.88), foam);
	if (rain > 0.0) {
		vec3 drop = texelFetch(noise_map, ivec2(mod(floor(pos * 7.0), 256.0)), 0).rgb;
		float ring = abs(length(fract(pos * 7.0) - 0.5) - fract(t * 1.3 + drop.r * 7.0 + drop.b * 3.0) * 0.45);
		col += rain * 0.05 * step(drop.g, 0.5) * smoothstep(22.0, 5.0, length(VERTEX)) * (1.0 - smoothstep(0.02, 0.05, ring));
	}
	mirror += vec3(3.0, 2.8, 2.3) * sparkle * smoothstep(1.02, 1.12, rr.x * 1.3 + rr.y * 0.7) * smoothstep(0.02, 0.10, fres);
	ALBEDO = col * (1.0 - fres);
	EMISSION = mirror * fres * (1.0 - foam);
	ALPHA = clamp(max(smoothstep(-0.02, 0.8, depth) * 0.45 + 0.45 + fres * 0.4, foam), 0.0, 0.97) * smoothstep(-0.12, 0.0, depth);
	ROUGHNESS = mix(0.55, 0.8, foam);
	SPECULAR = 0.07;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
