class_name GhostHorse extends Node3D
## The spirit horse as its rider sees it: neck, head and flowing mane, drawn as light. Looks along -Z, the rider's eyes are at the origin.
const COLOURS := {"human": Color(.45, .72, 1.0), "elf": Color(.50, 1.0, .62), "necropolis": Color(1.0, .20, .26)}
## Centre line from the withers to the lips: y, z, half width, half height.
const BODY := [[-1.40, .30, .30, .44], [-1.16, -.08, .25, .42], [-.98, -.45, .17, .34], [-.76, -.78, .128, .27], [-.60, -1.02, .108, .215], [-.60, -1.17, .118, .215], [-.69, -1.29, .112, .200],
	[-.82, -1.42, .080, .140], [-.93, -1.53, .074, .108], [-1.00, -1.60, .066, .086], [-1.03, -1.635, .015, .02]]
const SHADER := """
shader_type spatial;
render_mode blend_mix, depth_prepass_alpha, cull_disabled, shadows_disabled;
uniform vec3 colour;
uniform float shown = 0.0;
uniform float gallop = 0.0;
varying vec3 at;
void vertex() {
	at = VERTEX;
	// COLOR.r: how loosely a point of the mane hangs.
	float t = TIME * (4.0 + 7.0 * gallop);
	VERTEX += COLOR.r * vec3(sin(t + at.z * 9.0) * 0.07 + 0.05, sin(t * 0.8 + at.z * 7.0) * 0.03, 0.10 + 0.16 * gallop + cos(t * 0.7 + at.z * 6.0) * 0.05);
}
void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	float rim = pow(1.0 - abs(dot(n, VIEW)), 1.6);
	float mist = 0.5 + 0.5 * sin(at.z * 17.0 + sin(at.y * 13.0 + TIME * 1.7) * 2.0 + TIME * 2.3) * sin(at.x * 21.0 - TIME * 1.1 + at.y * 9.0);
	float light = 0.10 + 0.95 * rim + 0.16 * mist + 0.55 * COLOR.r + 2.2 * COLOR.g;
	ALBEDO = vec3(0.0);
	EMISSION = mix(colour * colour, vec3(1.0), clamp(rim * 0.45 + COLOR.g, 0.0, 1.0)) * light * 1.1;
	ALPHA = clamp((0.34 + 0.55 * rim + 0.12 * mist - 0.35 * COLOR.r * (1.0 - UV.y * 0.4) + COLOR.g) * shown, 0.0, 1.0);
	ROUGHNESS = 1.0; SPECULAR = 0.0;
}
"""
var _mat := ShaderMaterial.new()
var _shown := 0.0
var _beat := 0.0

func _init(race := "human") -> void:
	var s := Shader.new(); s.code = SHADER; _mat.shader = s
	var c: Color = COLOURS[race]; _mat.set_shader_parameter("colour", Vector3(c.r, c.g, c.b))
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[PackedVector3Array] = []; var crest: Array[Vector3] = []
	var n := (BODY.size() - 1) * 5
	for i in n + 1:
		var p := _along(i / 5.0); var q := _along(minf(i / 5.0 + .05, BODY.size() - 1)); var o := _along(maxf(i / 5.0 - .05, 0))
		var up: Vector2 = Vector2(q[0] - o[0], q[1] - o[1]).normalized().orthogonal() # y, z
		if up.x < 0: up = -up
		var ring := PackedVector3Array()
		for k in 20:
			var a := k * TAU / 20; var w: float = signf(cos(a)) * pow(absf(cos(a)), .85) * p[2] * (1.0 - .22 * maxf(sin(a), 0))
			ring.append(Vector3(w, p[0] + up.x * sin(a) * p[3], p[1] + up.y * sin(a) * p[3]))
		rings.append(ring); crest.append(Vector3(0, p[0] + up.x * p[3], p[1] + up.y * p[3]))
	st.set_smooth_group(0); st.set_color(Color(0, 0, 0))
	for i in n:
		for k in 20:
			var a := rings[i][k]; var b := rings[i][(k + 1) % 20]; var c1 := rings[i + 1][k]; var d := rings[i + 1][(k + 1) % 20]
			for v: Vector3 in [a, c1, b, b, c1, d]: st.add_vertex(v)
	for s1: float in [-1.0, 1.0]: # ears
		var base := Vector3(.060 * s1, -.415, -1.04); var tip := base + Vector3(.026 * s1, .145, -.045)
		for k in 8:
			var a := k * TAU / 8; var b := (k + 1) * TAU / 8
			for v: Vector3 in [base + Vector3(cos(a) * .034, 0, sin(a) * .026), tip, base + Vector3(cos(b) * .034, 0, sin(b) * .026)]: st.add_vertex(v)
	st.index(); st.generate_normals()
	st.set_smooth_group(-1)
	var mesh := st.commit()
	var mane := SurfaceTool.new(); mane.begin(Mesh.PRIMITIVE_TRIANGLES)
	var r := RandomNumberGenerator.new(); r.seed = 4
	for i in 170: # locks of hair along the crest, falling to the left side
		var f := r.randf_range(4.0, 22.0); var root := crest[int(f)].lerp(crest[int(f) + 1], f - int(f)) + Vector3(r.randf_range(-.02, .02), -.01, 0)
		var long := r.randf_range(.22, .42); var side := r.randf_range(-.15, 1.0); var last: Array = []
		for k in 5:
			var t := k / 4.0; var mid := root + Vector3(side * long * .62 * t, long * (.55 * t - 1.15 * t * t), .22 * long * t); var w := .030 * (1.0 - t * .85)
			var pair := [mid - Vector3(0, 0, w), mid + Vector3(0, 0, w), t]
			if last:
				for v: Array in [[last[0], last[2]], [last[1], last[2]], [pair[0], t], [last[1], last[2]], [pair[1], t], [pair[0], t]]:
					mane.set_color(Color(clampf(v[1], .08, 1.0), 0, 0)); mane.set_uv(Vector2(0, v[1])); mane.set_normal(Vector3(.6, .8, 0)); mane.add_vertex(v[0])
			last = pair
	mane.commit(mesh)
	var eyes := SurfaceTool.new(); eyes.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s1: float in [-1.0, 1.0]:
		var ball := SphereMesh.new(); ball.radius = .015; ball.height = .022; ball.radial_segments = 10; ball.rings = 6
		var v := ball.get_mesh_arrays()
		for i: int in v[Mesh.ARRAY_INDEX]: eyes.set_color(Color(0, 1, 0)); eyes.set_normal(v[Mesh.ARRAY_NORMAL][i]); eyes.add_vertex(v[Mesh.ARRAY_VERTEX][i] + Vector3(.101 * s1, -.565, -1.215))
	eyes.commit(mesh)
	var m := MeshInstance3D.new(); m.mesh = mesh; m.material_override = _mat; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.name = "body"; add_child(m)
	visible = false

static func _along(t: float) -> Array:
	var i := mini(int(t), BODY.size() - 2); var f := t - i; var out := []
	for k in 4: out.append(cubic_interpolate(BODY[i][k], BODY[i + 1][k], BODY[maxi(i - 1, 0)][k], BODY[mini(i + 2, BODY.size() - 1)][k], f))
	return out

## `eyes`: place of the rider's eyes, `yaw`: where he looks, as the camera turns.
func ride(dt: float, on: bool, eyes: Vector3, yaw: float, speed: float) -> void:
	_shown = move_toward(_shown, 1.0 if on else 0.0, dt * (2.5 if on else 1.8)); visible = _shown > 0.0
	if not visible: return
	var g := clampf(speed / 12.0, 0, 1); _beat += dt * lerpf(2.0, 11.0, g)
	_mat.set_shader_parameter("shown", smoothstep(0, 1, _shown)); _mat.set_shader_parameter("gallop", g)
	position = eyes + Vector3(0, -.06 + sin(_beat) * (.01 + .05 * g) - (1.0 - _shown) * .5, 0)
	rotation = Vector3(sin(_beat + 1.2) * (.012 + .055 * g) - .05 * g, yaw, 0)
