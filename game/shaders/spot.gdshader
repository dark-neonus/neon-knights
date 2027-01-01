shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;
// Soft dark spot where a body meets the ground. INSTANCE_CUSTOM.r: how strong (crowd.rs).
uniform float most = 0.70;
varying flat float dark;

void vertex() {
	dark = INSTANCE_CUSTOM.r * most;
	vec3 to = CAMERA_POSITION_WORLD - VERTEX;
	VERTEX += to * clamp(0.12 / max(length(to), 0.01), 0.0, 0.5); // a little towards the eye, so that bumps of the ground do not cut it
}

void fragment() {
	float k = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0);
	ALBEDO = vec3(1.0 - dark * smoothstep(0.0, 0.65, k));
}
