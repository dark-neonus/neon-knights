// Fog, shared by the full-screen pass (look_pass.gd) and by see-through things that must undo it.
// air: density, start, most near by, strength on the sky. mist: density, height, ground level, gusts.
// The sky fades into the fog towards the horizon, and things far away take the colour the sky has behind them, so nothing stands out as a pale cut-out.
float fog_sky(vec3 ray, vec4 air) {
	return 1.0 - exp(-air.w * 6.0 * exp(-max(ray.y, 0.0) * 9.0));
}
// above: mean colour of the sky over the fog.
vec3 fog_tint(vec3 ray, vec3 fog, vec3 above, vec4 air) {
	return mix(above, fog, fog_sky(ray, air));
}
float fog_amount(float d, vec3 ray, float eye, bool sky, vec4 air, vec4 mist) {
	if (sky) return fog_sky(ray, air);
	float f = 1.0 - exp(-air.x * max(d - air.y, 0.0));
	float t = clamp(ray.y * d / mist.y, -12.0, 40.0);
	float m = mist.x * exp(-clamp((eye - mist.z) / mist.y, -1.0, 20.0)) * max(d - 10.0, 0.0) * (abs(t) > 0.001 ? (1.0 - exp(-t)) / t : 1.0);
	float most = mix(air.z, 1.0, smoothstep(250.0, 1500.0, d) * min(air.w * 1.6, 1.0));
	return most * (1.0 - (1.0 - f) * exp(-m)); // nears its limit softly
}
