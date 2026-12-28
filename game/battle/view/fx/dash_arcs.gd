extends MultiMeshInstance3D
## Cuts of blades and claws and streaks of wind in a dash. Each lives a moment; where and how long it was born is all the shader needs.
enum { BLADE, CLAW, WIND }
const MOST := 220
const CODE := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform float now;
varying flat vec4 look; // share of its life, kind
void vertex() { // UV.x runs along the cut, UV.y across it
	float u = (now - INSTANCE_CUSTOM.x) / max(INSTANCE_CUSTOM.y, 0.001); int kind = int(INSTANCE_CUSTOM.z + 0.5);
	look = vec4(u, INSTANCE_CUSTOM.z, 0.0, 0.0);
	float taper = sin(UV.x * 3.1416);
	if (kind == 2) { VERTEX = vec3((UV.y - 0.5) * 0.02 * taper, 0.0, (UV.x - 0.5) * 1.6 - u * INSTANCE_CUSTOM.w); }
	else { float a = (UV.x - 0.5) * 2.6; float r = 1.0 - UV.y * taper * (kind == 1 ? 0.45 : 0.26);
		VERTEX = vec3(sin(a) * r, cos(a) * r - 0.6, cos(a) * 0.45 + u * INSTANCE_CUSTOM.w); }
	if (u < 0.0 || u > 1.0) VERTEX = vec3(0.0);
}
void fragment() {
	float u = look.x; int kind = int(look.y + 0.5); float k;
	if (kind == 2) { k = sin(UV.x * 3.1416) * sin(clamp(u, 0.0, 1.0) * 3.1416) * 0.55; }
	else {
		float head = u * 1.9; k = smoothstep(head - 0.8, head, UV.x) * step(UV.x, head) * (1.0 - u * u) * (1.0 - smoothstep(0.55, 1.0, UV.y) * 0.8);
		if (kind == 1) k *= step(abs(fract(UV.y * 3.0) - 0.5), 0.2) * 1.3;
		else k *= 0.45 + 1.1 * pow(1.0 - UV.y, 5.0);
	}
	ALBEDO = COLOR.rgb * k;
}
"""
var now := 0.
var _next := 0
var _mat := ShaderMaterial.new()

func _init(local := false) -> void:
	_mat.shader = Shader.new(); _mat.shader.code = CODE; _mat.render_priority = 2
	if local: _mat.shader.code = CODE.replace("if (u < 0.0 || u > 1.0) VERTEX = vec3(0.0);", "if (u < 0.0 || u > 1.0) VERTEX = vec3(0.0); POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0); POSITION.z = mix(POSITION.w, POSITION.z, 0.3);")
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 14:
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(Vector2((i + c.x) / 14., c.y)); st.add_vertex(Vector3((i + c.x) / 14., c.y, 0))
	var mesh := st.commit(); mesh.surface_set_material(0, _mat)
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.use_colors = true; multimesh.use_custom_data = true; multimesh.mesh = mesh; multimesh.instance_count = MOST
	for i in MOST: multimesh.set_instance_custom_data(i, Color(-99, .01, 0, 0))
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _process(dt: float) -> void:
	now += dt; _mat.set_shader_parameter("now", now)

## `t`: place, turn (the cut bulges along +Z) and size. `go`: how far it runs on along +Z in its life.
func add(kind: int, t: Transform3D, c: Color, life: float, go := 0.) -> void:
	multimesh.set_instance_transform(_next, t); multimesh.set_instance_color(_next, c); multimesh.set_instance_custom_data(_next, Color(now, life, kind, go))
	_next = (_next + 1) % MOST
