class_name Forest
## The plants and ruins of a forest map, where native/src/land/world/forest.rs has set them.
const PLANTS := ["X-P01", "X-P02", "X-P03", "X-P04", "X-P06", "X-P09"]
## By kind of ruin: model, state, how deep it has sunk into the ground.
const MODELS := [["H-B10", "intact", 1.2], ["H-B01", "rubble", .3], ["H-D07", "intact", .35], ["H-D09", "intact", .1], ["H-B15", "rubble", .2], ["H-D19", "intact", .5]]
const OLD_STONE := Color(.20, .22, .17) # in place of a team's colour
const MOSSY := Color(.52, .58, .45) # the tint that dims their stone

## Stands the trees, bushes and ferns, as `view._plants` does for other lands: fills `put` with asset -> [Transform3D].
static func plant(view: WorldView, sim: BattleSim, put: Dictionary) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	var all: PackedFloat32Array = view.wild.trees
	for i in range(0, all.size(), 4):
		var p := Vector2(all[i], all[i + 1]); var size := all[i + 2]; var kind := int(all[i + 3]); var id: String = PLANTS[kind]
		var yaw := rng.randf() * TAU
		if view._masked(p, 0) > 0: continue # a road or a site
		var t := Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(size, size, size)), Vector3(p.x, sim.height(p.x, p.y) - .1, p.y))
		if not put.has(id): put[id] = []
		put[id].append(t)
		if kind < 4:
			sim.add_obstacle(p.x, p.y, view.TREES[kind][5] * size)
			view._stamp(p, 6.5, 1, .8); view._stamp(p, 2.6 * size, 3, .95)
		if kind < 5: view._cover(id, t)

static func ruins(view: WorldView, sim: BattleSim) -> void:
	var all: PackedFloat32Array = view.wild.ruins
	if all.is_empty(): return
	var stones := CastleView.new(); stones.team = OLD_STONE; view.add_child(stones)
	var mossy := CastleView.material("H").duplicate() as ShaderMaterial; mossy.set_shader_parameter("tint", MOSSY)
	for i in range(0, all.size(), 4):
		var m: Array = MODELS[int(all[i + 3])]
		var k := stones.add_piece(m[0], Vector3(all[i], sim.height(all[i], all[i + 1]) - m[2], all[i + 1]), rad_to_deg(all[i + 2]))
		if stones.has_state(k, m[1]): stones.set_state(k, m[1])
		for mesh: MeshInstance3D in stones.pieces[k].node.find_children("*", "MeshInstance3D", true, false): mesh.material_override = mossy
		view._stamp(Vector2(all[i], all[i + 1]), 5.0, 2, .7) # trodden, mossy ground
