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
	WATCH: [],
	RELIC: [["X-P08", Vector2.ZERO, 0, .8]]}
const EAVES := 47.35 # height of its lanterns
const TOP := 50.9 # where the roof of a watchtower ends, over its foot; see WildView
var sim: BattleSim
## Fire of each people, on the watchtowers it holds.
const FIRES := {"human": Color(1, .56, .18), "elf": Color(.52, .86, 1), "necropolis": Color(.30, 1, .46)}
var races := ["human", "human"]
var towers: Array = [] # as in WildView: place, turn and size of each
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
		pole.position = at; pole.scale = Vector3.ONE * 1.5
		if p.kind == WATCH: pole.position.y += TOP; pole.scale = Vector3.ONE * 2.6 # from its roof, to be seen from afar
		add_child(pole); own.pole = pole
		for m: MeshInstance3D in pole.find_children("*", "MeshInstance3D", true, false): m.material_override = cloth
		own.cloth = cloth
	else:
		var gem := MeshInstance3D.new(); var shape := PrismMesh.new(); shape.size = Vector3(.34, .5, .34) # two of them make a cut stone
		var m := StandardMaterial3D.new(); m.albedo_color = tone; m.emission_enabled = true; m.emission = tone; m.emission_energy_multiplier = 2.2; m.metallic = .3; m.roughness = .12
		gem.mesh = shape; gem.material_override = m; gem.position = at + Vector3(0, 1.75, 0)
		var low := gem.duplicate(); low.position = Vector3(0, -.5, 0); low.rotation.x = PI; gem.add_child(low); add_child(gem)
		own.gem = gem
	if p.kind == WATCH: own.fires = _fires(at); own.lamp = own.fires.lights[0]; own.ring = _ring(p, at, tone); return own
	var lamp := OmniLight3D.new(); lamp.light_color = tone; lamp.omni_range = 11.0; lamp.light_energy = 1.6; lamp.position = at + Vector3(0, 2.4, 0)
	lamp.distance_fade_enabled = true; lamp.distance_fade_begin = 90; lamp.distance_fade_length = 40; add_child(lamp); own.lamp = lamp
	own.ring = _ring(p, at, tone)
	return own

## The edge within which one must stand to take it.
func _ring(p: Dictionary, at: Vector3, tone: Color) -> StandardMaterial3D:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in 65:
		for r: float in [p.radius - .3, p.radius]:
			var x: float = at.x + cos(i * TAU / 64) * r; var z: float = at.z + sin(i * TAU / 64) * r
			var y := sim.height(x, z); if p.kind == RELIC and absf(y - at.y) > .7: y = at.y # not up the walls of a cave
			st.add_vertex(Vector3(x, y + .08, z))
	var ring := MeshInstance3D.new(); ring.mesh = st.commit(); ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; ring.visibility_range_end = 200
	var rm := StandardMaterial3D.new(); rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; rm.cull_mode = BaseMaterial3D.CULL_DISABLED; rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rm.albedo_color = Color(tone, .5); ring.material_override = rm; add_child(ring)
	return rm

## Four lanterns under the eaves of a watchtower and two torches at its ladder: cold until a side holds it, then they burn in the colour of its people.
func _fires(at: Vector3) -> Dictionary:
	var root := Node3D.new(); root.position = at; add_child(root)
	for t: PackedFloat32Array in towers: if Vector2(t[0] - at.x, t[2] - at.z).length() < 1.0: root.rotation.y = t[3] * PI / 2
	var iron := StandardMaterial3D.new(); iron.albedo_color = Color(.07, .065, .06); iron.roughness = 1.0
	var glass := StandardMaterial3D.new(); glass.roughness = .9
	var glow := StandardMaterial3D.new(); glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; glow.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; glow.disable_receive_shadows = true; glow.no_depth_test = false; glow.disable_fog = true
	var soft := GradientTexture2D.new(); soft.fill = GradientTexture2D.FILL_RADIAL; soft.fill_from = Vector2(.5, .5); soft.fill_to = Vector2(.5, 0); soft.gradient = Gradient.new(); soft.gradient.colors = [Color.WHITE, Color.BLACK]; glow.albedo_texture = soft
	var box := func(size: Vector3, pos: Vector3, m: Material, to: Node3D) -> void:
		var n := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = size; n.mesh = b; n.material_override = m; n.position = pos; n.visibility_range_end = 1600; to.add_child(n)
	var halos: Array[Node3D] = []; var flames: Array[Node3D] = []; var lights: Array[OmniLight3D] = []
	for k in 4:
		var l := Node3D.new(); l.position = Basis(Vector3.UP, k * PI / 2) * Vector3(3.15, EAVES, 3.15); l.rotation.y = k * PI / 2; l.scale = Vector3.ONE * .75; root.add_child(l)
		box.call(Vector3(.05, .55, .05), Vector3(0, .62, 0), iron, l); box.call(Vector3(.62, .10, .62), Vector3(0, .36, 0), iron, l); box.call(Vector3(.36, .10, .36), Vector3(0, .45, 0), iron, l); box.call(Vector3(.56, .08, .56), Vector3(0, -.38, 0), iron, l)
		box.call(Vector3(.40, .68, .40), Vector3.ZERO, glass, l)
		for x in [-1, 1]: for z in [-1, 1]: box.call(Vector3(.06, .70, .06), Vector3(x * .23, 0, z * .23), iron, l)
		var h := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(4.5, 4.5); h.mesh = q; h.material_override = glow; h.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; h.visibility_range_end = 1600; l.add_child(h); halos.append(h)
	var kit := WorldProps.new()
	for s in [-1, 1]:
		var g := MeshInstance3D.new(); g.mesh = kit.torch(); g.position = Vector3(1.9 * s, .55, 3.5); g.visibility_range_end = 300; root.add_child(g)
		var f := MeshInstance3D.new(); f.mesh = kit.flame(); f.position = Vector3(1.9 * s, 2.6, 3.5); f.visibility_range_end = 400; root.add_child(f); flames.append(f)
	for v: Array in [[Vector3(0, 46.8, 0), 15.0, 2.6], [Vector3(0, 3.4, 4.2), 16.0, 3.0]]: # on the platform, and at the ladder
		var o := OmniLight3D.new(); o.position = v[0]; o.omni_range = v[1]; o.light_energy = v[2]; o.light_specular = .2; o.omni_attenuation = 1.1
		o.distance_fade_enabled = true; o.distance_fade_begin = 110; o.distance_fade_length = 50; root.add_child(o); lights.append(o)
	var all := {root = root, glass = glass, glow = glow, halos = halos, flames = flames, lights = lights, owner = -2}
	_kindle(all, -1)
	return all

func _kindle(f: Dictionary, owner: int) -> void:
	if f.owner == owner: return
	f.owner = owner; var lit := owner >= 0; var c: Color = FIRES.get(races[owner], FIRES.human) if lit else Color.BLACK
	f.glass.albedo_color = c * .8 if lit else Color(.10, .10, .11); f.glass.emission_enabled = lit; f.glass.emission = c; f.glass.emission_energy_multiplier = 1.7
	f.glow.albedo_color = Color(c * .55, 1.0)
	for n: Node3D in f.halos + f.flames + f.lights: n.visible = lit
	for o: OmniLight3D in f.lights: o.light_color = c
	for n: MeshInstance3D in f.flames: n.set_instance_shader_parameter("tint", Vector4(c.r, c.g, c.b, 0.0 if owner < 0 or races[owner] == "human" else 1.0))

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
		if sites[i].gone and _all[i].cloth: # its tower has fallen
			if _all[i].pole.visible: _all[i].pole.visible = false; _all[i].fires.root.visible = false; _all[i].ring.albedo_color.a = 0.0
			continue
		var p: Dictionary = sites[i]; var a := _all[i]
		if a.has("fires"): _kindle(a.fires, p.owner)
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
