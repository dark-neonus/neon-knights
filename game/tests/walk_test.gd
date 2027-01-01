extends Node
## Lets a man stumble about every map, on the ground, on walls and roofs. He may not end under the land, in a wall or in a trap. `-- walk [map] [race]`
const RACES := ["human", "elf", "necropolis"]

func run(args: Array) -> void:
	var bad := 0
	for map: String in ["L01", "L02", "L03", "L03D", "L04", "L10"]:
		if args.size() > 0 and args[0] != map: continue
		for r: String in RACES if map.length() > 3 or map >= "L03" else ["human"]:
			if args.size() > 1 and args[1] != r: continue
			bad += _map(map, r)
	print("WALK ", "ok" if bad == 0 else "%d traps" % bad)
	get_tree().quit(int(bad > 0))

func _map(map: String, race: String) -> int:
	seed(5)
	var sim := BattleSim.new(); var k := RACES.find(race)
	sim.setup_map(map, 7, k, k); sim.set_races(k, k)
	var c := Castles.new(); add_child(c)
	if sim.castles().size(): c.build(sim, [race, race])
	sim.start(Vector2i(1, 0), PackedFloat32Array([1]), Vector2i(9999, 9999), 1e9)
	var spots: Array = []
	for q: Dictionary in sim.castles(): spots.append([q.centre, q.half + 12.0])
	if spots.is_empty(): var h := sim.map_size() / 2; spots.append([Vector3(h, 0, h), h - 8])
	var traps := 0; var high := 0.0; var ms := Time.get_ticks_msec(); var far := 0.0
	for e in 300:
		if not sim.player_state(1).get("alive", false): sim.enter(0, 0)
		var s: Array = spots[e % spots.size()]; var at: Vector3 = s[0]
		at += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * s[1]
		sim.put_player(at.x, at.y + [0.0, 7.0, 20.0, 45.0].pick_random(), at.z)
		var from: Vector3 = sim.player_state(1).pos
		if not sim.sky(from): continue # not into a closed house
		var yaw := randf() * TAU; var still := 0; var last := from; var start := from
		for t in 450:
			if t % 40 == 0: yaw = randf() * TAU
			sim.player_input(Vector2(sin(yaw), cos(yaw)), yaw, 0, 1 | (4 if randf() < .03 else 0), 0)
			sim.step()
			var st := sim.player_state(1)
			if not st.get("alive", false): break
			var p: Vector3 = st.pos; high = maxf(high, p.y - s[0].y)
			if p.y < sim.height(p.x, p.z) - .05 or not p.is_finite(): traps += 1; print("  %s %s under the land at %s" % [map, race, p]); break
			if t % 40 == 39:
				still = still + 1 if p.distance_to(last) < .5 else 0
				last = p; far = maxf(far, p.distance_to(start))
				if still >= 6: # really no way out, in any direction?
					var out := false
					for d in 16:
						for i in 25:
							var a := TAU * d / 16; sim.player_input(Vector2(sin(a), cos(a)), a, 0, 1 | (4 if i % 8 == 0 else 0), 0); sim.step()
						var q: Vector3 = sim.player_state(1).get("pos", p + Vector3.ONE * 9)
						if q.distance_to(p) > 1.2: out = true; break
					if not out: traps += 1; print("  %s %s trapped at %s, %s from the middle" % [map, race, p, p - s[0]]); break
					still = 0
	print("%s %s: %d traps, highest %.0f m, %d ms" % [map, race, traps, high, Time.get_ticks_msec() - ms])
	c.free()
	return traps
