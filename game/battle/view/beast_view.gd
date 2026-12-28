class_name BeastView extends Node3D
## Draws the beasts with real bones. Their feet stand on the ground and step when the body leaves them behind; back, head, trunk and tail follow.
## What a beast does comes from the simulation: `sim.beasts`, ten numbers each. The bones are described by `rig` in the meta.json of each people and moved by native/src/beast_bones.rs.
enum { IDLE, WALK, ATTACK, HIT = 6, DOWN = 11, DEATH = 12 } # states of sim/mod.rs
const GREAT := 15.0 / 7.0 # as in sim/mod.rs: the models are seven men tall, on the field they are fifteen
const FAR := 220.0 # beyond this only every fourth picture moves them
# The lamps of each giant: the bone they ride on, place in the model (metres, at a seventh of the field's), whether it is a flame.
const LAMPS := {
	"H": {colour = Color(1, .62, .28), at = [["body", Vector3(.42, 1.68, -.65), false], ["body", Vector3(-.42, 1.68, -.65), false], ["body", Vector3(0, 1.74, -.40), false]]},
	"E": {colour = Color(1, .74, .30), at = [["head", Vector3(.53, 1.57, 1.0), true], ["head", Vector3(-.53, 1.57, 1.0), true], ["body", Vector3(-.54, 1.49, -.15), true], ["body", Vector3(.46, 1.55, -.68), true]]},
	"N": {colour = Color(.36, 1, .42), at = [["belly", Vector3(.49, 1.51, -.34), true], ["belly", Vector3(-.49, 1.51, -.83), true], ["belly", Vector3(0, 1.58, -.82), false]]},
}
const LAMP_LAYER := 1 << 10 # a render layer that only the giants have: their lamps light them, not the ground, grass or men
const LAMP_RANGE := 11.0
const LAMP_NEAR := 100.0 # further off the glow of windows and lanterns is enough
const LAMPS_MOST := 12
const LAMPS_POWER := 9.0 # in a dark night; the hides are nearly black
const TEAMS := [Color(.064, .116, .250), Color(.250, .050, .042)]
var _all := {} # number of the unit -> Beast
var _spare: Array[Beast] = [null, null] # one of each team, made before the battle: loading a model stops the picture
var _frame := 0

func warm(sim: BattleSim, libs: Array[UnitLibrary]) -> void:
	for team in 2: _spare[team] = _make(sim, libs, team); _spare[team].root.visible = false

func _make(sim: BattleSim, libs: Array[UnitLibrary], team: int) -> Beast:
	var b := Beast.new(); b.start(libs[team], team, sim, GREAT); add_child(b.root)
	return b

func draw(sim: BattleSim, libs: Array[UnitLibrary], cam: Camera3D, f: float) -> void:
	var d := sim.beasts_near(f); var dt := minf(get_process_delta_time(), .1); _frame += 1
	for b: Beast in _all.values(): b.seen = false
	var made := 0 # new models in this picture: one, so that they do not add up
	var lamps := LAMPS_MOST
	for i in range(0, d.size(), 10):
		var id := int(d[i]); var team := int(d[i + 1])
		if not _all.has(id) or _all[id].team != team:
			if not _spare[team]:
				if made > 0: continue
				made += 1
			if _all.has(id): _all[id].root.queue_free()
			var fresh: Beast = _spare[team] if _spare[team] else _make(sim, libs, team)
			_spare[team] = null; fresh.root.visible = true; _all[id] = fresh
		var b: Beast = _all[id]; b.seen = true; b.wait += dt
		var at := Vector3(d[i + 2], d[i + 3], d[i + 4])
		var far := at.distance_to(cam.global_position); var hidden := far > 50.0 and not cam.is_position_in_frustum(at + Vector3(0, 12, 0)) and (at - cam.global_position).normalized().dot(-cam.global_basis.z) < .3
		if (_frame + id) % (8 if hidden else 4 if far > FAR else 2 if far > 110.0 else 1): b.root.position = at; continue
		b.live(at, d[i + 5], int(d[i + 6]), d[i + 7], Vector3(d[i + 8], 0, d[i + 9]), b.wait); b.wait = 0.0
		var lit := far < LAMP_NEAR and not hidden and int(d[i + 6]) < DEATH and lamps >= b.lamps.size()
		if lit: lamps -= b.lamps.size()
		b.light(clampf((WorldView.firelight - .2) / 1.5, 0.0, 1.0) if lit else 0.0)
	for id: int in _all.keys():
		if not _all[id].seen: _all[id].root.queue_free(); _all.erase(id)

## One beast: its model, its look, and the bones that BeastBones (native/src/beast_bones.rs) moves.
class Beast:
	var root: Node3D; var sim: BattleSim
	var team := 0; var seen := true; var wait := 0.0
	var _moves := BeastBones.new(); var _rig: Dictionary; var _ready := false
	var lamps: Array[OmniLight3D] = []; var _at: Array = [] # per lamp: number of its bone, place, flame

	func start(lib: UnitLibrary, side: int, s: BattleSim, size := 1.0) -> void:
		sim = s; _moves.size = size; team = side; _rig = lib.meta.units[lib.letter + "-U11"].rig
		root = (load("%s%s-U11-rig.glb" % [lib.dir, lib.letter]) as PackedScene).instantiate()
		var m := look(lib); m.set_shader_parameter("team", TEAMS[team])
		for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false): n.material_override = m; n.extra_cull_margin = 16.0; n.layers |= LAMP_LAYER
		var bones: Skeleton3D = root.find_children("*", "Skeleton3D", true, false)[0]
		for q: Array in LAMPS[lib.letter].at:
			var l := OmniLight3D.new(); l.light_color = LAMPS[lib.letter].colour; l.omni_range = LAMP_RANGE; l.omni_attenuation = 1.0; l.light_specular = .2
			l.light_cull_mask = LAMP_LAYER; l.shadow_enabled = false; l.top_level = true; l.visible = false
			root.add_child(l); lamps.append(l); _at.append([bones.find_bone(q[0]), q[1] * 7.0, q[2]])

	## The lamps swing with their bones; `k` is how dark it is, 0 puts them out. Flames flicker.
	func light(k: float) -> void:
		var t := Time.get_ticks_msec() * .001
		for i in lamps.size():
			lamps[i].visible = k > .01
			if k <= .01: continue
			lamps[i].global_position = root.global_transform * _moves.carried(_at[i][0], _at[i][1])
			lamps[i].light_energy = k * LAMPS_POWER * (1.0 + (.14 * sin(t * 11.0 + i * 1.7) * sin(t * 6.3 + i * 4.1) + .05 * sin(t * 23.0 + i) if _at[i][2] else 0.0))

	## Seen from close by: skin in full size, folds and fur, shine.
	static func look(lib: UnitLibrary) -> ShaderMaterial:
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/beast.gdshader")
		m.set_shader_parameter("atlas", load(lib.dir + "atlas.png")); m.set_shader_parameter("beasts", load(lib.dir + "beasts.png"))
		m.set_shader_parameter("near", true); m.set_shader_parameter("skin", load(lib.dir + "beast_skin.png")); m.set_shader_parameter("bumps", load(lib.dir + "beast_bumps.png"))
		m.set_shader_parameter("gloss", .55 if lib.letter == "N" else .12)
		if lib.meta.units.get(lib.letter + "-U11", {}).get("kit", false): # dressed from the kit: its cells are on kit.png
			m.set_shader_parameter("beasts", load(lib.dir + "kit.png")); m.set_shader_parameter("near", false)
		if lib.meta.units[lib.letter + "-U11"].get("kit", false): # built from the kit: its people's picture, with how each cell shines
			m.set_shader_parameter("beasts", load(lib.dir + "kit.png")); m.set_shader_parameter("near", false); lib._dress(m)
		var maps := "%s%s-U11-maps.png" % [lib.dir, lib.letter]
		if ResourceLoader.exists(maps): m.set_shader_parameter("mapped", true); m.set_shader_parameter("maps", load(maps))
		return m

	func live(at: Vector3, yaw: float, state: int, t: float, vel: Vector3, dt: float) -> void:
		if not _ready: # the skeleton is known to the renderer once it stands in the tree
			_ready = true; var all: Array[MeshInstance3D] = []; all.assign(root.find_children("*", "MeshInstance3D", true, false))
			_moves.setup(root, root.find_children("*", "Skeleton3D", true, false)[0], all, _rig, randf())
		_moves.live(sim, at, yaw, state, t, vel, dt)
