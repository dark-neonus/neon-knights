extends Node3D
## Torches by night (sim/torches.rs): the burning brand in the left hand of those near the eye and those stuck into the ground.
## The nearest few get a real light from the pool of the fires, the rest a glow on the ground. Also the banners of the last stands.
const MOST := 240 # drawn at once
const LAMP_RANGE := 21.0 # metres its light reaches
const LAMP_ENERGY := 2.4
const LAMP_FALL := .7 # attenuation: low, so that the light is wide and soft, not a hot spot
const PLACED := .7
const WARM := Color(1.0, .55, .2)
## Every people burns its own fire: light, and the flame from its rim to its heart. Humans keep the common fire.
const FIRES := {"elf": [Color(.42, .74, 1.), Vector3(.03, .16, .55), Vector3(.12, .52, .95), Vector3(.72, .95, 1.)],
	"necropolis": [Color(.36, 1., .46), Vector3(.01, .32, .06), Vector3(.12, .85, .28), Vector3(.74, 1., .60)]}
var races: Array = ["human", "human"]
var _kit: RefCounted
var _brands := MultiMesh.new()
var _flames: Array[MultiMesh] = [MultiMesh.new(), MultiMesh.new()] # of both sides
var _cards := MultiMesh.new()
var _banners := {} # team -> node

func _ready() -> void:
	_kit = load("res://world/world_props.gd").new()
	_add(_brands, _kit.torch())
	for team in 2:
		var tongue: ArrayMesh = _kit.flame()
		if FIRES.has(races[team]):
			var c: Array = FIRES[races[team]]; var fire: ShaderMaterial = tongue.surface_get_material(0)
			for k in 3: fire.set_shader_parameter(["deep", "middle", "hot"][k], c[k + 1])
		_add(_flames[team], tongue)
	var q := QuadMesh.new(); q.size = Vector2.ONE * 2; q.orientation = PlaneMesh.FACE_Y
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = load("res://battle/view/fx/fire_lights.gd").GLOW; q.material = m
	_cards.use_colors = true; _add(_cards, q)

func _add(mm: MultiMesh, mesh: Mesh) -> void:
	mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = MOST; mm.visible_instance_count = 0
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)

## `fire`: the pool of lights, told anew in every frame.
func draw(sim: BattleSim, fire: Node, eye: Vector3, f: float) -> void:
	var lamps := sim.draw_torches([_brands, _flames[0], _flames[1], _cards] as Array[MultiMesh], eye, f, Time.get_ticks_msec() * .001, _hue(0), _hue(1))
	for i in range(0, lamps.size(), 5):
		fire.add(Vector3(lamps[i], lamps[i + 1] + .8, lamps[i + 2]), _hue(int(lamps[i + 4])), LAMP_ENERGY * lamps[i + 3], LAMP_RANGE, LAMP_FALL)

func _hue(team: int) -> Color: return FIRES[races[team]][0] if FIRES.has(races[team]) else WARM

## The banners of the last stands; returns the teams whose banner has just been planted.
func stands(sim: BattleSim) -> Array:
	var d := sim.banners(); var on := {}; var fresh: Array = []
	for i in range(0, d.size(), 5):
		var team := int(d[i]); on[team] = true
		if _banners.has(team): continue
		var b := Node3D.new(); b.position = Vector3(d[i + 1], d[i + 2], d[i + 3]); add_child(b); _banners[team] = b; fresh.append(team)
		var pole := MeshInstance3D.new(); pole.mesh = _kit.banner(team); b.add_child(pole)
		for x: float in [-1.6, 1.6]:
			for k in 2:
				var m := MeshInstance3D.new(); m.mesh = _kit.flame() if k else _kit.torch(); m.position = Vector3(x, 2.05 * k * PLACED, 0); m.scale = Vector3.ONE * PLACED; b.add_child(m)
		var l := OmniLight3D.new(); l.position = Vector3(0, 3.5, 1.0); l.omni_range = 36.; l.omni_attenuation = LAMP_FALL; l.light_color = WARM; l.light_energy = 1.3; l.shadow_enabled = false; l.distance_fade_enabled = true; l.distance_fade_begin = 90.; b.add_child(l)
	for team: int in _banners.keys():
		if not on.has(team): (_banners[team] as Node).queue_free(); _banners.erase(team)
	return fresh
