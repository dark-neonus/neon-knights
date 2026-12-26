extends RefCounted
## Clips put together from others when a people is loaded: shields carried low, and held up while running.
const BONES := 23
const SPINE := 4 # upper end of the back; bone 1 is the hip, 2 to 14 the body above it, 7 to 10 the left arm
const WAIST := Vector3(0, 1.0, 0)


## Adds the clips to the table and gives back all frames.
static func add(data: PackedByteArray, clips: Dictionary) -> PackedByteArray:
	var f := data.to_float32_array()
	# Knights go with the shield up, legs running; legionaries rest with the shield at the side.
	_mix(f, clips, "guard_run", "u05_shield_run", "u05_block", func(b: int) -> bool: return b >= 2 and b <= 14, false)
	_mix(f, clips, "guard_run_spear", "u02_spear_run", "block", func(b: int) -> bool: return b >= 2 and b <= 14, false)
	_mix(f, clips, "spear_rest", "u02_spear_idle", "u01_sword_idle", func(b: int) -> bool: return b >= 7 and b <= 10, true)
	return f.to_byte_array()


## The frames of `low` with some bones of `top`, which follow the hip or, for an arm alone, the shoulders.
static func _mix(f: PackedFloat32Array, clips: Dictionary, name: String, low: String, top: String, takes: Callable, arm: bool) -> void:
	var a: Dictionary = clips[low]; var b: Dictionary = clips[top]
	var start := f.size() / (BONES * 12)
	for i in int(a.frames):
		var from := int(a.start) + i; var other := int(b.start) + i % int(b.frames)
		var shift := Transform3D()
		if arm: shift = _at(f, from, SPINE) * _at(f, other, SPINE).affine_inverse()
		else: shift.origin = _at(f, from, 1) * WAIST - _at(f, other, 1) * WAIST
		for bone in BONES:
			var m := shift * _at(f, other, bone) if takes.call(bone) else _at(f, from, bone)
			for r in 3: f.append_array([m.basis.x[r], m.basis.y[r], m.basis.z[r], m.origin[r]])
	clips[name] = {"start": start, "frames": a.frames, "loop": a.loop}


static func _at(f: PackedFloat32Array, frame: int, bone: int) -> Transform3D:
	var k := (frame * BONES + bone) * 12
	return Transform3D(Vector3(f[k], f[k + 4], f[k + 8]), Vector3(f[k + 1], f[k + 5], f[k + 9]), Vector3(f[k + 2], f[k + 6], f[k + 10]), Vector3(f[k + 3], f[k + 7], f[k + 11]))
