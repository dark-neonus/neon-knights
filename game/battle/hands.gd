class_name Hands extends Node3D
## First-person arms and weapons, moved by code. Child of the camera.
# Poses of the right hand: position, then rotation in degrees (weapon points along +Y of the hand).
const POSES := {
	"idle": [Vector3(.27, -.27, -.52), Vector3(-34, 14, 12)],
	"wind0": [Vector3(.50, -.10, -.46), Vector3(18, -10, -48)], "hit0": [Vector3(-.12, -.20, -.80), Vector3(-82, 30, 62)], "end0": [Vector3(-.44, -.44, -.58), Vector3(-70, 60, 96)],
	"wind1": [Vector3(-.22, -.12, -.50), Vector3(4, 30, 62)], "hit1": [Vector3(.18, -.20, -.82), Vector3(-84, -20, -50)], "end1": [Vector3(.60, -.40, -.52), Vector3(-66, -50, -88)],
	"wind2": [Vector3(.24, .20, -.42), Vector3(38, 0, 6)], "hit2": [Vector3(.10, -.12, -.86), Vector3(-78, 4, 8)], "end2": [Vector3(.04, -.55, -.66), Vector3(-122, 6, 10)],
	"wind3": [Vector3(.36, -.24, -.30), Vector3(-78, 8, 0)], "hit3": [Vector3(.08, -.18, -1.10), Vector3(-90, 4, 0)], "end3": [Vector3(.16, -.26, -.86), Vector3(-84, 6, 0)],
	"block": [Vector3(.10, -.20, -.52), Vector3(-6, 10, 66)], "run": [Vector3(.33, -.36, -.46), Vector3(-16, 24, -16)],
	"spear": [Vector3(.36, -.30, -.42), Vector3(-76, 6, 0)], "spear_run": [Vector3(.42, -.42, -.40), Vector3(-40, 10, -8)],
}
const SHIELD := {"idle": [Vector3(-.50, -.52, -.62), Vector3(-6, 24, 6)], "block": [Vector3(-.13, -.22, -.60), Vector3(0, 4, 0)], "run": [Vector3(-.60, -.62, -.52), Vector3(10, 36, 14)]}
const GEAR := {0: ["W01", ""], 1: ["W02", "W06"], 2: ["W03", ""], 4: ["W05", "W07"]}
## Squeezed into the front of the depth range, so that soldiers never cut through the weapon.
const SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D atlas : source_color;
uniform vec3 team : source_color;
void vertex() { POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0); POSITION.z = mix(POSITION.w, POSITION.z, 0.25); }
void fragment() { vec4 t = texture(atlas, UV); float k = max(UV2.x, (1.0 - t.a) / 0.8); ALBEDO = mix(t.rgb, team * (0.4 + 1.3 * dot(t.rgb, vec3(0.33))), k); ROUGHNESS = 0.55; METALLIC = 0.2; }
"""
var right := Node3D.new()
var left := Node3D.new()
var arrow: Node3D
var _arms: Array[Node3D] = []
var kind := 0
var charge := 0.0
var _combo := 0
var _strike := -1.0 # time since release
var _freeze := 0.0
var _sway := Vector2.ZERO
var _bob := 0.0
var _kick := Vector3.ZERO
var _mats := {} # one material per race folder
var race := "human"

func _ready() -> void:
	add_child(right); add_child(left)
	var shader := Shader.new(); shader.code = SHADER
	for r: Array in UnitLibrary.RACES.values():
		var m := ShaderMaterial.new(); m.shader = shader
		m.set_shader_parameter("atlas", load("res://assets/%s/atlas.png" % r[0])); m.set_shader_parameter("team", Army.TEAMS[0])
		_mats[r[0]] = m

func equip(k: int) -> void:
	kind = k; charge = 0.0; _strike = -1.0; _arms.clear()
	for n in right.get_children() + left.get_children(): n.queue_free()
	arrow = null
	var gear: Array = GEAR[k]; var bow := k == 2
	# Models look along +Z, the camera along -Z.
	var r := Node3D.new(); r.rotation.y = PI; right.add_child(r)
	var l := Node3D.new(); l.rotation.y = PI; left.add_child(l)
	var arms: Node3D = _model(UnitLibrary.SLOTS[k] + "-arms")
	for part in ["hand_r", "arm_r", "hand_l", "arm_l"]:
		var n: Node3D = arms.find_child(part, true, false)
		n.get_parent().remove_child(n); n.owner = null; (r if part.ends_with("r") else l).add_child(n)
		if part.begins_with("arm"): _arms.append(n)
	arms.queue_free()
	(l if bow else r).add_child(_model(gear[0]))
	if gear[1] != "":
		var s := _model(gear[1]); s.position = Vector3(0, .04, .09); l.add_child(s)
	if bow: arrow = _model("X-W01"); left.add_child(arrow)
	left.visible = bow or gear[1] != ""

func _model(id: String) -> Node3D:
	var r: Array = UnitLibrary.RACES[race]; var path := "res://assets/%s/%s-%s.glb" % [r[0], r[1], id]
	if not ResourceLoader.exists(path): r = UnitLibrary.RACES.human; path = "res://assets/units/%s.glb" % (id if id.begins_with("X-") else "H-" + id)
	var n: Node3D = (load(path) as PackedScene).instantiate()
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.material_override = _mats[r[0]]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

func release() -> void:
	_strike = 0.0; _combo = 3 if kind == 1 else (_combo + 1) % 4

func hit() -> void: _freeze = .06
func kick(v: Vector3) -> void: _kick += v
func look(d: Vector2) -> void: _sway = (_sway + d * .0006).limit_length(.06)

func update(dt: float, speed: float, running: bool, blocking: bool) -> void:
	if _freeze > 0.0: _freeze -= dt; return
	_sway = _sway.lerp(Vector2.ZERO, 1 - exp(-9 * dt)); _kick = _kick.lerp(Vector3.ZERO, 1 - exp(-10 * dt))
	_bob += dt * speed * 1.75
	var bob := Vector3(sin(_bob) * .012, -absf(cos(_bob)) * .016, 0) * minf(speed / 3.0, 1.6) + Vector3(0, sin(Time.get_ticks_msec() * .0016) * .004, 0)
	position = bob + Vector3(-_sway.x, _sway.y, 0) + _kick
	var rest: Array = POSES[("spear_run" if running else "spear") if kind == 1 else "run" if running else "idle"]
	if kind == 2: _bow(dt, running)
	else:
		var goal := rest; var rate := 12.0; var c := str(3 if kind == 1 else (_combo + 1) % 4)
		if _strike >= 0.0:
			_strike += dt; c = str(_combo)
			if _strike < .15: goal = POSES["hit" + c]; rate = 26.0
			elif _strike < .30: goal = POSES["end" + c]; rate = 20.0
			elif _strike > .55: _strike = -1.0
		elif charge > 0.0: goal = POSES["wind" + c]; rate = 16.0
		elif blocking and not left.visible: goal = POSES.block; rate = 18.0
		_go(right, goal, rate, dt)
		if charge > .95 and _strike < 0: right.position += Vector3(randf() - .5, randf() - .5, 0) * .004
	if left.visible and kind != 2: _go(left, SHIELD["block" if blocking else "run" if running else "idle"], 16.0, dt)
	# The forearm always comes from the shoulder, however the wrist turns.
	for i in _arms.size():
		var arm := _arms[i]; var side := 1.0 if i == 0 else -1.0
		var z := (Vector3(.30 * side, -.52, .12) - global_transform.affine_inverse() * arm.global_position).normalized()
		var x := Vector3.UP.cross(z).normalized()
		arm.global_basis = global_basis * Basis(x, z.cross(x), z)

func _bow(dt: float, running: bool) -> void:
	if _strike >= 0.0:
		_strike += dt
		if _strike > .35: _strike = -1.0
	var up := charge > 0.0 or _strike >= 0.0
	_go(left, [Vector3(-.12, -.10, -.72), Vector3(0, 0, -14)] if up else [Vector3(-.36, -.42, -.58), Vector3(-20, 20, -50 if running else -34)], 14.0, dt)
	var pull := charge * .42
	arrow.visible = _strike < 0.0
	arrow.transform = Transform3D(Basis.from_euler(Vector3(-PI / 2, 0, 0)), Vector3(.03, .02, -.18 + pull))
	_go(right, [left.position + Vector3(.05, .0, .22 + pull), Vector3(0, 0, 0)] if up else [Vector3(.42, -.52, -.5), Vector3.ZERO], 30.0 if up else 12.0, dt)

func _go(n: Node3D, pose: Array, rate: float, dt: float) -> void:
	var k := 1 - exp(-rate * dt); var d: Vector3 = pose[1]
	n.position = n.position.lerp(pose[0], k)
	n.quaternion = n.quaternion.slerp(Quaternion.from_euler(Vector3(deg_to_rad(d.x), deg_to_rad(d.y), deg_to_rad(d.z))), k)
