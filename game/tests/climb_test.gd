extends Node
## Walks from the door to the highest platform of one tower of each kind and size and of each great building, as a player would.
## The ways come from the builder of the models (`ways` in buildings.json). `-- climb <race>`
var sim: BattleSim
var _piece: Dictionary
var _where := ""
var _slow := 0 # longest step, microseconds

func run(args: Array) -> void:
	var race: String = args[0]; var bad := 0
	var done := {}
	for map: String in ["L03", "L04"]:
		var k := ["human", "elf", "necropolis"].find(race)
		sim = BattleSim.new(); sim.setup_map(map, 7, k, k); sim.set_races(k, k)
		var c := Castles.new(); add_child(c); c.build(sim, [race, race])
		sim.start(Vector2i(1, 0), PackedFloat32Array([1]), Vector2i(9999, 9999), 1e9); sim.enter(0, 0)
		for p: Dictionary in sim.castle_pieces():
			_piece = p
			var kind := "%s %s" % [p.id, p.scale]
			if done.has(kind): continue
			done[kind] = true
			for way: Array in _ways(race, p.id):
				_slow = 0
				if not _go(way.slice(1)): bad += 1; print("  %s %s %s %s: stuck %s" % [map, p.id, p.scale.snappedf(.01), way[0], _where])
				else: print("  %s %s %s %s: at the top, %.0f m over its foot, longest step %d us" % [map, p.id, p.scale.snappedf(.01), way[0], sim.player_state(1).pos.y - p.pos.y, _slow])
		c.free()
	print("CLIMB ", race, " ok" if bad == 0 else " %d failed" % bad)
	get_tree().quit(bad)

func _ways(race: String, id: String) -> Array:
	var about: Dictionary = CastleView.meta().get(race.left(1).to_upper() + "-" + id, {}); var out := []
	for name: String in about.get("ways", {}):
		out.append([name] + about.ways[name].map(func(p: Array) -> Vector3: return Vector3(p[0], p[1], p[2])))
	return out

func _world(v: Vector3) -> Vector3: return _piece.pos + Basis(Vector3.UP, deg_to_rad(_piece.yaw)) * (v * _piece.scale)

func _go(way: Array) -> bool:
	var s := _world(way[0]); sim.put_player(s.x, s.y + 1.2, s.z)
	for i in range(1, way.size()):
		var to := _world(way[i]); var ok := false
		for t in 30 * 8:
			var p: Vector3 = sim.player_state(1).pos; var d := Vector2(to.x - p.x, to.z - p.z)
			if d.length() < .5: ok = absf(p.y - to.y) < .9; break
			sim.player_input(d.normalized() * .8, 0, 0, 0, 0); var at := Time.get_ticks_usec(); sim.step(); _took(Time.get_ticks_usec() - at)
		if not ok:
			var p: Vector3 = _piece.pos; var at: Vector3 = Basis(Vector3.UP, -deg_to_rad(_piece.yaw)) * (sim.player_state(1).pos - p) / _piece.scale
			_where = "at %.2v on the way to point %d %.2v" % [at, i, way[i]]
			return false
	return true

func _took(t: int) -> void:
	_slow = maxi(_slow, t)
	if t > 30000: print("  one step of %d ms at %.1v" % [t / 1000, sim.player_state(1).pos - (_piece.pos as Vector3)])
