shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/classic/world.gdshaderinc"
uniform vec3 sky_tint = vec3(0.45, 0.62, 0.78);
uniform vec3 shallow = vec3(0.045, 0.27, 0.28);
uniform vec3 deep = vec3(0.008, 0.100, 0.165);
uniform float rain = 0.0;
varying vec2 pos;

void vertex() { pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }

void fragment() {
	float depth = -ground_height(pos);
	if (depth < -0.12) discard;
	float t = TIME;
	float a = texture(noise_map, pos / 5.5 + vec2(t * 0.021, t * 0.034)).g;
	float b = texture(noise_map, pos / 3.4 - vec2(t * 0.037, t * 0.012)).g;
	float c = texture(noise_map, pos / 41.0 + vec2(-t * 0.008, t * 0.011)).r;
	float w = a + b;
	vec3 n = normalize(vec3((a - 0.5) * 0.22, 1.0, (b - 0.5) * 0.22));
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 4.0);

	vec3 col = mix(shallow, deep, smoothstep(0.2, 2.6, depth + (c - 0.5)));
	// Painted ripples: flat lighter and darker patches with crisp edges.
	col = mix(col, vec3(dot(col, vec3(0.3, 0.5, 0.2))), rain * 0.5);
	col *= 1.0 - 0.22 * smoothstep(0.90, 0.94, 1.95 - w - c * 0.2);
	col += vec3(0.055, 0.095, 0.095) * smoothstep(1.12, 1.16, w);
	col = mix(col, sky_tint, 0.05 + 0.50 * fres);
	// Foam: one line at the shore and one that wanders in and out.
	float edge = depth + (w - 1.0) * 0.22;
	float wave = 0.22 + 0.13 * sin(t * 0.9 + c * 14.0);
	float foam = 1.0 - smoothstep(0.05, 0.09, edge);
	foam = max(foam, (1.0 - smoothstep(0.02, 0.05, abs(edge - wave))) * 0.7);
	// Broken water where it runs fast over the fords.
	foam = max(foam, smoothstep(1.17, 1.22, w + 0.05) * (1.0 - smoothstep(0.4, 1.0, depth)) * 0.6);
	col = mix(col, vec3(0.80, 0.87, 0.88), foam);
	if (rain > 0.0) {
		vec3 drop = texelFetch(noise_map, ivec2(mod(floor(pos * 4.0), 256.0)), 0).rgb;
		float ring = abs(length(fract(pos * 4.0) - 0.5) - fract(t * 1.3 + drop.r * 7.0 + drop.b * 3.0) * 0.45);
		col += rain * 0.09 * smoothstep(40.0, 12.0, length(VERTEX)) * (1.0 - smoothstep(0.02, 0.05, ring));
	}
	ALBEDO = col;
	ALPHA = clamp(max(smoothstep(-0.02, 0.9, depth) * 0.5 + 0.38 + fres * 0.4, foam), 0.0, 0.97) * smoothstep(-0.12, 0.0, depth);
	ROUGHNESS = mix(0.22, 0.6, foam);
	SPECULAR = 0.18;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
