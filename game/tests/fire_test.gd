extends "engine_test.gd"
## Fire on the field and the traces after it. `-- fire <folder> <hour>`

func run(args: Array) -> void:
	var out: String = args[0]
	b = Battle.new(); b.options.merge({"map": "L01", "weather": "W01", "army": 300, "skip": 40, "hour": float(args[1])}, true)
	b.bot = Quiet.new(); add_child(b); await _wait(1.0)
	var p: Vector3 = b.player.cam.position; var fwd := Vector3(sin(b.player.yaw), 0, cos(b.player.yaw))
	var cam := Camera3D.new(); cam.fov = 70; add_child(cam)
	var mid := p + fwd * 10.0; mid.y = b.sim.floor(mid.x, 999, mid.z)
	cam.look_at_from_position(mid - fwd * 11.0 + Vector3(0, 6, 0), mid); cam.current = true
	for i in 7:
		var at := mid + Vector3(randf_range(-7, 7), 0, randf_range(-6, 6)); at.y = b.sim.floor(at.x, 999, at.z)
		b.sim.ignite(at, 2)
		for k in 6: b.blaze.fallen(b.sim, at + Vector3(randf_range(-3, 3), 0, randf_range(-3, 3)), [0, 1, 5][k % 3])
	await _wait(7.0); await _shot(out, "burning")
	await _wait(32.0); await _shot(out, "after")
	print("FIRE ok, left burning: ", b.sim.blazes().size() / 5); get_tree().quit(0)
