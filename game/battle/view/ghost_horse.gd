class_name GhostHorse extends Node3D
## The spirit horse as its rider sees it: the horse of his people, drawn as light, with a burning mane. Looks along -Z, the rider's eyes are at the origin.
const COLOURS := {"human": Color(.45, .72, 1.0), "elf": Color(.50, 1.0, .62), "necropolis": Color(1.0, .20, .26)}
const EYES := Vector3(0, 2.42, .10) # of a rider, in the space of the model
const SHADER := """
shader_type spatial;
render_mode blend_mix, depth_prepass_alpha, cull_back, unshaded, shadows_disabled;
uniform vec3 colour;
uniform float shown = 0.0;
uniform float dense = 0.0; // seen from outside, under another rider
uniform float gallop = 0.0;
varying vec3 at;
void vertex() {
	at = VERTEX;
	// UV2.y: hair and eyes. COLOR.b: how loosely a point of the mane hangs.
	float t = TIME * (4.0 + 7.0 * gallop); float loose = COLOR.b * COLOR.b;
	VERTEX += loose * vec3(sin(t + at.z * 9.0) * 0.06, sin(t * 0.8 + at.z * 7.0) * 0.04 + 0.05, -0.06 - 0.16 * gallop + cos(t * 0.7 + at.z * 6.0) * 0.04);
}
void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.8); float hair = UV2.y * step(0.01, COLOR.b); float eye = UV2.y * (1.0 - step(0.01, COLOR.b));
	float mist = 0.5 + 0.5 * sin(at.z * 11.0 + sin(at.y * 9.0 + TIME * 1.7) * 2.0 - TIME * 2.3) * sin(at.x * 13.0 - TIME * 1.1 + at.y * 7.0);
	float light = (0.13 + 0.10 * mist) * (0.25 + 0.75 * COLOR.r) + 0.85 * rim + hair * (0.30 + 0.55 * COLOR.b) + 2.0 * eye;
	light += dense * (0.55 + 0.75 * clamp(NORMAL.y * 0.6 + 0.4, 0.0, 1.0)) * (0.4 + 0.6 * COLOR.r); // by day a dim ghost would be lost before grass and sky
	ALBEDO = mix(colour * colour, vec3(1.0), clamp(rim * 0.40 + eye + 0.25 * hair * COLOR.b, 0.0, 1.0)) * light;
	float low = smoothstep(0.0, 1.0, at.y); // the legs melt into the air
	ALPHA = clamp((0.40 + 0.50 * rim + 0.10 * mist - 0.45 * hair * COLOR.b + eye + dense) * mix(0.35 + 0.5 * dense, 1.0, low) * shown, 0.0, 1.0);
}
"""
var _mat := ShaderMaterial.new()
var _shown := 0.0
var _beat := 0.0
var _play: AnimationPlayer
var _gait := ""

func _init(race := "human") -> void:
	var s := Shader.new(); s.code = SHADER; _mat.shader = s
	var c: Color = COLOURS[race]; _mat.set_shader_parameter("colour", Vector3(c.r, c.g, c.b))
	var from: Array = UnitLibrary.RACES[race]
	var body: Node3D = (load("res://assets/%s/units/%s-G01.glb" % from) as PackedScene).instantiate()
	body.name = "body"; body.rotation.y = PI; body.position = -EYES * Vector3(-1, 1, -1); add_child(body)
	for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		m.visible = m.name == "LOD0"; m.material_override = _mat; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_play = body.find_children("*", "AnimationPlayer", true, false)[0]
	for n in ["ride_idle", "ride_run"]: _play.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	visible = false

## `eyes`: place of the rider's eyes, `yaw`: where he looks, as the camera turns.
func ride(dt: float, on: bool, eyes: Vector3, yaw: float, speed: float) -> void:
	_shown = move_toward(_shown, 1.0 if on else 0.0, dt * (2.5 if on else 1.8)); visible = _shown > 0.0
	if not visible: return
	var g := clampf(speed / 18.0, 0, 1); _beat += dt * lerpf(2.0, 11.0, g)
	var gait := "ride_run" if speed > 1.0 else "ride_idle"
	if gait != _gait: _gait = gait; _play.play(gait, .25)
	_play.speed_scale = 1.0 if speed <= 1.0 else clampf(speed / 14.0, .5, 1.5)
	_mat.set_shader_parameter("shown", smoothstep(0, 1, _shown)); _mat.set_shader_parameter("gallop", g)
	position = eyes + Vector3(0, -.06 + sin(_beat) * (.01 + .03 * g) - (1.0 - _shown) * .5, 0)
	rotation = Vector3(sin(_beat + 1.2) * (.012 + .03 * g) - .03 * g, yaw, 0)
