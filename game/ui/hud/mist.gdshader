shader_type canvas_item;
render_mode unshaded;
// The fog of war over the map. `plots` has one dot for each 48 m, 0 clear to 1 hidden; here its edges become round and soft,
// are bent like drifting mist, and the veil gets lighter and darker swathes. Six reads of tiny data a pixel, no noise picture.
uniform sampler2D plots : filter_linear, repeat_disable;
uniform vec4 win = vec4(0., 0., 512., 512.); // metres shown: corner and size
uniform float world = 512.;                  // metres that `plots` covers
uniform vec3 deep : source_color = vec3(.045, .06, .10);
uniform vec3 pale : source_color = vec3(.20, .24, .32);

float hash(vec2 p) {
	p = fract(p * vec2(.1031, .1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 7.13);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3. - 2. * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// Cubic B-spline from four linear reads: no corner of a plot is left.
float hidden(vec2 uv) {
	vec2 size = vec2(textureSize(plots, 0));
	vec2 p = uv * size - .5, i = floor(p), f = p - i;
	vec2 g = 1. - f;
	vec2 w0 = g * g * g / 6., w1 = (4. - 3. * f * f * (2. - f)) / 6., w3 = f * f * f / 6.;
	vec2 w2 = 1. - w0 - w1 - w3;
	vec2 a = (i - .5 + w1 / (w0 + w1)) / size, b = (i + 1.5 + w3 / (w2 + w3)) / size;
	float s = w0.x + w1.x, t = w0.y + w1.y;
	return mix(mix(texture(plots, b).r, texture(plots, vec2(a.x, b.y)).r, s), mix(texture(plots, vec2(b.x, a.y)).r, texture(plots, a).r, s), t);
}

void fragment() {
	vec2 m = win.xy + UV * win.zw;
	float far = clamp(win.z / 560., 1., 5.); // on a map of a great land the swathes are greater
	vec2 q = m / (70. * far);
	float slow = TIME * .05;
	float a = noise(q + vec2(slow, slow * .6)), b = noise(q * 2.3 - vec2(slow * 1.4, -slow) + 17.);
	float veil = hidden((m + (vec2(a, b) - .5) * 44.) / world);
	veil = smoothstep(.22, .80, veil);
	float swathe = a * .65 + b * .35;
	COLOR = vec4(mix(deep, pale, smoothstep(.3, .8, swathe) * .55), veil * (.62 - .12 * swathe));
}
