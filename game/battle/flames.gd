class_name Flames extends MultiMeshInstance3D
## Tongues of fire on burning men, three for each.
const MOST := 240
const CODE := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
varying float who;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9, 78.2))) * 43758.5); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void vertex() {
	who = float(INSTANCE_ID) * 3.7;
	// Upright, turned to the eye.
	vec3 z = normalize(vec3(INV_VIEW_MATRIX[3].x - MODEL_MATRIX[3].x, 0.0, INV_VIEW_MATRIX[3].z - MODEL_MATRIX[3].z));
	mat4 m = mat4(vec4(cross(vec3(0, 1, 0), z), 0) * length(MODEL_MATRIX[0]), vec4(0, length(MODEL_MATRIX[1]), 0, 0), vec4(z, 0), MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * m;
}
void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float n = noise(vec2(p.x * 2.2 + who, p.y * 2.6 - TIME * 3.4)) * 0.65 + noise(vec2(p.x * 5.0 - who, p.y * 5.0 - TIME * 6.0)) * 0.35;
	p.x += (n - 0.5) * p.y * 0.9;
	float shape = (1.0 - abs(p.x) / (0.62 * sqrt(max(0.0, 1.0 - p.y)) + 0.02)) * smoothstep(0.0, 0.14, p.y);
	float k = shape + (n - 0.55) * 1.3 - p.y * 0.35;
	vec3 c = mix(vec3(0.85, 0.10, 0.01), vec3(1.0, 0.42, 0.05), smoothstep(0.05, 0.4, k));
	ALBEDO = mix(c, vec3(1.0, 0.88, 0.5), smoothstep(0.45, 0.9, k)) * 1.6;
	ALPHA = smoothstep(0.0, 0.28, k) * 0.9 * smoothstep(0.5, 0.36, abs(UV.x - 0.5)) * smoothstep(0.0, 0.3, 1.0 - UV.y);
}
"""

func _init() -> void:
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = CODE
	var q := QuadMesh.new(); q.center_offset = Vector3(0, .5, 0); q.material = m
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.mesh = q; multimesh.instance_count = MOST; multimesh.visible_instance_count = 0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)

func draw(at: PackedVector3Array) -> void:
	var n := mini(at.size(), MOST / 3); multimesh.visible_instance_count = n * 3
	for i in n:
		for k in 3:
			var a := i * 1.3 + k * 2.1; var high: float = [.35, .9, 1.35][k]
			multimesh.set_instance_transform(i * 3 + k, Transform3D(Basis.from_scale(Vector3([.75, .62, .5][k], [1.1, .95, .85][k], 1)), at[i] + Vector3(sin(a) * .16, high, cos(a) * .16)))
