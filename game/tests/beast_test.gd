extends "siege_test.gd"
## A beast with riders, the view from its back, and every new weapon in the player's hands. `-- beast <race> <folder>`

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]; var bad := 0
	b = Battle.new(); b.options.merge({"map": "L01", "race": race, "enemy_race": "human" if race != "human" else "elf", "weather": "W01", "army": 2}, true)
	b.bot = Quiet.new(); add_child(b); await _wait(.4)
	var at: Vector3 = b.sim.player_state(1).pos; var mid := Vector2(256, 256) if b.sim.map_size() > 500 else Vector2.ONE * b.sim.map_size() / 2
	var way := (mid - Vector2(at.x, at.z)).normalized(); var spot := Vector2(at.x, at.z) + way * 24
	b.sim.spawn(0, Battle.BEAST, 1, spot, .1); b.sim.spawn(0, 2, 4, spot, 5.0)
	var side := Vector2(-way.y, way.x)
	for k in [3, 5, 6, 7, 8, 9]: b.sim.spawn(0, k, 1, Vector2(at.x, at.z) + way * 9 + side * (k - 6) * 2.2, .1)
	b.player.yaw = atan2(way.x, way.y); b.player.pitch = .12; await _wait(.3); await _shot(out, race + "_line")
	await _wait(2.6)
	var p := b.sim.beast_at(0); var from := Vector2(p.x, p.z) + side * 15 + way * 9
	b.sim.put_player(from.x, 999, from.y); b.player.yaw = atan2(p.x + way.x * 3 - from.x, p.z + way.y * 3 - from.y); b.player.pitch = .25; await _wait(.25); await _shot(out, race + "_side")
	for k in [1, -1]: # the whole giant, from the sunny side and from the other
		p = b.sim.beast_at(0); from = Vector2(p.x, p.z) + (side * k + way * .6) * 26
		b.sim.put_player(from.x, 999, from.y); b.player.yaw = atan2(p.x - from.x, p.z - from.y); b.player.pitch = .3; await _wait(.2); await _shot(out, race + ("_whole" if k == 1 else "_whole2"))
	p = b.sim.beast_at(0); b.sim.put_player(p.x + side.x * 4.5, p.y, p.z + side.y * 4.5); await _wait(.1); await _shot(out, race + "_near")
	await _press(16, .6); var s: Dictionary = b.sim.player_state(1); var high: float = s.pos.y - b.sim.height(s.pos.x, s.pos.z)
	print("BEAST %s rides %.1f m high, at hand %d" % [race, high, s.at_hand]); if s.at_hand != 5 or high < 7: bad += 1
	b.player.pitch = -.25; await _wait(1.5); await _shot(out, race + "_back")
	b.bot.walk = Vector2(0, -1); await _wait(1.2); b.bot.walk = Vector2.ZERO; b.player.pitch = -.1; await _shot(out, race + "_riders")
	await _press(16, .5); s = b.sim.player_state(1); if s.at_hand == 5 or s.hp < 40: bad += 1; print("BEAST step off failed")
	b.player.pitch = 0.0
	for k in [3, 5, 6, 7, 8, 9]: b.player.hands.equip(k); await _wait(.35); await _shot(out, "%s_hand%d" % [race, k])
	print("BEAST ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)
