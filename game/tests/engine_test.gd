extends "siege_test.gd"
## Siege engines at work and in the player's hands. `-- engine <race of the castle> <folder> [race of the attackers]`

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]; var bad := 0; var own: String = args[2] if args.size() > 2 else "human"
	b = Battle.new(); b.options.merge({"map": "L03", "mode": "M05", "race": own, "enemy_race": race, "weather": "W01", "army": 300, "skip": 18}, true)
	b.bot = Quiet.new(); add_child(b); await _wait(.4); race = own + "_" + race # names of the pictures
	for k in 4:
		var e := b.sim.engines(); var o := k * 11; if o >= e.size(): bad += 1; break
		var yaw := e[o + 5]; var ahead := Vector3(sin(yaw), 0, cos(yaw)); var side := Vector3(-ahead.z, 0, ahead.x)
		var at := Vector3(e[o + 2], e[o + 3], e[o + 4]); var from := at + ahead * (8 + k * 1.5 if k < 3 else 9.0) + side * 7
		b.sim.put_player(from.x, 999, from.z); b.player.yaw = atan2(at.x - from.x, at.z - from.z); b.player.pitch = .08
		await _wait(.3); await _shot(out, "%s_engine%d" % [race, k])
	# He takes over a throwing engine and shoots.
	var e := b.sim.engines(); b.sim.put_player(e[2] - sin(e[5]) * 4.0, 999, e[4] - cos(e[5]) * 4.0); await _wait(.1); await _press(16, .5)
	if b.sim.player_state(1).at_hand != 8: bad += 1; print("ENGINE not taken: ", b.sim.player_state(1).at_hand)
	b.player.yaw = e[5]; b.player.pitch = .1
	for i in 40:
		if b.sim.player_state(1).loading <= 0.0: break
		await _wait(.25)
	var cam := Camera3D.new(); cam.fov = 60; add_child(cam); var ahead := Vector3(sin(e[5]), 0, cos(e[5])); var foot := Vector3(e[2], e[3], e[4])
	cam.look_at_from_position(foot + ahead * 7 + Vector3(-ahead.z, 0, ahead.x) * 6 + Vector3(0, 3.6, 0), foot + Vector3(0, 2.6, 0)); cam.current = true; await _wait(.3); await _shot(out, race + "_ready")
	b.player._attack = .8; await _wait(.22); await _shot(out, race + "_throw"); await _wait(.15); await _shot(out, race + "_follow")
	b.player.cam.current = true; await _wait(.6); await _shot(out, race + "_stone")
	if b.sim.engines()[7] > 2.0: bad += 1; print("ENGINE did not shoot")
	await _press(16, .2)
	if b.sim.player_state(1).engine != 0: bad += 1
	print("ENGINE ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)

## The guards may ride out against him; he has to live through it.
func _wait(s: float) -> void:
	var end := Time.get_ticks_msec() + int(s * 1000)
	while Time.get_ticks_msec() < end:
		var p := b.sim.player_state(1)
		if p.get("alive", false) and p.get("hp", 1000) < 700: b.sim.hurt_player(-300)
		await get_tree().process_frame
