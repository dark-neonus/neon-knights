shader_type canvas_item;
// Darkens the battle behind a page, stronger and uneven towards the edges.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform float strength = 0.62;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float n = texture(noise_tex, UV * vec2(0.9, 0.5) + TIME * vec2(0.004, 0.001)).r;
	float d = length(p * vec2(0.8, 0.95));
	COLOR = vec4(vec3(0.02, 0.016, 0.018) * (0.6 + n), clamp(strength + (d - 0.6) * 0.55 + (n - 0.5) * 0.18, 0.0, 0.97));
}
