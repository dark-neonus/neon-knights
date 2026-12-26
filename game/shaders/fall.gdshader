shader_type spatial;
render_mode cull_disabled, depth_draw_never, specular_disabled;
// Falling water and the brook that feeds it. UV.x across, UV.y metres along the water; UV2.x: 1 where it falls, UV2.y: fades out.
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
varying vec3 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	float fast = mix(1.6, 9.0, UV2.x);
	float a = texture(noise_map, vec2(UV.x * 0.55, (UV.y - TIME * fast) / 26.0)).g;
	float b = texture(noise_map, vec2(UV.x * 1.7 + 0.3, (UV.y - TIME * fast * 1.3) / 11.0)).b;
	float w = a * 0.6 + b * 0.4;
	float white = smoothstep(mix(0.60, 0.36, UV2.x), mix(0.72, 0.62, UV2.x), w);
	float edge = smoothstep(0.0, 0.16, UV.x + (b - 0.5) * 0.12) * smoothstep(1.0, 0.84, UV.x + (a - 0.5) * 0.12);
	ALBEDO = mix(vec3(0.10, 0.17, 0.18), vec3(0.80, 0.86, 0.88), white);
	ALPHA = edge * mix(0.62, 0.90, max(white, UV2.x * 0.55)) * UV2.y;
	ROUGHNESS = 0.6;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
