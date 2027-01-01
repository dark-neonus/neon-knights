extends Node3D
## The light of fire: a few lights without shadows for the nearest and strongest fires, and a glow on the ground under the fireballs that get none.
## Sources are told anew in every frame (`add`); bursts decay by themselves (`flash`). No light is switched on or off at once, so nothing pops.
const MOST := 10 # lights at once by night
const BY_DAY := 3 # each costs the card .16 ms, and in the sun hardly anyone sees them
const FADE_IN := 7. # share of full strength in a second
const FADE_OUT := 4.
const FAR := 130. # fire farther away gets no light
const SAME := 5. # a source this near the place a light had in the last frame is the same one
const CARDS := 64
const GLOW := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
void fragment() { float k = max(0.0, 1.0 - length(UV * 2.0 - 1.0)); ALBEDO = COLOR.rgb * k * k; }
"""
## 0 bright day, 1 night: fire lights more in the dark.
var dark := 1.
var _eye := Vector3.ZERO # of the last frame
var _least := 0. # half the score of the last one looked at then
var _lights: Array[OmniLight3D] = []
var _slots: Array = [] # per light: {at, colour, energy, range, level, held}
var _new: Array = [] # [at, colour, energy, range, score]
var _bursts: Array = [] # [at, colour, energy, range, age, time]
var _cards := MultiMesh.new()
var _carded := 0
var _glows: Array = [] # [at, colour, size]: warm ground under fires too far for a light

func _ready() -> void:
	for i in MOST:
		var l := OmniLight3D.new(); l.shadow_enabled = false; l.visible = false; l.light_specular = .1; add_child(l); _lights.append(l)
		_slots.append({"at": Vector3.ZERO, "colour": Color.BLACK, "energy": 0., "range": 1., "fall": 1.2, "level": 0., "held": false})
	var q := QuadMesh.new(); q.size = Vector2.ONE * 2; q.orientation = PlaneMesh.FACE_Y
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = GLOW; q.material = m
	_cards.transform_format = MultiMesh.TRANSFORM_3D; _cards.use_colors = true; _cards.mesh = q; _cards.instance_count = CARDS; _cards.visible_instance_count = 0
	var n := MultiMeshInstance3D.new(); n.multimesh = _cards; n.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)

## A fire that burns in this frame.
func add(at: Vector3, colour: Color, energy: float, wide: float, fall := 1.2) -> void:
	var far := at.distance_squared_to(_eye) # what was far too weak for a light in the last frame is not even sorted
	if far < (FAR + 9.) * (FAR + 9.) and energy * wide / (100. + far) > _least: _new.append([at, colour, energy, wide, 0., fall])
## A burst of light that dies away.
func flash(at: Vector3, colour: Color, energy: float, wide: float, time: float) -> void: _bursts.append([at, colour, energy, wide, 0., time])
## A glow on the ground for one frame, in place of a light.
func glow(at: Vector3, colour: Color, size: float) -> void: _glows.append([at, colour, size])

## Glow on the ground, for a fire without a light of its own.
func card(at: Vector3, up: Vector3, colour: Color, size: float) -> void:
	if _carded >= CARDS: return
	var x := up.cross(Vector3.BACK).normalized(); var b := Basis(x, up, x.cross(up))
	_cards.set_instance_transform(_carded, Transform3D(b.scaled_local(Vector3(size, 1, size)), at + up * .12)); _cards.set_instance_color(_carded, colour); _carded += 1

## True if a light is (or is becoming) at this place.
func lit(at: Vector3) -> bool:
	for s: Dictionary in _slots:
		if s.held and s.level > .5 and at.distance_squared_to(s.at) < 1.: return true
	return false

## Once a frame, after all sources are told and before the cards are laid.
func update(dt: float, eye: Vector3) -> void:
	var want: Array = []; _eye = eye
	for i in range(_bursts.size() - 1, -1, -1):
		var b: Array = _bursts[i]; b[4] += dt
		if b[4] >= b[5]: _bursts.remove_at(i); continue
		var k: float = 1. - b[4] / b[5]; want.append([b[0], b[1], b[2] * k * k, b[3], 0., 1.2, true])
	for c: Array in _new: c.append(false); want.append(c)
	_new.clear()
	for c: Array in want:
		var far: float = eye.distance_to(c[0]); c[4] = -1. if far > FAR else c[2] * c[3] / (100. + far * far) * (3. if c[6] else 1.)
	want.sort_custom(func(a: Array, b: Array) -> bool: return a[4] > b[4])
	_least = maxf(want[MOST + 3][4], 0.) * .5 if want.size() > MOST + 3 else 0.
	# Lights keep their fire while it stays among the strongest; a little more than MOST are looked at, so that two do not change places all the time.
	var taken := {}; var most := roundi(lerpf(BY_DAY, MOST, clampf(dark * 1.5, 0., 1.)))
	for s: Dictionary in _slots:
		s.held = false
		if s.level <= 0.: continue
		if taken.size() >= most: continue
		var best := -1; var near := SAME * SAME
		for i in mini(want.size(), most + 3):
			var d: float = (want[i][0] as Vector3).distance_squared_to(s.at)
			if d < near and not taken.has(i) and want[i][4] > 0.: best = i; near = d
		if best >= 0: taken[best] = true; _hold(s, want[best])
	for i in mini(want.size(), most):
		if taken.has(i) or want[i][4] <= 0.: continue
		if taken.size() >= most and not want[i][6]: break
		var into: Variant = null
		for s: Dictionary in _slots:
			if not s.held and s.level <= 0.: into = s; break
		if into == null and want[i][6]: # a burst takes the weakest light: in its glare nobody sees it go
			for s: Dictionary in _slots:
				if into == null or s.energy * s.level < into.energy * into.level: into = s
			if into.energy * into.level > want[i][2]: into = null
		if into == null: continue
		taken[i] = true; _hold(into, want[i]); into.level = 1. if want[i][6] else .001
	for i in MOST:
		var s: Dictionary = _slots[i]; var l := _lights[i]
		s.level = clampf(s.level + dt * (FADE_IN if s.held else -FADE_OUT), 0., 1.)
		l.visible = s.level > 0.
		if l.visible: l.position = s.at; l.light_color = s.colour; l.light_energy = s.energy * s.level * lerpf(.4, 1., dark); l.omni_range = s.range; l.omni_attenuation = s.fall

func _hold(s: Dictionary, c: Array) -> void: s.at = c[0]; s.colour = c[1]; s.energy = c[2]; s.range = c[3]; s.fall = c[5]; s.held = true

## The cards of the last frame are thrown away, then they are laid anew.
func clear_cards() -> void: _carded = 0
func show_cards() -> void:
	for g: Array in _glows: card(g[0], Vector3.UP, g[1], g[2])
	_glows.clear()
	_cards.visible_instance_count = _carded
