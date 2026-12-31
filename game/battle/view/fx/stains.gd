extends MultiMeshInstance3D
## Marks on the ground and on walls: blood, soot, frost, cracks, magic circles. A fixed number, the oldest give way.
const CODE := """
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
uniform float now;
uniform sampler2D marks : filter_linear_mipmap_anisotropic;
varying flat vec4 look; // tile, share of its life, glow, age
varying flat vec3 tone;
void vertex() {
	float age = now - INSTANCE_CUSTOM.y; look = vec4(INSTANCE_CUSTOM.x, age / max(INSTANCE_CUSTOM.z, 0.01), INSTANCE_CUSTOM.w, age); tone = COLOR.rgb;
	vec3 c = (VIEW_MATRIX * MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; c *= 1.0 - 0.05 / max(length(c), 1.0) - 0.002; // a little nearer, or the ground swallows it
	VERTEX = c; NORMAL = normalize(mat3(VIEW_MATRIX) * MODEL_MATRIX[1].xyz);
	POSITION = look.y < 0.0 || look.y > 1.0 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECTION_MATRIX * vec4(c, 1.0);
}
void fragment() {
	int t = int(look.x + 0.5); vec4 m = texture(marks, (vec2(float(t % 4), float(t / 4)) + clamp(UV, 0.01, 0.99)) * 0.25);
	bool wet = t < 4 || t == 12 || t == 14; float grow = t == 12 ? smoothstep(0.0, 5.0, look.w) : smoothstep(0.0, 0.18, look.w);
	float r = length(UV * 2.0 - 1.0); float dry = smoothstep(4.0, 40.0, look.w);
	ALPHA = m.r * (wet ? smoothstep(grow, grow - 0.25, r * 0.85) * 0.93 : grow) * smoothstep(1.0, 0.75, look.y);
	ALBEDO = tone * (wet ? mix(0.32, 0.2, dry) * mix(1.25, 0.7, m.g) : 1.0);
	ROUGHNESS = wet ? mix(0.5, 0.9, dry) : 0.9; SPECULAR = wet ? 0.12 : 0.2; // smoother, the sky in it made blood pink
	EMISSION = tone * (t == 4 ? vec3(6.0, 1.6, 0.3) * 6.0 : vec3(1.0)) * m.g * look.z * exp(-look.w * 0.9);
	if (t == 4) ALBEDO = tone * (0.6 + 0.4 * m.g);
}
"""
var now := 0.
var _next := 0
var _most: int
var _mat := ShaderMaterial.new()


func _init(most: int) -> void:
	_most = most; _mat.shader = Shader.new(); _mat.shader.code = CODE; _mat.set_shader_parameter("marks", preload("res://battle/view/fx/marks.png"))
	var q := QuadMesh.new(); q.size = Vector2.ONE * 2; q.orientation = PlaneMesh.FACE_Y; q.material = _mat
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.use_colors = true; multimesh.use_custom_data = true; multimesh.mesh = q; multimesh.instance_count = most
	for i in most: multimesh.set_instance_custom_data(i, Color(0, -99, .01, 0))
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(dt: float) -> void:
	now += dt; _mat.set_shader_parameter("now", now)


## Tiles as in assets_src/ui/marks.py. `along`: a direction in which it is drawn out.
func add(tile: int, at: Vector3, up: Vector3, size: float, c: Color, life: float, glow := 0., along := Vector3.ZERO, stretch := 1.) -> void:
	if along.length_squared() < .01 or absf(along.normalized().dot(up)) > .95: along = Vector3(randf() - .5, randf() - .5, randf() - .5)
	var z := (along - up * along.dot(up)).normalized(); var x := up.cross(z)
	multimesh.set_instance_transform(_next, Transform3D(x * size, up, z * size * stretch, at + up * .025))
	multimesh.set_instance_color(_next, c); multimesh.set_instance_custom_data(_next, Color(tile, now, life, glow))
	_next = (_next + 1) % _most
