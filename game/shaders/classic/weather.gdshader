shader_type spatial;
render_mode unshaded, cull_disabled, world_vertex_coords, fog_disabled;
// Rain and snow: a still cloud of cards that wraps around the camera and falls with TIME.
uniform vec3 box = vec3(30.0, 18.0, 30.0);
uniform vec3 fall = vec3(1.0, -14.0, 0.5);
uniform vec2 card = vec2(0.012, 0.7); // width, and length along the way of falling
uniform float swirl = 0.0;
uniform vec4 colour = vec4(0.7, 0.78, 0.88, 0.35);
varying float fade;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	vec3 o = MODEL_MATRIX[3].xyz + fall * (0.8 + 0.4 * r.x) * TIME;
	o += swirl * vec3(sin(TIME * 1.3 + r.y * 40.0), 0.4 * sin(TIME * 1.7 + r.x * 30.0), cos(TIME * 1.1 + r.z * 50.0));
	vec3 cam = CAMERA_POSITION_WORLD;
	o -= box * round((o - cam) / box);
	vec3 way = normalize(fall);
	vec3 side = normalize(cross(way, o - cam));
	vec3 along = card.y > card.x * 3.0 ? way : normalize(cross(side, o - cam));
	VERTEX = o + side * (UV.x - 0.5) * card.x * (0.7 + 0.6 * r.w) + along * (UV.y - 0.5) * card.y;
	float d = distance(o, cam);
	fade = smoothstep(1.2, 4.0, d) * (1.0 - smoothstep(0.35, 0.5, d / box.x));
}

void fragment() {
	ALBEDO = colour.rgb;
	float edge = card.y > card.x * 3.0 ? 1.0 - abs(UV.x - 0.5) * 2.0 : 1.0 - smoothstep(0.25, 0.5, length(UV - 0.5));
	ALPHA = colour.a * fade * edge;
}
