class_name SitesView extends Node3D
## The places worth a small party (sim/places.rs) as they stand in the land: a camp, a shrine, a watchtower with a banner, a relic.
enum { CAMP, SHRINE, WATCH, RELIC }
const TEAMS := [Color(.16, .36, .95), Color(.85, .10, .08), Color(.62, .60, .55)]
const GIFTS := [Color(1, .22, .16), Color(.25, .5, 1), Color(.35, 1, .5), Color(1, .6, .15), Color(.8, .45, 1)] # health, mana, speed, damage, piercing arrows
const LIGHT := [Color(1, .58, .25), Color(.55, .95, .85), Color(1, .7, .35), Color.WHITE]
# id, place beside the middle, turn in degrees, size
const STANDS := {
	CAMP: [["H-B14", Vector2(-3.2, -3.6), 30, .85], ["X-P13", Vector2(3.4, -2.6), -40, 1.1], ["H-D18", Vector2(3.6, 1.8), 20, .9]],
	SHRINE: [["E-D22", Vector2(0, -2.2), 0, 1.15], ["N-B29", Vector2(-3.4, .6), 60, .7], ["N-B29", Vector2(3.4, .6), -60, .7]],
	WATCH: [["E-D04", Vector2(-3.4, 0), 0, 1.0], ["E-D04", Vector2(3.4, 0), 180, 1.0]],
	RELIC: [["X-P08", Vector2.ZERO, 0, .8]]}
var sim: BattleSim
var _all: Array[Dictionary] = [] # cloth, ring, light, gem
var tents: Array[Node3D] = [] # the goods of the small camps, which blows can break

func build(s: BattleSim) -> void:
	sim = s
	for p: Dictionary in sim.sites(): _all.append(_place(p))

func _place(p: Dictionary) -> Dictionary:
	var own := {"cloth": null, "gem": null, "seen": -2.0}
	var at: Vector3 = p.pos; var tone: Color = GIFTS[p.boon] if p.kind == RELIC else LIGHT[p.kind]
	for s: Array in STANDS[p.kind]:
		var q := Vector3(at.x + s[1].x, 0, at.z + s[1].y); q.y = sim.height(q.x, q.z) - .05
		var n := _model(s[0]); n.position = q; n.rotation_degrees.y = s[2]; n.scale = Vector3.ONE * s[3]; add_child(n)
		if p.kind == CAMP: tents.append(n)
	if p.kind != RELIC:
		var cloth := ShaderMaterial.new(); cloth.shader = Shader.new(); cloth.shader.code = Army.FLAG
		cloth.set_shader_parameter("atlas", load("res://assets/human/units/atlas.png"))
		var pole: Node3D = (load("res://assets/shared/units/X-P00.glb") as PackedScene).instantiate()
		pole.position = at; pole.scale = Vector3.ONE * 1.5; add_child(pole)
		for m: MeshInstance3D in pole.find_children("*", "MeshInstance3D", true, false): m.material_override = cloth
		own.cloth = cloth
	else:
		var gem := MeshInstance3D.new(); var shape := PrismMesh.new(); shape.size = Vector3(.34, .5, .34) # two of them make a cut stone
		var m := StandardMaterial3D.new(); m.albedo_color = tone; m.emission_enabled = true; m.emission = tone; m.emission_energy_multiplier = 2.2; m.metallic = .3; m.roughness = .12
		gem.mesh = shape; gem.material_override = m; gem.position = at + Vector3(0, 1.75, 0)
		var low := gem.duplicate(); low.position = Vector3(0, -.5, 0); low.rotation.x = PI; gem.add_child(low); add_child(gem)
		own.gem = gem
	var lamp := OmniLight3D.new(); lamp.light_color = tone; lamp.omni_range = 11.0; lamp.light_energy = 1.6; lamp.position = at + Vector3(0, 2.4, 0)
	lamp.distance_fade_enabled = true; lamp.distance_fade_begin = 90; lamp.distance_fade_length = 40; add_child(lamp); own.lamp = lamp
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in 65:
		for r: float in [p.radius - .3, p.radius]:
			var x: float = at.x + cos(i * TAU / 64) * r; var z: float = at.z + sin(i * TAU / 64) * r
			var y := sim.height(x, z); if p.kind == RELIC and absf(y - at.y) > .7: y = at.y # not up the walls of a cave
			st.add_vertex(Vector3(x, y + .08, z))
	var ring := MeshInstance3D.new(); ring.mesh = st.commit(); ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; ring.visibility_range_end = 200
	var rm := StandardMaterial3D.new(); rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; rm.cull_mode = BaseMaterial3D.CULL_DISABLED; rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rm.albedo_color = Color(tone, .5); ring.material_override = rm; add_child(ring); own.ring = rm
	return own

func _model(id: String) -> Node3D:
	var n: Node3D = (load(Assets.model(id)) as PackedScene).instantiate()
	var built := id[2] in ["B", "D"]
	for c in n.get_children():
		if built and c.name != "intact": n.remove_child(c); c.free() # no rubble
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		m.visibility_range_end = 450
		if built: m.material_override = CastleView.material(id.left(1)); m.set_instance_shader_parameter("team", 0)
	return n

## Ten times a second.
func update(sites: Array) -> void:
	for i in _all.size():
		var p: Dictionary = sites[i]; var a := _all[i]
		if is_equal_approx(a.seen, p.progress) and p.kind != RELIC: continue
		a.seen = p.progress
		if a.cloth:
			var c: Color = TEAMS[2].lerp(TEAMS[0] if p.progress > 0 else TEAMS[1], absf(p.progress))
			a.cloth.set_shader_parameter("team", c); a.ring.albedo_color = Color(c, .55)
		elif p.owner == 0: a.gem.visible = false; a.lamp.visible = false; a.ring.albedo_color.a = 0.0
		else: a.gem.scale = Vector3.ONE * (1.0 + .8 * p.progress)

func _process(dt: float) -> void:
	for a in _all:
		if a.gem: a.gem.rotation.y += dt * 1.3
