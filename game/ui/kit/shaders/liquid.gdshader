shader_type canvas_item;
// Filling of a tube seen through its frame. kind 0: blood in glass, 1: amber sap, 2: soul fire, 3: dull inlay (score).
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform float amount = 1.0;
uniform float trail = 1.0;      // part that was just lost
uniform int kind = 0;
uniform float flip = 0.0;       // 1: fills from the right
uniform float aspect = 8.0;     // width / height
uniform vec3 deep : source_color = vec3(0.16, 0.0, 0.005);
uniform vec3 bright : source_color = vec3(0.85, 0.05, 0.03);

void fragment() {
	vec2 uv = vec2(mix(UV.x, 1.0 - UV.x, flip), UV.y);
	vec2 q = vec2(uv.x * aspect, uv.y);
	float t = TIME;
	float y = uv.y * 2.0 - 1.0;
	float body = sqrt(max(0.0, 1.0 - y * y * 0.92));       // round section
	vec3 empty = mix(vec3(0.012, 0.01, 0.01), vec3(0.05, 0.045, 0.045), body * (1.0 - uv.y));
	vec3 c = empty;
	float slosh = (sin(t * 2.1 + y * 2.0) + sin(t * 3.3 - y * 3.0) * 0.5) * 0.05 + y * y * 0.12;
	if (kind == 3) slosh = 0.0;
	float at = q.x - amount * aspect;
	float full = 1.0 - smoothstep(-0.06, 0.02, at + slosh);
	if (amount <= 0.001) full = 0.0;
	if (kind == 2) {
		// A deep even glow with slow veils of smoke; bright only along its end, so the number on it stays legible.
		float n = texture(noise_tex, q * vec2(0.07, 0.16) + vec2(-t * 0.03, t * 0.04)).r;
		float m = texture(noise_tex, q * vec2(0.12, 0.28) + vec2(t * 0.02, t * 0.07)).g;
		float f = smoothstep(0.25, 0.85, n * 0.6 + m * 0.4);
		vec3 fire = mix(deep, bright, 0.38 + 0.34 * f) * (0.35 + 0.8 * body) * (1.18 - 0.45 * uv.y);
		float lost = (1.0 - smoothstep(-0.05, 0.03, q.x - trail * aspect)) * (1.0 - full);
		c = mix(c, mix(bright, vec3(0.9, 1.0, 0.85), 0.5) * (0.2 + 0.5 * body), lost);
		c = mix(c, fire, full);
		c += (bright + 0.15) * 0.8 * (1.0 - smoothstep(0.0, 0.12, abs(at + slosh))) * body * step(0.002, amount) * step(amount, 0.998);
	} else if (kind == 3) {
		float n = texture(noise_tex, q * vec2(0.13, 0.4)).r;
		vec3 fill = mix(deep, bright, 0.55 + 0.45 * n) * (0.6 + 1.1 * body * (1.2 - uv.y));
		c = mix(empty, fill, full);
		c += bright * 0.8 * (1.0 - smoothstep(0.0, 0.09, abs(at))) * step(0.001, amount) * step(amount, 0.999);
	} else {
		float n = texture(noise_tex, q * vec2(0.12, 0.3) + vec2(t * 0.012, -t * 0.02)).r;
		float m = texture(noise_tex, q * vec2(0.22, 0.5) - vec2(t * 0.02, 0.0)).g;
		vec3 fill = mix(deep, bright, smoothstep(0.2, 0.95, n * 0.55 + m * 0.35 + (1.0 - uv.y) * 0.3));
		fill *= 0.4 + 0.75 * body;
		fill += bright * 0.55 * smoothstep(0.35, 0.95, uv.y) * body * (kind == 1 ? 0.9 : 0.45);     // light gathered at the bottom
		// Bubbles rise.
		vec2 cell = vec2(q.x * 1.6, uv.y * 1.3 + t * 0.16);
		vec2 id = floor(cell);
		float r = fract(sin(dot(id, vec2(12.99, 78.23))) * 43758.5);
		float b = length((fract(cell) - vec2(0.3 + 0.4 * r, 0.5)) * vec2(0.62, 0.77));
		fill += (bright + 0.25) * 0.5 * smoothstep(0.05, 0.03, abs(b - 0.06 * r)) * step(0.55, r);
		float lost = (1.0 - smoothstep(-0.05, 0.03, q.x - trail * aspect)) * (1.0 - full);
		c = mix(c, mix(bright, vec3(1.0, 0.85, 0.6), 0.55) * (0.25 + 0.55 * body), lost);
		c = mix(c, fill, full);
		c += (bright + 0.2) * 0.8 * (1.0 - smoothstep(0.0, 0.07, abs(at + slosh))) * body * step(0.002, amount) * step(amount, 0.998);
	}
	if (kind != 3) {
		// Glass.
		float gl = smoothstep(0.1, 0.0, abs(uv.y - 0.2 - 0.02 * sin(q.x * 1.3))) * (0.55 + 0.45 * texture(noise_tex, vec2(q.x * 0.1, 0.3)).r);
		c += vec3(1.0, 0.96, 0.9) * gl * (kind == 2 ? 0.16 : 0.36);
		c += vec3(0.6, 0.7, 0.8) * smoothstep(0.86, 0.97, uv.y) * 0.1;
	}
	COLOR = vec4(c, 1.0);
}
