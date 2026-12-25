// Fog amount, shared by the full-screen pass (look_pass.gd) and by see-through things that must undo it.
// air: density, start, most, share on the sky. mist: density, height, ground level, gusts.
float fog_amount(float d, vec3 ray, float eye, bool sky, vec4 air, vec4 mist) {
	if (sky) return min(air.w * exp(-max(ray.y, 0.0) * 7.0), air.z);
	float f = 1.0 - exp(-air.x * max(d - air.y, 0.0));
	float t = clamp(ray.y * d / mist.y, -12.0, 40.0);
	float m = mist.x * exp(-clamp((eye - mist.z) / mist.y, -1.0, 20.0)) * max(d - 12.0, 0.0) * (abs(t) > 0.001 ? (1.0 - exp(-t)) / t : 1.0);
	return min(1.0 - (1.0 - f) * exp(-m), air.z);
}
