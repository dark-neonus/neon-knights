extends Node
## Walks from the door to the highest balcony of each great building, as a player would. `-- climb <race>`
var sim: BattleSim
var _piece: Dictionary
var _where := ""

func run(args: Array) -> void:
	var race: String = args[0]; var bad := 0
	for map: String in ["L03", "L04"]:
		var k := ["human", "elf", "necropolis"].find(race)
		sim = BattleSim.new(); sim.setup_map(map, 7, k, k); sim.set_races(k, k)
		var c := Castles.new(); add_child(c); c.build(sim, [race, race])
		sim.start(Vector2i(1, 0), PackedFloat32Array([1]), Vector2i(9999, 9999), 1e9); sim.enter(0, 0)
		for p: Dictionary in sim.castle_pieces():
			if p.id != "B18" and not (p.id == "B20" and race == "elf"): continue
			_piece = p
			for way: Array in _ways(race, p.id):
				if not _go(way.slice(1)): bad += 1; print("  %s %s %s: stuck %s" % [map, race, way[0], _where])
				else: print("  %s %s %s: at the top, %.0f m over its foot" % [map, race, way[0], sim.player_state(1).pos.y - p.pos.y])
		c.free()
	print("CLIMB ", race, " ok" if bad == 0 else " %d failed" % bad)
	get_tree().quit(bad)

static func polar(r: float, y: float, deg: float, c := Vector2.ZERO) -> Vector3: return Vector3(r * sin(deg_to_rad(deg)) + c.x, y, r * cos(deg_to_rad(deg)) + c.y)

## Same numbers as `winding` in assets_src/buildings/rooms.py. Returns the way and where it ends.
static func winding(c: Vector2, r1: float, y0: float, y1: float, a0: float) -> Array:
	var n := ceili((y1 - y0) / .29); var da := rad_to_deg(.46 / ((.3 + r1) / 2 + .15)); var out := [polar(r1 * .65, y0, a0 - 22, c)]
	for i in n: out.append(polar(r1 * .65, y0 + (y1 - y0) * (i + 1) / n, a0 + da * (i + .6), c))
	return out + [a0 + da * n]

## Same as `way_up` in cities.py.
static func trunk(r: float, y: float, a: float, stops: Array, w: float) -> Array:
	var out := [polar(r + w * .55, y, a - 8)]
	for s: Array in stops:
		var n := int(s[0] / .34); var da := rad_to_deg(.62 / r)
		for i in n: out.append(polar(r + w * .55, y + (i + 1.0) * s[0] / n, a + da * i))
		var half := rad_to_deg((s[1] + 1.6) / (r + s[1])); y += s[0]; a += da * n + half - 1
		for k in 9: out.append(polar(r + w * .45, y, a + half * (k / 4.0 - 1) * .95))
		a += half - 1
	return out + [y, a]

func _ways(race: String, id: String) -> Array:
	if race == "necropolis":
		var t := winding(Vector2(-13, -17), 2.5, 31.3, 64, 200); var e: float = t.pop_back(); var d := ceilf((e + 20) / 90) * 90; var c := Vector2(-13, -17)
		return [["Vampire's castle", Vector3(0, .3, -1), Vector3(0, .3, -7), Vector3(9.9, .3, -7.7), Vector3(9.9, 8.2, -19.8), Vector3(18.4, 8.2, -19.8), Vector3(18.4, 8.2, -21.7), Vector3(5, 17.2, -21.7), Vector3(4.6, 17.2, -18.5), Vector3(8, 17.2, -18), Vector3(9.6, 17.2, -11.5), Vector3(-2, 24.2, -11.5), Vector3(-2.4, 24.2, -20.6), Vector3(-14.4, 31.3, -20.6)] + t + [polar(1.6, 64, e + 15, c), polar(1.8, 64, d, c), polar(5.6, 64, d, c), polar(5.6, 64, d + 45, c)]]
	if race == "human":
		var c := Vector2(0, -2.8); var t := winding(c, 2.6, 1.2, 33, 180); var e: float = t.pop_back(); var d := ceilf((e + 20) / 90) * 90
		var f := Vector2(8.9, 10); var q := winding(f, 2.05, 1.2, 24, 230); var g: float = q.pop_back()
		return [["Cathedral", Vector3(0, 1.2, 14), Vector3(0, 1.2, 8), Vector3(0, 1.2, 1), polar(3.6, 1.2, 60, c), polar(3.6, 1.2, 110, c)] + t + [polar(1.7, 33, e + 15, c), polar(1.8, 33, d, c), polar(5.6, 33, d, c)],
			["Front tower", Vector3(7.4, 1.2, 2), Vector3(8.9, 1.2, 6), Vector3(8.9, 1.2, 8.3)] + q + [polar(1.4, 24, g + 20, f), polar(1.3, 24, ceilf((g + 10) / 360) * 360 if fposmod(g, 360) > 150 else g + 40, f)]]
	if id == "B20":
		var t := trunk(4.4, 20, 25, [[8, 1.9], [7, 1.7], [7, 1.6]], 1.8); t.resize(t.size() - 2); return [["Giant tree"] + t]
	var t := trunk(10, 30, 100, [[11, 3.0], [11, 2.6], [12, 2.8], [11, 2.4]], 2.2); var a: float = t.pop_back(); var y: float = t.pop_back(); var n := int(9 / .34)
	for i in n: t.append(polar(11.2, y + (i + 1.0) * 9 / n, a + rad_to_deg(.62 / 10) * i))
	a += rad_to_deg(.62 / 10) * n
	return [["Great tree"] + t + [polar(11.4, y + 9, a + 15), polar(11.4, y + 9, a + 60), polar(11.4, y + 9, a + 110), polar(11.4, y + 9, a + 160)]]

func _world(v: Vector3) -> Vector3: return _piece.pos + Basis(Vector3.UP, deg_to_rad(_piece.yaw)) * (v * _piece.scale)

func _go(way: Array) -> bool:
	var s := _world(way[0]); sim.put_player(s.x, s.y + 1.2, s.z)
	for i in range(1, way.size()):
		var to := _world(way[i]); var ok := false
		for t in 30 * 8:
			var p: Vector3 = sim.player_state(1).pos; var d := Vector2(to.x - p.x, to.z - p.z)
			if d.length() < .5: ok = absf(p.y - to.y) < .9; break
			sim.player_input(d.normalized() * .8, 0, 0, 0, 0); sim.step()
		if not ok:
			var p: Vector3 = _piece.pos; var at: Vector3 = Basis(Vector3.UP, -deg_to_rad(_piece.yaw)) * (sim.player_state(1).pos - p) / _piece.scale
			_where = "at %.2v on the way to point %d %.2v" % [at, i, way[i]]
			return false
	return true
