extends MultiMeshInstance3D
## Small signs over the heads of all soldiers, drawn in one call. The shader finds each man in a picture of places, so no script runs per man.

const Kit := preload("res://ui/kit/kit.gd")
const WIDE := 64
const ROWS := 32               # room for 2048 men
const DEAD := 12               # animations from here on: a fallen beast

var _now: ImageTexture
var _last: ImageTexture
var _part := 9.
var _men := Vector2i.ZERO      # own, enemies
var _mats: Array[ShaderMaterial] = []


func _init() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	for i in 2:
		var m := ShaderMaterial.new()
		m.shader = preload("res://ui/kit/shaders/marks.gdshader") if i == 0 else _through()
		m.set_shader_parameter("friend", Kit.TEAM[0].lightened(.12))
		m.set_shader_parameter("foe", Kit.TEAM[1])
		m.set_shader_parameter("hidden_ones", i == 1)
		m.render_priority = 20 + i
		_mats.append(m)
	_mats[0].next_pass = _mats[1]
	quad.material = _mats[0]
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = quad
	multimesh.instance_count = WIDE * ROWS
	multimesh.visible_instance_count = 0
	multimesh.custom_aabb = AABB(Vector3(-4000, -4000, -4000), Vector3(9000, 9000, 9000))
	custom_aabb = multimesh.custom_aabb
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The same shader without the depth test.
static func _through() -> Shader:
	var s := Shader.new()
	s.code = preload("res://ui/kit/shaders/marks.gdshader").code.replace("depth_draw_never;", "depth_draw_never, depth_test_disabled;")
	return s


## Every frame; part: time since the last step of the simulation, in steps.
func follow(sim: Object, part: float, delta_steps: float) -> void:
	if part < _part or delta_steps >= 1.: _step(sim)
	_part = part
	for m in _mats: m.set_shader_parameter("step_part", part)
	var own := PackedVector3Array()
	var enemies := PackedVector3Array()
	var all: PackedFloat32Array = sim.beasts(part)
	for i in range(0, all.size(), 10):
		if all[i + 6] >= DEAD: continue
		var at := Vector3(all[i + 2], all[i + 3], all[i + 4])
		if all[i + 1] < .5: own.append(at)
		else: enemies.append(at)
	var first := _men.x + _men.y
	var ends := Vector4i(_men.x, first, first + own.size(), first + own.size() + enemies.size())
	own.append_array(enemies)
	if own.size() > 24: own.resize(24)
	for m in _mats:
		m.set_shader_parameter("ends", ends)
		m.set_shader_parameter("beasts", own.size())
		if own.size(): m.set_shader_parameter("beast_at", own)
	multimesh.visible_instance_count = mini(first + own.size(), WIDE * ROWS)


func _step(sim: Object) -> void:
	var men: PackedVector3Array = sim.heads(0)
	var own := men.size()
	men.append_array(sim.heads(1))
	_men = Vector2i(own, men.size() - own)
	men.resize(WIDE * ROWS)
	var img := Image.create_from_data(WIDE, ROWS, false, Image.FORMAT_RGBF, men.to_byte_array())
	if not _now:
		_now = ImageTexture.create_from_image(img)
		_last = ImageTexture.create_from_image(img)
	else:
		var old := _last
		_last = _now
		_now = old
		_now.update(img)
	for m in _mats:
		m.set_shader_parameter("now_tex", _now)
		m.set_shader_parameter("last_tex", _last)
