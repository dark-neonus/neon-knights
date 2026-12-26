shader_type canvas_item;
// Dyes undyed cloth: colourless pixels take the colour, brass and wood keep theirs. The dye rises with `amount`.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec3 dye : source_color = vec3(0.05, 0.16, 0.6);
uniform float amount = 1.0;
uniform float sway = 0.0;
uniform float top = 0.0;       // nothing above this height is cloth
uniform float glow = 0.0;

void fragment() {
	float down = max(0.0, UV.y - top);
	vec2 uv = UV + vec2(sin(TIME * 1.7 + UV.y * 5.0 + glow * TIME * 4.0) * 0.045 * sway * down, 0.0);
	vec4 t = texture(TEXTURE, uv);
	float hi = max(t.r, max(t.g, t.b));
	float sat = (hi - min(t.r, min(t.g, t.b))) / max(hi, 0.001);
	float is_cloth = (1.0 - smoothstep(0.2, 0.36, sat)) * step(top, uv.y);
	float n = texture(noise_tex, uv * vec2(0.6, 0.25)).r;
	float level = 1.0 - (uv.y - top) / (0.96 - top);           // 0 at the bottom, 1 at the top
	float dyed = smoothstep(-0.02, 0.02, amount * 1.12 - level - (n - 0.5) * 0.16 * step(0.01, amount) * step(amount, 0.99));
	if (amount <= 0.001) dyed = 0.0;
	float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
	vec3 raw = t.rgb * vec3(0.86, 0.8, 0.68);
	vec3 c = mix(raw, dye * (0.05 + 2.3 * l * l * l + 0.3 * l) * (0.72 + 0.5 * n) + vec3(0.9, 0.85, 0.75) * pow(l, 7.0) * 0.16, dyed);
	c += dye * smoothstep(0.05, 0.0, abs(amount * 1.12 - level - (n - 0.5) * 0.16)) * 0.5 * step(0.01, amount) * step(amount, 0.99);
	COLOR = vec4(mix(t.rgb, c, is_cloth), t.a) * COLOR;
}
