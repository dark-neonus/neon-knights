shader_type canvas_item;
// Compass drum: the full circle of directions rolled behind a window.
uniform float yaw = 0.0;
uniform float half_view = 1.309;
uniform vec3 shade : source_color = vec3(0.0);

void fragment() {
	float s = UV.x * 2.0 - 1.0;
	float rel = asin(clamp(s, -1.0, 1.0)) / (PI * 0.5) * half_view;   // to the right
	vec2 uv = vec2(fract((PI - yaw + rel) / TAU), UV.y);
	vec3 c = textureLod(TEXTURE, uv, 0.0).rgb;
	float round_ = sqrt(max(0.0, 1.0 - s * s));
	c *= 0.25 + 1.0 * round_;
	c *= 0.55 + 0.75 * smoothstep(0.0, 0.35, UV.y) * smoothstep(1.05, 0.7, UV.y);
	COLOR = vec4(c, 1.0);
}
