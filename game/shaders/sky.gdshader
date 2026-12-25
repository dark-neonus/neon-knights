shader_type sky;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
#include "sky.gdshaderinc"
uniform vec4 disc = vec4(1.0, 0.8, 0.5, 0.0); // sun or moon seen through the clouds

void sky() {
	vec3 col = sky_colour(EYEDIR, true);
	float s = dot(EYEDIR, sun_dir);
	COLOR = mix(col, disc.rgb, disc.a * smoothstep(0.99935, 0.99955, s));
}
