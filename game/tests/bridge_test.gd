extends Node
## Do bridges, walks and flying stairs meet the doorways they lead to? Compares the plans with the models, triangle by triangle. `-- bridges <race>`
## Bridges between the towers of the great buildings, which only the models know: from door to door, in their own measures.
const INNER := {
	"N-B18": [[[-8.85, 57, -17.62], [4.92, 57, -19.69]], [[16.54, 40, -12.49], [27.3, 40, -9.8]], [[-28.62, 38, -23.94], [-16.84, 38, -18.71]]],
	"N-B23": [[[-5.82, 52, 4.57], [-11.72, 52, 9.21]], [[5.82, 69.5, 4.57], [11.72, 69.5, 9.21]], [[5.82, 87, -4.57], [11.72, 87, -9.21]], [[-5.82, 104.5, -4.57], [-11.72, 104.5, -9.21]]],
	"N-B24": [[[-4.6, 46, 21], [4.6, 46, 21]]]}
var sim: BattleSim
var bad := {}
var _towers := [] # their winding stairs are the business of climb_test.gd

func run(args: Array) -> void:
	var race: String = args[0]; var k := ["human", "elf", "necropolis"].find(race)
	sim = BattleSim.new(); sim.setup_map("L03", 7, k, k); sim.set_races(k, k)
	var c := Castles.new(); add_child(c); c.build(sim, [race, race])
	sim.start(Vector2i(1, 0), PackedFloat32Array([1]), Vector2i(9999, 9999), 1e9); sim.enter(0, 0)
	for p: Dictionary in sim.castle_pieces():
		if p.id == "B07": _towers.append([p.pos, 8.5])
		if p.id == "B09": _towers.append([p.pos, 2.5])
	var w := sim.walks(); var n := 0
	for i in range(0, w.size(), 9):
		if w[i + 8] == 0: n += 1; _line(Vector3(w[i], w[i + 1], w[i + 2]), Vector3(w[i + 3], w[i + 4], w[i + 5]), "walk")
	for p: Dictionary in sim.castle_pieces():
		if p.castle != 0: continue
		var b := Basis(Vector3.UP, deg_to_rad(p.yaw))
		for l: Array in INNER.get(race.left(1).to_upper() + "-" + p.id, []):
			var a: Vector3 = p.pos + b * (Vector3(l[0][0], l[0][1], l[0][2]) * p.scale); var e: Vector3 = p.pos + b * (Vector3(l[1][0], l[1][1], l[1][2]) * p.scale)
			var d := (e - a).normalized(); n += 1; _line(a - d * .9, e + d * .9, p.id)
	for q: String in bad: print("  ", q, "  ", bad[q].size(), "x  from ", bad[q][0], " to ", bad[q][-1])
	print("BRIDGES ", race, " %d checked, %d wrong" % [n, bad.size()])
	get_tree().quit(bad.size())

## Along three lanes: is the floor where it should be, and nothing in the way at the height of the chest?
func _line(a: Vector3, b: Vector3, what: String) -> void:
	var l := a.distance_to(b)
	if l < .1: return
	var side := (b - a).cross(Vector3.UP).normalized()
	for lane: float in [-.35, 0.0, .35]:
		var last := Vector3.INF
		for i in int(l / .25) + 1:
			var p := a.lerp(b, minf(i * .25 / l, 1.0)) + side * lane
			if _towers.any(func(t: Array) -> bool: return Vector2(t[0].x - p.x, t[0].z - p.z).length() < t[1]): last = Vector3.INF; continue
			sim.put_player(p.x, p.y + 1.0, p.z)
			var y: float = sim.player_state(1).pos.y - p.y; var q := p + Vector3(0, 1.1, 0)
			var why := "floor" if absf(y) > .45 else "closed" if last != Vector3.INF and sim.strikes(last, q) <= 1.0 else ""
			last = q
			if why != "":
				var key := "%s %.0v-%.0v lane %.1f %s" % [what, a, b, lane, why]
				if not bad.has(key): bad[key] = []
				bad[key].append("%.2f (%+.1f) of %.1f" % [i * .25, y, l])
