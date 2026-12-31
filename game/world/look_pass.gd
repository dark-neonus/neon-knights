class_name LookPass extends CompositorEffect
## The one full-screen pass of the world: distance fog, ground mist, glow towards the sun, filmic tone curve, colour grade, vignette, grain.
const CODE := """#version 450
layout(local_size_x = 8, local_size_y = 8) in;
layout(rgba16f, set = 0, binding = 0) uniform image2D colour;
layout(set = 0, binding = 1) uniform sampler2D depth_map;
layout(set = 0, binding = 2) uniform sampler2D noise_map;
layout(set = 0, binding = 3, std140) uniform P {
	mat4 cam;
	vec4 lens; // half width and height at distance 1, two depth numbers of the projection
	vec4 size; // pixels, time, how much rust and gold leaves keep their colour
	vec4 air; vec4 mist; vec4 fog; // fog.a: noise in the mist
	vec4 sun; vec4 sun_fog; // direction; colour and sharpness. sun, cool and warm carry the colour of the sky above the fog in their last number
	vec4 grade; // saturation, contrast, vignette, grain
	vec4 cool; vec4 warm; // colour of shadows and highlights
	vec4 focus; // see view/focus.gd: place on screen, metres, strength (below 0: far enemies)
};
FOG
vec3 curve(vec3 x) {
	const float A = 0.88, B = 0.60, C = 0.10, D = 0.20, E = 0.01, F = 0.30, W = 4.0;
	vec3 y = (x * (A * x + C * B) + D * E) / (x * (A * x + B) + D * F) - E / F;
	return y / ((W * (A * W + C * B) + D * E) / (W * (A * W + B) + D * F) - E / F);
}
void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, ivec2(size.xy)))) return;
	vec2 uv = (vec2(at) + 0.5) / size.xy;
	vec3 c = max(imageLoad(colour, at).rgb, vec3(0.0));
	float z = texelFetch(depth_map, at, 0).r;
	vec3 v = vec3((uv.x * 2.0 - 1.0) * lens.x, (1.0 - uv.y * 2.0) * lens.y, -1.0);
	float k = length(v);
	vec3 ray = mat3(cam) * (v / k);
	float d = k * lens.w / max(z + lens.z, 1e-7);
	vec3 eye = cam[3].xyz;
	vec4 low = mist;
	if (fog.a > 0.0 && z > 0.0) {
		// Banks of mist: the mean of some places along the way to the thing seen, two layers that drift apart. Far places blur, so no edges.
		vec2 wind = size.z * vec2(0.012, 0.005) * (1.0 + 7.0 * mist.w);
		float n = 0.0;
		for (int i = 0; i < 4; i++) {
			float t = min(d, 420.0) * (0.16 + 0.28 * float(i));
			vec2 p = eye.xz + ray.xz * t;
			float blur = log2(1.0 + t * 0.05);
			n += textureLod(noise_map, p / 230.0 - wind, blur + 1.0).r * 0.65 + textureLod(noise_map, p / 90.0 + wind.yx * 1.7, blur + 2.0).r * 0.35;
		}
		low.x *= mix(1.0, 0.25 + 1.5 * smoothstep(0.30, 0.68, n * 0.25), fog.a);
	}
	float f = fog_amount(d, ray, eye.y, z <= 0.0, air, low);
	float s = pow(max(dot(ray, sun.xyz), 0.0), sun_fog.a);
	c = mix(c, fog_tint(ray, fog.rgb, vec3(sun.a, cool.a, warm.a), air) + sun_fog.rgb * s, f);

	c = curve(c);
	c = mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, greaterThan(c, vec3(0.0031308)));
	c = clamp(mix(vec3(0.5), c, grade.y), 0.0, 1.0);
	// Fires and team colours keep more of their colour, so sides can be told apart in every weather.
	float top = max(max(c.r, c.g), max(c.b, 0.04));
	float flag = max(smoothstep(0.30, 0.55, (c.b - max(c.r, c.g)) / top), smoothstep(0.42, 0.65, (c.r - max(c.g, c.b)) / top) * (1.0 - smoothstep(0.10, 0.24, (c.g - c.b) / top)));
	float fire = smoothstep(0.35, 0.7, (c.r - c.b) / top) * smoothstep(0.62, 0.88, c.r);
	float leaf = smoothstep(0.50, 0.74, (c.r - c.b) / top) * smoothstep(0.02, 0.14, (c.r - c.g) / top) * smoothstep(0.20, 0.38, c.r) * size.w;
	float sat = mix(grade.x, 1.0, max(max(flag * 0.65, fire * 0.9), leaf));
	float l = dot(c, vec3(0.30, 0.55, 0.15));
	c = mix(vec3(l), c, sat);
	c *= mix(mix(cool.rgb, vec3(1.0), smoothstep(0.0, 0.5, l)), warm.rgb, smoothstep(0.45, 1.0, l));
	if (focus.w != 0.0) {
		vec2 q = (uv - focus.xy) * vec2(size.x / size.y, 1.0);
		float spot = (1.0 - smoothstep(0.12, 0.55, length(q))) * (1.0 - smoothstep(2.0, 4.0 + focus.z * 0.2, abs(d - focus.z)));
		c = clamp(mix(vec3(0.3), c, 1.0 + spot * (focus.w > 0.0 ? 0.11 * focus.w : -0.08 * focus.w)), 0.0, 1.0);
		// Only about the near ones: the rest of the picture steps back. Not what he holds.
		float back = max(focus.w, 0.0) * smoothstep(0.15, 0.75, length(q)) * smoothstep(0.9, 1.5, d);
		c = mix(c, vec3(dot(c, vec3(0.30, 0.55, 0.15))), 0.12 * back) * (1.0 - 0.10 * back);
	}
	vec2 e = (uv - 0.5) * vec2(1.25, 1.1);
	c *= 1.0 - grade.z * smoothstep(0.10, 0.62, dot(e, e) * 1.25);
	c += (fract(sin(dot(vec2(at) + fract(size.z) * 61.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * grade.w;
	c = clamp(c, 0.0, 1.0);
	c = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), greaterThan(c, vec3(0.04045)));
	imageStore(colour, at, vec4(c, 1.0));
}
"""
var values := PackedFloat32Array() # air to warm, 32 numbers
var leaves := 0.0 # autumn
var noise: Texture2D
var focus := Vector4.ZERO
var _rd: RenderingDevice
var _shader: RID
var _pipe: RID
var _near: RID
var _wrap: RID
var _box: RID

func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	access_resolved_color = true; access_resolved_depth = true
	RenderingServer.call_on_render_thread(_prepare)

func _prepare() -> void:
	_rd = RenderingServer.get_rendering_device()
	if not _rd: return
	var src := RDShaderSource.new()
	src.source_compute = CODE.replace("FOG\n", FileAccess.get_file_as_string("res://shaders/fog.gdshaderinc"))
	var code := _rd.shader_compile_spirv_from_source(src)
	if code.compile_error_compute != "": push_error(code.compile_error_compute); return
	_shader = _rd.shader_create_from_spirv(code); _pipe = _rd.compute_pipeline_create(_shader)
	_near = _rd.sampler_create(RDSamplerState.new())
	var s := RDSamplerState.new(); s.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; s.mag_filter = s.min_filter
	s.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT; s.repeat_v = s.repeat_u
	_wrap = _rd.sampler_create(s)
	_box = _rd.uniform_buffer_create(60 * 4)

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _rd:
		for r: RID in [_shader, _near, _wrap, _box]: if r.is_valid(): _rd.free_rid(r)

func _render_callback(_type: int, data: RenderData) -> void:
	if not _pipe.is_valid() or values.size() != 32 or not noise: return
	var buf := data.get_render_scene_buffers() as RenderSceneBuffersRD
	var scene := data.get_render_scene_data()
	var n := buf.get_internal_size()
	if n.x == 0 or n.y == 0: return
	var c := scene.get_cam_transform(); var p := scene.get_cam_projection()
	var b := c.basis; var o := c.origin
	var all := PackedFloat32Array([b.x.x, b.x.y, b.x.z, 0, b.y.x, b.y.y, b.y.z, 0, b.z.x, b.z.y, b.z.z, 0, o.x, o.y, o.z, 1,
		1.0 / absf(p.x.x), 1.0 / absf(p.y.y), p.z.z, p.w.z, n.x, n.y, fmod(Time.get_ticks_msec() * .001, 4000.0), leaves])
	all.append_array(values)
	all.append_array([focus.x, focus.y, focus.z, focus.w])
	_rd.buffer_update(_box, 0, all.size() * 4, all.to_byte_array())
	for view in buf.get_view_count():
		var u: Array[RDUniform] = []
		for i in 4:
			var x := RDUniform.new(); x.binding = i
			x.uniform_type = [RenderingDevice.UNIFORM_TYPE_IMAGE, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER][i]
			match i:
				0: x.add_id(buf.get_color_layer(view))
				1: x.add_id(_near); x.add_id(buf.get_depth_layer(view))
				2: x.add_id(_wrap); x.add_id(RenderingServer.texture_get_rd_texture(noise.get_rid()))
				3: x.add_id(_box)
			u.append(x)
		var l := _rd.compute_list_begin()
		_rd.compute_list_bind_compute_pipeline(l, _pipe)
		_rd.compute_list_bind_uniform_set(l, UniformSetCacheRD.get_cache(_shader, 0, u), 0)
		_rd.compute_list_dispatch(l, (n.x + 7) / 8, (n.y + 7) / 8, 1)
		_rd.compute_list_end()

## Scene brightness that comes out of the tone curve and contrast as this screen colour.
static func undo(c: Color, contrast: float) -> Vector3:
	var out := Vector3.ZERO
	for i in 3:
		var want := Color(clampf((c[i] - .5) / contrast + .5, .002, .985), 0, 0).srgb_to_linear().r
		var lo := 0.0; var hi := 4.0
		for k in 22:
			var x := (lo + hi) / 2
			if _curve(x) / _curve(4.0) < want: lo = x
			else: hi = x
		out[i] = lo
	return out

static func _curve(x: float) -> float: return (x * (.88 * x + .06) + .002) / (x * (.88 * x + .60) + .06) - .01 / .30
