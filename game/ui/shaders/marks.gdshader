shader_type spatial;
// One small sign above every soldier's head: a chevron for a friend, a diamond for an enemy. Places come from two pictures, the last two steps of the simulation.
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;
uniform sampler2D now_tex : filter_nearest;
uniform sampler2D last_tex : filter_nearest;
uniform float step_part = 1.0;     // time between the two
uniform ivec4 ends;                // own men, enemies, own beasts, enemy beasts: number of the first one after each group
uniform int beasts = 0;
uniform vec3 beast_at[24];
uniform vec3 friend : source_color;
uniform vec3 foe : source_color;
uniform float man_height = 2.08;
uniform float beast_height = 9.5;
uniform bool hidden_ones = false;  // the pass that lets the nearest shine faintly through walls
varying flat int enemy;
varying flat float strength;
varying flat float soft;

void vertex() {
	int i = INSTANCE_ID;
	vec3 at = vec3(0.0);
	bool beast = i >= ends.y;
	enemy = (i >= ends.x && i < ends.y) || i >= ends.z ? 1 : 0;
	if (beast) at = beast_at[i - ends.y];
	else {
		ivec2 cell = ivec2(i % 64, i / 64);
		at = texelFetch(now_tex, cell, 0).xyz;
		for (int k = 0; k < beasts; k++) if (distance(at, beast_at[k]) < 0.9) at.y = -5000.0;   // it has a sign of its own
		vec3 was = texelFetch(last_tex, cell, 0).xyz;
		if (distance(at, was) < 0.6) at = mix(was, at, step_part);
	}
	at.y += beast ? beast_height : man_height;
	vec4 clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
	vec3 nearer = at + normalize(CAMERA_POSITION_WORLD - at) * (beast ? 5.0 : 1.3);     // his own horse or helmet must not cover it
	vec4 front = PROJECTION_MATRIX * VIEW_MATRIX * vec4(nearer, 1.0);
	clip.z = front.z / front.w * clip.w;
	float far = distance(at, CAMERA_POSITION_WORLD);
	float px = mix(9.0, 4.2, smoothstep(12.0, 130.0, far)) * (beast ? 2.1 : 1.0) * VIEWPORT_SIZE.y / 1080.0;
	px = max(px, 3.4);
	strength = mix(0.95, 0.5, smoothstep(40.0, 260.0, far)) * smoothstep(1.2, 3.0, far);
	if (hidden_ones) strength *= 0.28 * (1.0 - smoothstep(35.0, 60.0, far));
	soft = 1.0 / px;
	clip.xy += VERTEX.xy * px * 2.0 / VIEWPORT_SIZE * clip.w;
	if (strength < 0.01 || at.y < -1000.0) clip = vec4(0.0, 0.0, -2.0, 1.0);
	POSITION = clip;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;                    // y down
	float d;                                    // below 0: inside
	if (enemy == 1) d = (abs(p.x) * 1.15 + abs(p.y) - 0.72) * 0.7;
	else d = max(abs(p.y + 0.28 - (0.55 - abs(p.x)) * 0.95) - 0.27, abs(p.x) - 0.74);
	float inside = 1.0 - smoothstep(-soft, soft * 0.4, d);
	float rim = 1.0 - smoothstep(0.16, 0.16 + soft * 1.6, d);
	ALBEDO = mix(vec3(0.02), enemy == 1 ? foe : friend, inside);
	ALPHA = strength * max(inside, rim * 0.6);
}
