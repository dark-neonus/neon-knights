extends SceneTree
## Fair shots in a real castle: no soldier's arrow may cross a wall or floor, and defenders and attackers must still hit each other.
##   scripts/turn.sh tools/godot/godot --headless --path game -s tests/sight_test.gd -- [race]


func _initialize() -> void: _run.call_deferred()


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args(); var race: String = args[0] if args else "elf"
	var b: Node = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	b.options.merge({"map": "L03D", "mode": "M04", "race": race, "enemy_race": "human", "lives": 600, "weather": "W01"}, true)
	root.add_child(b); await create_timer(2.).timeout; paused = true
	var state: Dictionary = b.sim.match_state(); print("alive ", state.alive, " pool ", state.pool)
	for i in 30 * 90: b.sim.step() # until they meet
	for share: float in [1.0, .4]:
		b.sim.set_sight(share); b.sim.take_events()
		var shot := 0; var hit := 0; var most := 0; var sum := 0; var n := 30 * 75
		for i in n:
			var t := Time.get_ticks_usec(); b.sim.step(); t = Time.get_ticks_usec() - t; most = maxi(most, t); sum += t
			var e: PackedFloat32Array = b.sim.take_events()
			for k in range(0, e.size(), 6):
				if e[k] == 4: shot += 1
				elif e[k] == 5: hit += 1
		state = b.sim.match_state()
		print("%s, sight %.1f: %d shots, %d hits, %.2f ms a tick, worst %.1f, alive %s, pool %s, winner %d" % [race, share, shot, hit, sum / 1000. / n, most / 1000., state.alive, state.pool, state.winner])
	quit()
