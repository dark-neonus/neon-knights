extends "siege_test.gd"
## The player as flyer, peasant and rider of a beast, and the enemy's hero. `-- folk <race> <folder> [short]`, short: only the giant and the hero

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]; var bad := 0
	Settings.load(); DirAccess.make_dir_recursive_absolute(out)
	b = Battle.new(); b.options.merge({"map": "L01", "race": race, "enemy_race": "human" if race == "necropolis" else "necropolis", "weather": "W01", "army": 120, "skip": 5, "unit": "U14", "heroes": [true, true]}, true)
	b.bot = Quiet.new(); add_child(b); await _wait(.5)
	var p := b.player; var s: Dictionary = b.sim.player_state(1.0); var at := Vector2(s.pos.x, s.pos.z)
	var way := (Vector2.ONE * b.sim.map_size() / 2 - at).normalized(); p.yaw = atan2(way.x, way.y)
	if args.size() < 3:
		await _shot(out, race + "_flyer_ground")
		await _press(4, 1.0); p.pitch = .3; b.bot.walk = Vector2(0, 1); await _wait(1.2); p.pitch = -.12; await _shot(out, race + "_flyer")
		s = b.sim.player_state(1.0); var high: float = s.pos.y - b.sim.height(s.pos.x, s.pos.z); print("FOLK flyer %.1f m high, flies %s" % [high, p.wings.on]); bad += int(high < 4 or not p.wings.on)
		b.bot.walk = Vector2.ZERO
		for id: String in ["U15", "U16"]:
			b.sim.give_up(); await _wait(.2); b._enter(id, 0); await _wait(.5); p.yaw = atan2(way.x, way.y); p.pitch = -.1
			bad += int(b.sim.player_state(1.0).get("kind", 0) != Battle.KINDS[id]); await _shot(out, race + "_%s_fists" % id)
			p.press(true); await _wait(.5); p.press(false); await _wait(.08); await _shot(out, race + "_%s_blow" % id); await _wait(.5)
			p.take(1); await _wait(.6); await _shot(out, race + "_%s_hoe" % id)
			bad += int(p.hands.item != 1)
		b.sim.give_up(); await _wait(.2); b._enter("U11", 0); await _wait(1.0); p.yaw = atan2(way.x, way.y); p.pitch = -.12
		for k in 3: await _shot(out, race + "_beast%d" % k); b.bot.walk = Vector2(0, 1 if k == 0 else 0); p.pitch = [-.5, .1, 0.][k]; p.yaw += [0., 1.6, 0.][k]; await _wait(1.2)
		s = b.sim.player_state(1.0); print("FOLK rides %.1f m high, reins %s" % [s.pos.y - b.sim.height(s.pos.x, s.pos.z), s.reins])
	# The giant beside men.
	b.sim.give_up(); await _wait(.2); b._enter("U01", 0); await _wait(.3); s = b.sim.player_state(1.0); at = Vector2(s.pos.x, s.pos.z) + way * 60
	b.sim.spawn(0, Battle.BEAST, 1, at, .1); b.sim.spawn(0, 0, 12, at + Vector2(way.y, -way.x) * 13 - way * 8, 3.0); b.sim.put_player(at.x - way.x * 52, 999, at.y - way.y * 52)
	p.yaw = atan2(way.x, way.y); p.pitch = .22; await _wait(.4); await _shot(out, race + "_giant")
	var h := b.sim.enemy_hero(1.0); print("FOLK champion ", h); bad += int(h.is_empty())
	var seen := {}
	b.sim.give_up(); await _wait(.3); b._enter("U01", 0)
	for k in 130: # beside him, wherever he is; on foot last, for near by he gets off his horse
		await _wait(.15); h = b.sim.enemy_hero(1.0)
		if h.is_empty() or h[0] <= 0 or seen.has(int(h[6])) or int(h[6]) != 2 and k < 100:
			if k % 25 == 0 and h.size() > 0: b.sim.put_player(h[1] - 35.0 * signf(h[1] - b.sim.map_size() / 2), 999, h[3] - 35.0 * signf(h[3] - b.sim.map_size() / 2))
			continue
		if not b.sim.player_state(1.0).alive: b._enter("U01", 0)
		b.sim.put_player(h[1] + sin(h[7] + .8) * 8, h[2] + 1.0, h[3] + cos(h[7] + .8) * 8); await _wait(.05); h = b.sim.enemy_hero(1.0); s = b.sim.player_state(1.0)
		var d: Vector3 = Vector3(h[1], h[2] + 1.8, h[3]) - s.pos - Vector3(0, 1.6, 0); p.yaw = atan2(d.x, d.z); p.pitch = atan2(d.y, Vector2(d.x, d.z).length()); await _wait(.04)
		seen[int(h[6])] = true; await _wait(.5 if h[6] == 2 else 0.); await _shot(out, race + "_champion%d" % int(h[6]))
	print("FOLK ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)
