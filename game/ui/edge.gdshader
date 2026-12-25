shader_type canvas_item;
// Red screen edge: grows as health falls, flashes on a hit.
uniform float amount = 0.0;

void fragment() {
	vec2 p = abs(UV * 2.0 - 1.0);
	float d = length(pow(p, vec2(2.6)));
	float beat = 0.85 + 0.15 * sin(TIME * 5.0);
	COLOR = vec4(0.62, 0.02, 0.01, smoothstep(0.55, 1.35, d) * amount * beat);
}
