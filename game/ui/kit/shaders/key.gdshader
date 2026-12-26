shader_type canvas_item;
// Key picture of the menu: slow drift, moving mist and rising embers.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec3 mist : source_color = vec3(0.8, 0.62, 0.45);
uniform vec3 ember : source_color = vec3(1.0, 0.55, 0.2);
uniform float shade = 0.0;     // darker while choices lie on top

void fragment() {
	vec2 uv = (UV - 0.5) * (0.955 + 0.01 * sin(TIME * 0.05)) + 0.5 + vec2(sin(TIME * 0.07), cos(TIME * 0.09)) * 0.008;
	vec3 c = texture(TEXTURE, uv).rgb;
	float n = texture(noise_tex, uv * vec2(0.8, 1.3) + TIME * vec2(0.008, 0.0)).r * texture(noise_tex, uv * vec2(0.5, 0.9) - TIME * vec2(0.005, -0.002)).b;
	c = mix(c, mist, smoothstep(0.18, 0.75, n) * smoothstep(0.35, 0.8, uv.y) * 0.5);
	for (int i = 0; i < 3; i++) {
		float k = 9.0 + float(i) * 6.0;
		vec2 q = vec2(uv.x * k * 1.78 + sin(TIME * 0.5 + uv.y * 6.0) * 0.4, uv.y * k + TIME * (0.5 + 0.2 * float(i)));
		vec2 id = floor(q);
		float r = fract(sin(dot(id, vec2(12.99, 78.23)) + float(i)) * 43758.5);
		float d = length(fract(q) - vec2(0.2 + 0.6 * r, 0.5));
		c += ember * smoothstep(0.075, 0.0, d) * step(0.86, r) * (0.5 + 0.5 * sin(TIME * 3.0 + r * 90.0)) * smoothstep(0.1, 0.9, uv.y);
	}
	vec2 p = UV * 2.0 - 1.0;
	c *= 1.0 - 0.35 * dot(p, p) * 0.5;
	COLOR = vec4(c * (1.0 - shade), 1.0);
}
