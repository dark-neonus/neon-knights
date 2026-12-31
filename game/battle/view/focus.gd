class_name FocusView extends RefCounted
## Where the eyes rest: a little more contrast about one to three enemies near, the rest a little darker and greyer;
## with none near, a very little contrast about the furthest in the middle of view; in a crowd nothing. See look_pass.gd.
const FADE := .5 # seconds
var strength := 0.0 # above 0: near enemies, below 0: far ones
var _want := 0.0
var _at := Vector3.ZERO
var _next := Vector3.ZERO

## Ten times a second.
func look(sim: BattleSim, cam: Camera3D, on: bool) -> void:
	var f: Vector4 = sim.focus(cam.position, -cam.global_basis.z) if on and Settings.focus else Vector4.ZERO
	_want = f.x
	if f.x != 0.0: _next = Vector3(f.y, f.z, f.w)

func draw(dt: float, cam: Camera3D, look_pass: LookPass) -> void:
	if strength == 0.0: _at = _next
	strength = move_toward(strength, _want, dt / FADE)
	if strength * _want > 0.0: _at = _at.lerp(_next, 1.0 - exp(-8.0 * dt))
	var v := Vector4.ZERO
	if strength != 0.0 and not cam.is_position_behind(_at):
		var uv := cam.unproject_position(_at) / cam.get_viewport().get_visible_rect().size
		v = Vector4(uv.x, uv.y, cam.global_position.distance_to(_at), strength)
	look_pass.focus = v
