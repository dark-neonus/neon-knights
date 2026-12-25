shader_type canvas_item;
// Blood creeping in from the screen edge at low health; flashes on a hit.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform float amount = 0.0;
uniform vec3 color : source_color = vec3(0.34, 0.005, 0.0);

void fragment() {
	vec2 p = abs(UV * 2.0 - 1.0);
	float d = length(pow(p, vec2(2.4)));
	vec3 n = texture(noise_tex, UV * vec2(1.8, 1.0)).rgb;
	float beat = 0.92 + 0.08 * sin(TIME * 5.0);
	float reach = d + (n.r - 0.5) * 0.55 + (n.g - 0.5) * 0.35;
	float a = smoothstep(1.45 - 0.75 * amount, 1.75 - 0.6 * amount, reach);
	float thin = smoothstep(1.2 - 0.75 * amount, 1.7, d) * 0.45;
	COLOR = vec4(color * (0.5 + n.g), max(a * 0.85, thin) * min(1.0, amount * 1.6) * beat);
}
