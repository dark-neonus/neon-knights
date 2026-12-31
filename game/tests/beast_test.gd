extends "siege_test.gd"
## A beast with riders, the view from its back, and every new weapon in the player's hands. `-- beast <race> <folder>`

func run(args: Array) -> void:
	var race: String = args[0]; var out: String = args[1]; var bad := 0
	b = Battle.new(); b.options.merge({"map": "L01", "race": race, "enemy_race": "human" if race != "human" else "elf", "weather": args[2] if args.size() > 2 else "W01", "army": 2}, true)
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
	if args.size() > 2: # a dark weather: one picture of the lamps on the giant
		p = b.sim.beast_at(0); from = Vector2(p.x, p.z) + (side + way * .6) * 46
		b.sim.put_player(from.x, 999, from.y); b.player.yaw = atan2(p.x - from.x, p.z - from.y); b.player.pitch = .36; await _wait(.6); await _shot(out, "night_" + race)
		print("BEAST %s lamps at %.2f" % [race, WorldView.firelight]); get_tree().quit(); return
	p = b.sim.beast_at(0); b.sim.put_player(p.x + side.x * 4.5, p.y, p.z + side.y * 4.5); await _wait(.1); await _shot(out, race + "_near")
	await _press(16, .6); var s: Dictionary = b.sim.player_state(1); var high: float = s.pos.y - b.sim.height(s.pos.x, s.pos.z)
	print("BEAST %s rides %.1f m high, at hand %d" % [race, high, s.at_hand]); if not s.reins or s.at_hand != 10 or high < 7: bad += 1; print("BEAST not at the reins")
	await _press(64, .2); b.bot.keys = 0; if b.sim.player_state(1).at_hand != 5: bad += 1; print("BEAST reins not let go")
	b.player.pitch = -.25; await _wait(1.5); await _shot(out, race + "_back")
	b.bot.walk = Vector2(0, -1); await _wait(1.2); b.bot.walk = Vector2.ZERO; b.player.pitch = -.1; await _shot(out, race + "_riders")
	# Up the ladder to the lookout, two pictures from there, and down again.
	var lib: UnitLibrary = b.libs[0]; var t: Array = lib.meta.units["%s-U11" % lib.letter].tower.map(func(v): return v * 15.0 / 7.0)
	if not await _seat_to(Vector2(t[0], t[1]), 1): bad += 1; print("BEAST no ladder")
	await _press(4, .1); b.bot.keys = 0; await _wait(1.4); s = b.sim.player_state(1); high = s.pos.y - b.sim.beast_at(0).y
	print("BEAST %s lookout %.1f m over the deck" % [race, high - lib.meta.units["%s-U11" % lib.letter].deck[1] * 15.0 / 7.0]); if s.perch < 1.0: bad += 1; print("BEAST not up")
	b.player.pitch = 0.0; await _wait(.8); await _shot(out, race + "_top")
	b.player.pitch = -.75; await _wait(.4); await _shot(out, race + "_down")
	# From the lookout E goes on to the next station: the reins, by way of a basket where there are baskets.
	for n in 3:
		var hand: int = b.sim.player_state(1).at_hand
		if hand == 5 or hand == 10: break
		if not hand in [9, 11]: bad += 1; print("BEAST no way down, at hand %d" % hand); break
		await _press(16, .1); b.bot.keys = 0; await _wait(1.4)
	s = b.sim.player_state(1); if s.perch > 0.0 or not s.reins: bad += 1; print("BEAST not down")
	await _press(64, .2); b.bot.keys = 0
	var bk: Array = lib.meta.units["%s-U11" % lib.letter].get("basket", []).map(func(v): return v * 15.0 / 7.0)
	if bk: bad += await _baskets(out, race, bk)
	await _seat_to(Vector2(0, t[1] + 4.0), 5)
	await _press(16, .5); s = b.sim.player_state(1); if s.at_hand == 5 or s.hp < 40: bad += 1; print("BEAST step off failed")
	b.player.pitch = 0.0
	for k in [3, 5, 6, 7, 8, 9]: b.player.hands.equip(k); await _wait(.35); await _shot(out, "%s_hand%d" % [race, k])
	print("BEAST ", race, " ok" if bad == 0 else " %d failed" % bad); get_tree().quit(bad)


## Down into both baskets from the deck's edge, pictures with enemies beside the legs, and up again.
func _baskets(out: String, race: String, k: Array) -> int:
	var bad := 0; var deck: Array = b.libs[0].meta.units["%s-U11" % b.libs[0].letter].deck.map(func(v): return v * 15.0 / 7.0)
	for side: int in [1, -1]: # the seat's +x is on his left
		for n in 40:
			var yaw := _beast_yaw(); var at: Vector3 = b.sim.beast_at(0); var d: Vector3 = b.sim.player_state(1).pos - at
			var x := Vector2(d.x, d.z).dot(Vector2(cos(yaw), -sin(yaw)))
			if x * side > deck[0] - .4: break
			b.player.yaw = yaw; b.bot.walk = Vector2(-side, 0); await _wait(.07)
		b.bot.walk = Vector2.ZERO; await _press(4, .1); b.bot.keys = 0; await _wait(1.4)
		var s: Dictionary = b.sim.player_state(1); var high: float = s.pos.y - b.sim.beast_at(0).y
		print("BEAST basket %d floor %.1f m" % [side, high]); if absf(high - k[2]) > .3: bad += 1; print("BEAST not in basket"); continue
		var yaw := _beast_yaw(); var fwd := Vector2(sin(yaw), cos(yaw)); var out_way := Vector2(cos(yaw), -sin(yaw)) * side
		var me := Vector2(s.pos.x, s.pos.z)
		# Enemies by the near legs: below, ahead, behind and under the belly.
		for p in [me - out_way * 4, me + fwd * 7, me - fwd * 7 - out_way * 2, me - out_way * 9]: b.sim.spawn(1, 0, 2, p, 1.2)
		await _wait(.15)
		for view in [["down", -out_way, -.75], ["fwd", fwd, -.3]]:
			b.player.yaw = atan2(view[1].x, view[1].y); b.player.pitch = view[2]; await _wait(.25); await _shot(out, "%s_basket%d_%s" % [race, side, view[0]])
		var eye := Camera3D.new(); add_child(eye); var by := me + out_way * 8 + fwd * 6
		eye.position = Vector3(by.x, s.pos.y + 3, by.y); eye.look_at(Vector3(me.x, s.pos.y + 1, me.y)); eye.current = true
		await _wait(.2); await _shot(out, "%s_basket%d_close" % [race, side]); eye.queue_free()
		await _press(4, .1); b.bot.keys = 0; await _wait(1.4)
		if b.sim.player_state(1).perch > 0.0 or b.sim.player_state(1).pos.y - b.sim.beast_at(0).y < k[2] + 5: bad += 1; print("BEAST not out of basket")
	var at: Vector3 = b.sim.beast_at(0); var yaw := _beast_yaw(); var from := Vector2(at.x, at.z) + Vector2(cos(yaw), -sin(yaw)) * 34 + Vector2(sin(yaw), cos(yaw)) * 24
	var back: Vector3 = b.sim.player_state(1).pos; var seen := b.player.yaw
	var cam := Camera3D.new(); add_child(cam); cam.position = Vector3(from.x, at.y + 9, from.y); cam.look_at(Vector3(at.x, at.y + 8, at.z)); cam.current = true
	await _wait(.3); await _shot(out, race + "_basket_outside"); cam.queue_free(); b.player.yaw = seen
	return bad


func _beast_yaw() -> float:
	var at: Vector3 = b.sim.beast_at(0); var bones: Node3D = null
	for k: Node3D in b.find_children("*", "Skeleton3D", true, false):
		if bones == null or k.global_position.distance_to(at) < bones.global_position.distance_to(at): bones = k
	var z := bones.global_basis.z; return atan2(z.x, z.z)


## Walks the rider to a place on his beast (metres to the side and ahead of its middle) until `hand` is offered.
func _seat_to(to: Vector2, hand: int) -> bool:
	for n in 60:
		var at: Vector3 = b.sim.beast_at(0); var bones: Node3D = null
		for k: Node3D in b.find_children("*", "Skeleton3D", true, false):
			if bones == null or k.global_position.distance_to(at) < bones.global_position.distance_to(at): bones = k
		var z := bones.global_basis.z; var ahead := Vector2(z.x, z.z).normalized(); var d: Vector3 = b.sim.player_state(1).pos - at
		var seat := Vector2(Vector2(d.x, d.z).dot(Vector2(ahead.y, -ahead.x)), Vector2(d.x, d.z).dot(ahead))
		if seat.distance_to(to) < .6 and b.sim.player_state(1).at_hand == hand: b.bot.walk = Vector2.ZERO; return true
		b.player.yaw = atan2(ahead.x, ahead.y); b.bot.walk = Vector2(seat.x - to.x, to.y - seat.y).limit_length(1.0); await _wait(.07)
	b.bot.walk = Vector2.ZERO; return false
