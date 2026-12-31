class_name Lamps extends Node3D
## Real light by night for the nearest units with glowing parts and for burning men: a few lamps without shadows, handed
## from man to man. They light the bearer and those around him a little. Off by day.
const MOST := 6 # few and wide
const RANGE := 12.0 # metres a lamp lights
const APART := 5.0 # one lamp for those this near together
const REACH := 55.0 # no lamp further from the eye than this; they fade out over the last FADE metres
const FADE := 20.0
const POWER := .8 # light of one lamp in the darkest night
const UP := 1.5 # above the man's feet
const ASIDE := .45 # towards the eye, else the lamp sits inside the body and lights nothing that is seen
## Colour of a people's lamps, and of fire.
const HUES := {"human": Color(1.0, .66, .28), "elf": Color(.80, .74, .34), "necropolis": Color(.34, 1.0, .55)}
const FIRE := Color(1.0, .50, .16)
var _lamps: Array[OmniLight3D] = []

func _ready() -> void:
	for i in MOST:
		var l := OmniLight3D.new(); l.omni_range = RANGE; l.shadow_enabled = false; l.light_specular = .1; l.omni_attenuation = .8; l.visible = false
		add_child(l); _lamps.append(l)

func draw(sim: BattleSim, world: Node, eye: Vector3, races: Array, f: float) -> void:
	var dark: float = world.dark() if world.has_method("dark") else clampf((WorldView.firelight - .2) / 1.5, 0.0, 1.0)
	var all := sim.glowers(eye, REACH, MOST * 6, f) if dark > .05 else PackedVector4Array()
	var near: Array[Vector4] = []
	for q: Vector4 in all:
		if near.size() < MOST and not near.any(func(o: Vector4) -> bool: return Vector3(o.x - q.x, o.y - q.y, o.z - q.z).length() < APART): near.append(q)
	for i in MOST:
		var l := _lamps[i]; l.visible = i < near.size()
		if not l.visible: continue
		var p := near[i]; var at := Vector3(p.x, p.y + UP, p.z); var far := at.distance_to(eye)
		l.position = at + (eye - at).normalized() * ASIDE
		l.light_color = FIRE if p.w > 1.5 else HUES[races[int(p.w)]]
		l.light_energy = POWER * dark * clampf((REACH - far) / FADE, 0.0, 1.0)
