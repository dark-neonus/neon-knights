shader_type canvas_item;
// Crosshair, bow charge ring, block marks, hit marker and damage direction in one small square.
// A shader, because redrawing these arcs from script every frame cost about 0.2 ms.
const float SIZE = 480.0;
const vec3 INK = vec3(0.02);
uniform sampler2D claw : repeat_disable, filter_linear_mipmap;
uniform float charge = 0.0;
uniform float blocking = 0.0;
uniform float hit = 0.0;            // opacity of the hit marker
uniform float kill = 0.0;
uniform int grade = 1;              // 0 weak, 1 good, 2 perfect, 3 stopped, 4 head, 5 parry
uniform float glint = 0.0;          // from 1: the charge has just become full
uniform vec4 hurt_angles = vec4(0.0);
uniform vec4 hurt_alphas = vec4(0.0);
uniform vec3 blood : source_color = vec3(0.55, 0.01, 0.0);
uniform vec3 full : source_color = vec3(0.95, 0.72, 0.3);

void put(inout vec4 c, vec3 color, float a) {
	float o = mix(c.a, 1.0, a);
	c = vec4(mix(c.rgb * c.a, color, a) / max(o, 0.0001), o);
}

// Tapered stroke along x from a to b.
float stroke(vec2 p, float a, float b, float w, float aa) {
	float u = clamp((p.x - a) / (b - a), 0.0, 1.0);
	vec2 d = vec2(abs(p.x - (a + b) * 0.5) - (b - a) * 0.5, abs(p.y) - w * (1.0 - 0.75 * u));
	return 1.0 - smoothstep(-aa * 0.5, aa * 0.5, max(d.x, d.y));
}

float ring(float r, float radius, float w, float aa) {
	return 1.0 - smoothstep(-aa * 0.5, aa * 0.5, abs(r - radius) - w);
}

void fragment() {
	vec2 p = (UV - 0.5) * SIZE;
	float aa = fwidth(p.x) * 1.4;
	float r = length(p);
	vec4 c = vec4(0.0);
	if (r < 62.0) {
		vec2 q = abs(p.x) > abs(p.y) ? abs(p) : abs(p.yx);   // one arm of the cross
		vec3 light = vec3(0.98, 0.95, 0.88);
		if (blocking > 0.5) {
			float side = smoothstep(0.55, 0.75, abs(p.x) / max(r, 0.001));
			put(c, INK, ring(r, 17.0, 3.4 * side, aa) * 0.6);
			put(c, light, ring(r, 17.0, 2.0 * side, aa));
		} else {
			float gap = mix(9.0, 4.0, charge);
			put(c, INK, stroke(q, gap - 1.5, gap + 11.0, 3.4, aa) * 0.6);
			put(c, charge > 0.99 ? full : light, stroke(q, gap, gap + 9.5, 1.9, aa));
		}
		put(c, INK, (1.0 - smoothstep(2.6, 2.6 + aa, r)) * 0.65);
		put(c, light, 1.0 - smoothstep(1.4, 1.4 + aa, r));
		if (charge > 0.01) {
			// Two bow limbs that close at the top.
			float up = abs(atan(p.x, p.y)) / PI;             // 0 at the bottom, 1 at the top
			float on = 1.0 - smoothstep(charge - 0.01, charge, up);
			float w = 1.0 + 1.7 * (1.0 - up);
			put(c, INK, ring(r, 28.0, w + 1.6, aa) * 0.4);
			put(c, charge > 0.99 ? full : light, ring(r, 28.0, w, aa) * on);
		}
		if (hit > 0.0) {
			vec2 d = abs(vec2(p.x + p.y, p.x - p.y)) * 0.70711;
			d = d.x > d.y ? d : d.yx;
			float dia = abs(p.x) + abs(p.y);
			if (kill > 0.5) {
				put(c, INK, stroke(d, 9.5, 38.0, 4.2, aa) * 0.6 * hit);
				put(c, vec3(0.85, 0.06, 0.03), stroke(d, 11.0, 36.0, 2.8, aa) * hit);
			} else if (grade == 0) { // weak: short thin grey ticks
				put(c, INK, stroke(d, 10.0, 18.0, 2.6, aa) * 0.4 * hit);
				put(c, vec3(0.6), stroke(d, 11.0, 17.0, 1.3, aa) * hit);
			} else if (grade == 2 || grade == 4) { // long gold strokes, with a diamond for the best, a ring for the head
				put(c, INK, stroke(d, 9.5, 36.0, 4.8, aa) * 0.6 * hit);
				put(c, full, stroke(d, 11.0, 34.0, 3.2, aa) * hit);
				float mark = grade == 2 ? ring(dia, 40.0, 2.0, aa) : ring(r, 37.0, 2.0, aa);
				put(c, full, mark * hit);
			} else if (grade == 3) { // stopped: a steel square, no cross
				put(c, INK, ring(dia, 22.0, 4.5, aa) * 0.6 * hit);
				put(c, vec3(0.55, 0.72, 0.9), ring(dia, 22.0, 2.6, aa) * hit);
			} else if (grade == 5) { // parry: two rings, open above and below
				float side = smoothstep(0.35, 0.55, abs(p.x) / max(r, 0.001));
				put(c, INK, ring(r, 36.0, 6.0, aa) * 0.5 * hit * side);
				put(c, full, (ring(r, 33.0, 2.4, aa) + ring(r, 43.0, 1.6, aa)) * hit * side);
			} else {
				put(c, INK, stroke(d, 9.5, 27.0, 4.2, aa) * 0.6 * hit);
				put(c, light, stroke(d, 11.0, 25.0, 2.6, aa) * hit);
			}
		}
		if (glint > 0.0) { // a ring that closes on the middle
			put(c, full, ring(r, 30.0 + 26.0 * glint, 2.2, aa) * min(1.0, glint * 2.5));
		}
	} else if (r > 150.0) {
		for (int i = 0; i < 4; i++) {
			if (hurt_alphas[i] <= 0.0) continue;
			// 0 = front (up), positive = from the left.
			float away = mod(atan(-p.x, -p.y) - hurt_angles[i] + PI, TAU) - PI;
			vec2 uv = vec2(away / 0.9 + 0.5, (r - 158.0) / 62.0);
			if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) continue;
			float m = textureLod(claw, uv, 0.5).r;
			float soft = textureLod(claw, uv, 2.5).r;
			put(c, INK, soft * 0.6 * hurt_alphas[i]);
			put(c, blood * (0.7 + 0.9 * uv.y), m * hurt_alphas[i]);
		}
	}
	COLOR = c;
}
