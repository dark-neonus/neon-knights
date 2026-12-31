extends SceneTree
## Checks that the shake moves only the picture: `--headless -s tests/impact_test.gd`.
var bad := 0

func _initialize() -> void:
	var cam := Camera3D.new(); root.add_child(cam)
	var turned := Vector3(-.21, 2.4, 0)
	cam.rotation = turned
	var aim := -cam.basis.z
	var off := 0.0; var moved := 0.0; var rolled := 0.0; var aimed := 0.0
	for share: float in [1.0, 0.0]:
		Settings.shake = share
		var hit := Impact.new()
		for i in 120:
			if i % 10 == 0: hit.add(5.0); hit.thrust(Vector3(1, -1, 1), 1.0)
			cam.position = Vector3.ZERO; cam.rotation = turned
			hit.apply(cam, false, 1.0 / 60)
			off = maxf(off, (-cam.basis.z).angle_to(aim))
			if share > 0.0: moved = maxf(moved, cam.position.length()); rolled = maxf(rolled, absf(cam.rotation.z))
			else: aimed = maxf(aimed, cam.position.length() + absf(cam.rotation.z))
	_check("the aim is the same with full shake (off by %.6f rad)" % off, off < .0005)
	_check("the picture does move (%.3f m, %.3f rad)" % [moved, rolled], moved > .02 and rolled > .02)
	_check("and stays within bounds", moved < .3 and rolled < .2)
	_check("at 0 nothing moves", aimed == 0.0)
	var crowd := Impact.new()
	for i in 50: crowd.add(.3)
	_check("a crowd of blows is limited (%.2f)" % crowd.shake, crowd.shake <= Impact.MOST)
	quit(bad)

func _check(what: String, ok: bool) -> void:
	print(("  ok   " if ok else "  FAIL ") + what); if not ok: bad += 1
