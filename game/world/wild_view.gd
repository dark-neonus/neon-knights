class_name WildView extends Node3D
## Draws what stands in the open land, as the simulation gives it in wild(): bridges, caves, lone watchtowers, waterfalls, and rocks along the cliffs.
const MASONRY := {layer = 5.0, grain = 2.1, mossy = .35, natural = false}
var materials: Array[ShaderMaterial] = [] # react to weather like the ground
var cards: Array[Node3D] = [] # spray, drawn with the smoke of the fires
var facts := {}
var _view: WorldView
var _sim: BattleSim
var _towers: Array = [] # [whole, rubble] nodes
var _next := 0.0

func build(view: WorldView, sim: BattleSim) -> void:
	_view = view; _sim = sim; facts = view.wild
	var wall := _stone(MASONRY); var rock := _stone({})
	for b: PackedFloat32Array in facts.bridges: _spans(b, wall)
	for v: PackedFloat32Array in facts.caves: _cave(v)
	for t: PackedFloat32Array in facts.towers: _tower(t, wall, rock)
	for f: PackedFloat32Array in facts.falls: _fall(f)
	_cliffs(rock); _spray()
	_check(true)

func _stone(values: Dictionary) -> ShaderMaterial:
	var m := _view._ground_material("stone", values); materials.append(m)
	return m

func _put(mesh: Mesh, m: Material, far := 0.0) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = mesh; n.material_override = m; n.visibility_range_end = far
	add_child(n)
	return n

func _process(dt: float) -> void:
	_next -= dt
	if _next <= 0.0: _next = .4; _check(false)

## One mesh for each span, so that they can crack and fall alone.
var _decks: Array = [] # per bridge: [{node, b, x0, x1, left}]
func _spans(b: PackedFloat32Array, wall: Material) -> void:
	var state: PackedFloat32Array = _sim.bridge_spans()
	var at := 0
	for k in _decks.size(): at += 1 + int(state[at])
	var n := int(state[at]) if at < state.size() else 1
	var all := []
	for i in n:
		var x0 := lerpf(b[0], b[1], float(i) / n); var x1 := lerpf(b[0], b[1], float(i + 1) / n)
		var node := _put(_bridge(b, x0, x1), wall, 900)
		all.append({node = node, b = b, x0 = x0, x1 = x1, left = 1.0})
	_decks.append(all)

static var _soot: StandardMaterial3D
func _check_bridges(first: bool) -> void:
	var state: PackedFloat32Array = _sim.bridge_spans()
	var at := 0
	for all: Array in _decks:
		at += 1
		for d: Dictionary in all:
			var now := state[at]; at += 1
			if now == d.left: continue
			d.left = now
			if now <= 0.0: _fall_span(d, not first)
			elif now < .65:
				if not _soot:
					_soot = StandardMaterial3D.new(); _soot.albedo_color = Color(0, 0, 0, .4); _soot.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; _soot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				d.node.material_overlay = _soot

func _fall_span(d: Dictionary, live: bool) -> void:
	d.node.visible = false
	var b: PackedFloat32Array = d.b
	var mid := Vector3((d.x0 + d.x1) * .5, 0, (b[2] + b[3]) * .5); mid.y = _sim.height(mid.x, mid.z)
	var heap := Heap.make(Vector2(d.x1 - d.x0, b[3] - b[2]) * .85, .9, "H"); heap.position = mid; add_child(heap)
	for i in heap.multimesh.instance_count: # the stones follow the floor: a gap's bed, or the dam men wade over
		var t := heap.multimesh.get_instance_transform(i); t.origin.y += _sim.height(mid.x + t.origin.x, mid.z + t.origin.z) - mid.y
		heap.multimesh.set_instance_transform(i, t)
	if not live: return
	var p := CPUParticles3D.new(); p.mesh = CastleView._puff(); p.one_shot = true; p.explosiveness = .9; p.amount = 30; p.lifetime = 2.5
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3((d.x1 - d.x0) * .5, 2.0, (b[3] - b[2]) * .5)
	p.position = mid + Vector3(0, 3, 0); p.direction = Vector3.UP; p.spread = 80; p.initial_velocity_max = 4.0; p.gravity = Vector3(0, -1, 0); p.color = Color(.6, .55, .48, .7)
	add_child(p); p.finished.connect(p.queue_free); p.emitting = true

func _check(first: bool) -> void:
	_check_bridges(first)
	if _towers.is_empty(): return
	var now: PackedFloat32Array = _sim.wild(true).strength
	for i in _towers.size():
		var t: Dictionary = _towers[i]
		if now[i] > 0.0 or t.down: continue
		t.down = true; t.whole.visible = false; t.rubble.visible = true
		if not first: _dust(t.at)

## A tower falls: stones fly and dust rises.
func _dust(at: Vector3) -> void:
	for k in 2:
		var p := CPUParticles3D.new(); p.one_shot = true; p.explosiveness = .9; p.position = at + Vector3(0, 20, 0)
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(3, 20, 3); p.direction = Vector3.UP; p.spread = 85
		var m := StandardMaterial3D.new()
		if k == 0:
			var q := QuadMesh.new(); q.size = Vector2(8, 8); p.mesh = q; p.amount = 50; p.lifetime = 5; p.gravity = Vector3(0, -.3, 0); p.initial_velocity_min = 1; p.initial_velocity_max = 6; p.damping_min = 1; p.damping_max = 2
			m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.vertex_color_use_as_albedo = true
			var g := GradientTexture2D.new(); g.fill = GradientTexture2D.FILL_RADIAL; g.fill_from = Vector2(.5, .5); g.fill_to = Vector2(.5, 0); g.gradient = Gradient.new(); g.gradient.colors = [Color(.5, .45, .38, .6), Color(.5, .45, .38, 0)]
			m.albedo_texture = g; q.material = m
			var fade := Gradient.new(); fade.colors = [Color(1, 1, 1, .9), Color(1, 1, 1, 0)]; p.color_ramp = fade
		else:
			var b := BoxMesh.new(); b.size = Vector3(1.1, .8, .9); p.mesh = b; p.amount = 60; p.lifetime = 2.6; p.gravity = Vector3(0, -12, 0); p.initial_velocity_min = 5; p.initial_velocity_max = 14; p.angular_velocity_max = 300
			m.albedo_color = Color(.36, .32, .27); b.material = m
		add_child(p); p.finished.connect(p.queue_free); p.emitting = true

# --- Shapes: triangles with a normal, a colour and light in its alpha ---

func _tri(st: SurfaceTool, p: Array, col: Array, inner := false) -> void:
	var n: Vector3 = (p[2] - p[0]).cross(p[1] - p[0]).normalized()
	for i in 3: st.set_color(col[i]); st.set_normal(-n if inner else n); st.add_vertex(p[i])

func _face(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, low: Color, top: Color) -> void:
	_tri(st, [a, b, c], [low, low, top]); _tri(st, [a, c, d], [low, top, top])

static func _tone(k: float, light := 1.0) -> Color: return Color(.42 * k, .385 * k, .335 * k, light)

## Upright box; darker at its foot.
func _box(st: SurfaceTool, a: Vector3, b: Vector3, k := 1.0, foot := .55) -> void:
	var p := [Vector3(a.x, a.y, a.z), Vector3(b.x, a.y, a.z), Vector3(b.x, a.y, b.z), Vector3(a.x, a.y, b.z)]
	var up := Vector3(0, b.y - a.y, 0); var low := _tone(k * foot, .4 + .6 * foot); var top := _tone(k)
	for i in 4: _face(st, p[(i + 1) % 4], p[i], p[i] + up, p[(i + 1) % 4] + up, low, top)
	_face(st, p[1] + up, p[0] + up, p[3] + up, p[2] + up, top, top)
	_face(st, p[0], p[1], p[2], p[3], low, low)

func _begin() -> SurfaceTool:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st

## Stone bridge on round arches. Same line as `Bridge::level` in wild.rs.
func _bridge(b: PackedFloat32Array, lo: float, hi: float) -> ArrayMesh:
	var st := _begin(); var l := b[1] - b[0]
	var level := func(x: float) -> float: var t := clampf((x - b[0]) / l, 0, 1); return lerpf(b[4], b[5], t) + b[6] * 4 * t * (1 - t)
	var spans := maxi(roundi((l - 6) / 9.0), 2); var pier := 1.7; var from := b[0] + 3.0; var each := (l - 6 + pier) / spans
	var under := func(x: float) -> float:
		var u := (x - from) / each
		if u < 0 or u >= spans: return -2.6
		var s := fmod(u, 1.0) * each / (each - pier)
		if s >= 1.0: return -2.6
		var top: float = level.call(from + (floorf(u) + .5) * each) - .75
		return minf(-1.4 + (top + 1.4) * sqrt(maxf(1.0 - pow(2 * s - 1, 2), 0)), level.call(x) - .5)
	var n := int((hi - lo) / .5); var out := .45 # parapets stand a little out
	for i in n:
		var x0 := lo + (hi - lo) * i / n; var x1 := lo + (hi - lo) * (i + 1) / n
		var y0: float = level.call(x0); var y1: float = level.call(x1); var u0: float = under.call(x0 + .01); var u1: float = under.call(x1 - .01)
		var dark := _tone(.42, .5); var lit := _tone(1.0)
		_face(st, Vector3(x1, y1, b[2]), Vector3(x0, y0, b[2]), Vector3(x0, y0, b[3]), Vector3(x1, y1, b[3]), _tone(.8), _tone(.8))
		_face(st, Vector3(x0, u0, b[2]), Vector3(x1, u1, b[2]), Vector3(x1, u1, b[3]), Vector3(x0, u0, b[3]), dark, dark)
		for s in [0, 1]:
			var z := b[2] - out if s == 0 else b[3] + out; var inner := b[2] + .35 if s == 0 else b[3] - .35
			var r0 := Vector3(0, .95 + (.35 if i % 12 < 2 else 0.0), 0)
			var p := [Vector3(x0, u0, z), Vector3(x1, u1, z), Vector3(x1, y1, z) + r0, Vector3(x0, y0, z) + r0]
			if s == 0: _face(st, p[1], p[0], p[3], p[2], dark, lit)
			else: _face(st, p[0], p[1], p[2], p[3], dark, lit)
			var q := [Vector3(x0, y0, inner), Vector3(x1, y1, inner)]
			_face(st, q[0], q[1], q[1] + r0, q[0] + r0, _tone(.5, .6), lit)
			_face(st, p[3], p[2], q[1] + r0, q[0] + r0, lit, lit)
			_face(st, Vector3(x0, u0, z), Vector3(x1, u1, z), Vector3(x1, u1, inner), Vector3(x0, u0, inner), dark, dark)
	for i in range(1, spans): # wedge-shaped feet in the stream
		var x := from + i * each - pier / 2
		if x < lo or x >= hi: continue
		for s in [-1, 1]:
			var z := b[2] - out if s < 0 else b[3] + out
			var t := Vector3(x, .9, z); var f := Vector3(x, -2.6, z + s * 1.8); var g := Vector3(x, .5, z + s * 1.8)
			for e in [-1, 1]:
				var w := Vector3(x + e * pier / 2, -2.6, z); var v := Vector3(x + e * pier / 2, .9, z)
				_face(st, w, f, g, v, _tone(.4, .6), _tone(.8)); _tri(st, [g, t, v], [_tone(.9), _tone(.9), _tone(.9)])
	st.index()
	return st.commit()

# --- Caves ---

func _cave(v: PackedFloat32Array) -> void:
	var st := _begin(); var dir := Vector2(v[2], v[3]); var reach := v[4]; var wide := v[8]; var high := v[9]
	var noise := FastNoiseLite.new(); noise.seed = 4; noise.frequency = .11; noise.fractal_octaves = 3
	var n := int(reach * 2 / 1.6); var m := 18
	var rows: Array[PackedVector3Array] = []; var light := PackedFloat32Array()
	for i in n + 1:
		var a := lerpf(-reach - 3, reach + 3, float(i) / n); var t := clampf(a / reach, -1, 1)
		var bend := v[5] * sin(PI * t); var y := lerpf(v[6], v[7], t * .5 + .5)
		var deep := smoothstep(reach + 1, reach - 14, absf(a)); light.append(1.0 - deep)
		var row := PackedVector3Array()
		for k in m + 1:
			var th := PI * k / m; var o := Vector2(cos(th), sin(th))
			var grow := 1.0 + deep * (.10 + .30 * absf(noise.get_noise_3d(a, o.x * 9, o.y * 9 + v[0])) + .10 * (floorf(o.y * 5 + noise.get_noise_2d(a, o.x * 5) * 2) / 5 - o.y))
			var b := bend + o.x * wide * grow; var q := Vector2(v[0], v[1]) + dir * a + Vector2(-dir.y, dir.x) * b
			row.append(Vector3(q.x, y + o.y * high * grow - .02, q.y))
		rows.append(row)
	for i in n:
		for k in m:
			var p := [rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]]
			var c := func(j: int, r: int) -> Color:
				var shade := lerpf(.62, .95, sin(PI * r / m)) # the corners at the floor are darkest
				return Color(shade, shade * .97, shade * .93, lerpf(.38, 1.0, light[j]))
			var cols := [c.call(i, k), c.call(i + 1, k), c.call(i + 1, k + 1), c.call(i, k + 1)]
			for tri in [[0, 1, 2], [0, 2, 3]]:
				for j: int in tri: st.set_color(cols[j]); st.add_vertex(p[j])
		# The floor.
		var f := [rows[i][m], rows[i + 1][m], rows[i + 1][0], rows[i][0]]
		for tri in [[0, 1, 2], [0, 2, 3]]:
			for j: int in tri: var l: float = light[i + (1 if j in [1, 2] else 0)]; st.set_color(Color(.8, .74, .66, lerpf(.38, 1.0, l))); st.add_vertex(f[j])
	st.index(); st.generate_normals(true)
	var node := _put(st.commit(), _stone({cut = true, mossy = .3}))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	# Neither the sky nor the sun reaches the middle; torches and a cold shaft of day do.
	var mid := Vector3(v[0], (v[6] + v[7]) / 2, v[1])
	var probe := ReflectionProbe.new(); probe.position = mid + Vector3(0, high * .45, 0); probe.rotation.y = atan2(dir.x, dir.y); probe.size = Vector3(wide * 2.6 + absf(v[5]) * 2, high * 1.5 + absf(v[7] - v[6]), reach * 2 - 6)
	probe.interior = true; probe.box_projection = false; probe.cull_mask = 0; probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR; probe.ambient_color = Color(.12, .15, .21); probe.ambient_color_energy = 1.6; probe.blend_distance = 7
	add_child(probe)
	var place := func(a: float, b: float, up: float) -> Vector3:
		var t := a / reach; var q := Vector2(v[0], v[1]) + dir * a + Vector2(-dir.y, dir.x) * (v[5] * sin(PI * t) + b)
		return Vector3(q.x, lerpf(v[6], v[7], t * .5 + .5) + up, q.y)
	var count := maxi(int(reach * 2 / 20), 2)
	for i in count:
		var a := lerpf(-reach + 14, reach - 14, i / (count - 1.0)); var s := 1 if i % 2 else -1
		var p: Vector3 = place.call(a, s * (wide - 1.1), 0.0)
		for k in 2:
			var t := _put(_view._kit.flame() if k else _view._kit.torch(), null, 200); t.position = p + Vector3(0, 2.05 * k, 0); t.scale = Vector3.ONE * (.75 if k else 1.0)
		_light(p + Vector3(0, 2.9, 0) + (place.call(a, 0.0, 0.0) - p).normalized() * .8, Color(1, .60, .30), 4.6, 22)
	for s in [-1, 1]: _light(place.call(s * (reach - 5), 0.0, 5.0), Color(.50, .68, 1), 3.0, 22)
	for s in [-1, 1]: # stones fallen before the mouths, beside the way
		for k in 5:
			var side: float = (wide + 1.5 + k * 1.1) * (1 if k % 2 else -1)
			var q: Vector3 = place.call(s * reach, side, 0.0); q += Vector3(dir.x, 0, dir.y) * s * (1.5 + 2.2 * (k % 3)); q.y = _sim.height(q.x, q.z)
			if _sim.blocked(q.x, q.z): _stones.append(Transform3D(Basis(Vector3.UP, k * 2.1).scaled(Vector3.ONE * (1.3 + .5 * (k % 3))), q))

var _stones: Array = []

func _light(p: Vector3, c: Color, energy: float, reach: float) -> OmniLight3D:
	var l := OmniLight3D.new(); l.position = p; l.light_color = c; l.light_energy = energy; l.omni_range = reach; l.omni_attenuation = 1.1; l.light_specular = .5
	l.distance_fade_enabled = true; l.distance_fade_begin = 60; l.distance_fade_length = 25; add_child(l)
	return l

# --- Watchtowers ---

## A slim shaft of one cell, far higher than it is wide; a platform with a rail, a roof on four posts over it, the ladder on one side. See sim/perch.rs.
func _tower(t: PackedFloat32Array, wall: Material, _rock: Material) -> void:
	var st := _begin(); var r := t[4]; var h := t[5]; var out := 2.85; var post := .95
	_box(st, Vector3(-r - .75, -4, -r - .75), Vector3(r + .75, 1.6, r + .75), .8) # plinth in two steps
	_box(st, Vector3(-r - .35, 1.6, -r - .35), Vector3(r + .35, 3.4, r + .35), .88, .8)
	var bands := 5 # the shaft narrows a little from band to band, with a course of stone between them
	for k in bands:
		var lo := lerpf(3.4, h - 3.2, float(k) / bands); var hi := lerpf(3.4, h - 3.2, float(k + 1) / bands); var w := r - .06 - .07 * k
		_box(st, Vector3(-w, lo, -w), Vector3(w, hi, w), .92 + .05 * (k % 2), .82)
		_box(st, Vector3(-w - .16, hi - .45, -w - .16), Vector3(w + .16, hi, w + .16), .78, .9)
		for s in [-1, 1]: for e in [-1, 1]: # corner stones
			_box(st, Vector3(s * w - .3, lo, e * w - .3), Vector3(s * w + .3, hi - .45, e * w + .3), 1.04, .85)
	for k in 4: # slits for the light, one on each side and each higher than the last
		var turn := Basis(Vector3.UP, k * PI / 2); var y := h * (.24 + .15 * k); var dark := Color(.05, .05, .06, .4); var z := r + .02
		_face(st, turn * Vector3(.17, y, z), turn * Vector3(-.17, y, z), turn * Vector3(-.17, y + 1.7, z), turn * Vector3(.17, y + 1.7, z), dark, dark)
	for k in 3: # the head spreads out to the platform
		var w := lerpf(r - .2, out, (k + 1) / 3.0); _box(st, Vector3(-w, h - 3.2 + k * .95, -w), Vector3(w, h - 2.25 + k * .95, w), .8 + .06 * k, .7)
	_box(st, Vector3(-out, h - .36, -out), Vector3(out, h, out), .8, .85)
	for s in 4: # a low rail with gaps to shoot through, open where the ladder comes up
		var turn := Basis(Vector3.UP, s * PI / 2)
		var x := -out
		while x < out - .1:
			if not (s == 0 and absf(x + .47) < .9):
				var a := turn * Vector3(x, h, out - .3); var b := turn * Vector3(x + .94, h + (1.05 if int(roundf((x + out) / .95)) % 2 == 0 else .55), out)
				_box(st, Vector3(minf(a.x, b.x), h, minf(a.z, b.z)), Vector3(maxf(a.x, b.x), b.y, maxf(a.z, b.z)), 1.0, .85)
			x += .95
	st.index()
	var at := Vector3(t[0], t[1], t[2]); var node := _put(st.commit(), wall, 2600); node.position = at; node.rotation.y = t[3] * PI / 2
	# Of wood: posts and roof, the ladder.
	var wood := _begin(); wood.set_uv(Vector2.ZERO); var tone := Color(.25, .185, .125); var top := h + 4.0; var chance := RandomNumberGenerator.new(); chance.seed = 5
	for k in 12: # planks on the platform
		var x := lerpf(-out + .3, out - .3, k / 12.0); var x2 := lerpf(-out + .3, out - .3, (k + 1) / 12.0) - .02
		_board(wood, Vector3(x, h + .05, out - .3), Vector3(x2, h + .05, out - .3), Vector3(x2, h + .05, -out + .3), Vector3(x, h + .05, -out + .3), tone * chance.randf_range(.8, 1.25), 1.0)
	for s in [-1, 1]: for e in [-1, 1]: _beam(wood, Vector3(s * (out - .25), h, e * (out - .25)), Vector3(s * (out - .25), top, e * (out - .25)), .13, tone)
	_roof(wood, out, top, tone)
	for s in [-1, 1]: for k in 12: # poles of the ladder, in lengths that are bound together
		var lo := (h + 1.0) * k / 12.0; var hi := (h + 1.0) * (k + 1) / 12.0 + .12; var off: float = .012 * (k % 2) * s
		_beam(wood, Vector3(s * .42 + off, lo, r + .95), Vector3(s * .42 + off, hi, r + .95), .055, tone * chance.randf_range(.95, 1.25))
		_beam(wood, Vector3(s * .42, hi - .22, r + .95), Vector3(s * .42, hi - .04, r + .95), .078, Color(.30, .26, .18))
	var y := .5
	while y < h + .6:
		var tilt := chance.randf_range(-.025, .025); _beam(wood, Vector3(-.50, y - tilt, r + .99), Vector3(.50, y + tilt, r + .99), .032, tone * chance.randf_range(.9, 1.35))
		for s in [-1, 1]: _beam(wood, Vector3(s * .42, y + tilt * s - .05, r + .965), Vector3(s * .42, y + tilt * s + .05, r + .965), .066, Color(.30, .26, .18)) # rope
		y += .55
	for k in 6: for s in [-1, 1]: var q := h * (k + .5) / 6.0; _beam(wood, Vector3(s * .42, q, r - .4), Vector3(s * .42, q, r + .95), .06, tone)
	wood.index()
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/timber.gdshader")
	var frame := MeshInstance3D.new(); frame.mesh = wood.commit(); frame.material_override = m; frame.visibility_range_end = 2600; node.add_child(frame)
	# What stays when it falls.
	var heap := _begin(); var rng := RandomNumberGenerator.new(); rng.seed = 8
	for s in 34:
		var a := rng.randf() * TAU; var d := rng.randf_range(0, r + 3.5); var q := Vector3(sin(a) * d, 0, cos(a) * d); var w := rng.randf_range(.35, 1.0)
		var low := 1.3 * maxf(1 - d / (r + 2.5), 0)
		_box(heap, q + Vector3(-w, -1, -w * .8), q + Vector3(w, low + rng.randf_range(.1, .4), w * .8), .8, .5)
	heap.index()
	var rubble := _put(heap.commit(), wall, 700); rubble.position = at; rubble.visible = false
	_towers.append({whole = node, rubble = rubble, at = at, down = false}) # its lights: SitesView

## Four slopes of wooden shingles in rows that overlap, each of its own size and tone, mossy at the eaves; ridges, rafters and a knob on top.
func _roof(st: SurfaceTool, out: float, top: float, tone: Color) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 21
	var eave := out + .75; var high := 4.2; var rows := 13; var slope := Vector2(eave, high).normalized()
	for s in 4:
		var turn := Basis(Vector3.UP, s * PI / 2)
		_beam(st, turn * Vector3(-out, top, out - .25), turn * Vector3(out, top, out - .25), .13, tone)
		for e in [-1, 1]: # struts from the posts to the beam
			_beam(st, turn * Vector3(e * (out - .3), top - 1.0, out - .25), turn * Vector3(e * (out - 1.2), top - .05, out - .25), .07, tone * .9)
		for k in 5: # rafters, seen from below
			var x := lerpf(-.8, .8, k / 4.0); _beam(st, turn * Vector3(x * eave, top - .12, eave - .1), turn * Vector3(x * .1, top + high - .35, .12), .06, tone * .8)
		for k in 12: # boards on the rafters, seen from below
			var a := k / 12.0; var b := (k + 1) / 12.0 - .006; var x := eave * (1.0 - a); var x2 := eave * (1.0 - b); var y := top - .06
			_board(st, turn * Vector3(x, y + high * a, x), turn * Vector3(x2, y + high * b, x2), turn * Vector3(-x2, y + high * b, x2), turn * Vector3(-x, y + high * a, x), tone * rng.randf_range(.5, .8), 1.0)
		for row in rows:
			var a := float(row) / rows; var b := minf((row + 1.45) / rows, 1.0) # how far up this row begins and ends under the next
			var half := eave * (1.0 - a); var n := maxi(int(ceilf(half * 2.0 / .52)), 1)
			for k in n:
				var x0 := -half + half * 2.0 * k / n; var x1 := -half + half * 2.0 * (k + 1) / n; var gap := .018
				var drop := rng.randf_range(-.07, .05) / high # uneven lower ends
				var lift := .07 + rng.randf_range(0., .035)
				var old := rng.randf(); var c := Color(.20, .14, .095).lerp(Color(.15, .14, .13), old) * rng.randf_range(.72, 1.18)
				c = c.lerp(Color(.10, .13, .055), clampf(rng.randf() - .55 - a * .7, 0., .45)); c.a = 1.0
				var at := func(x: float, t: float, up: float) -> Vector3:
					var lim := eave * (1.0 - t); return turn * Vector3(clampf(x, -lim, lim), top + high * t + up * slope.x, eave * (1.0 - t) + up * slope.y)
				var p := [at.call(x0 + gap, a + drop, lift), at.call(x1 - gap, a + drop, lift), at.call(x1 - gap, b, .01), at.call(x0 + gap, b, .01)]
				var low := [at.call(x0 + gap, a + drop, lift - .075), at.call(x1 - gap, a + drop, lift - .075)]
				_board(st, p[1], p[0], p[3], p[2], c, .62)
				_board(st, low[1], low[0], p[0], p[1], c * .5, 1.0) # its thick lower end
				_tri(st, [p[0], low[0], p[3]], [c * .5, c * .45, c * .5]); _tri(st, [low[1], p[1], p[2]], [c * .45, c * .5, c * .5])
		_beam(st, turn * Vector3(eave + .02, top + .02, eave + .02), Vector3(0, top + high + .08, 0), .085, tone * .75)
	_beam(st, Vector3(0, top + high - .25, 0), Vector3(0, top + high + .45, 0), .16, tone * .7)

## A beam between two places, square, half as thick as `w` says to each side.
func _beam(st: SurfaceTool, a: Vector3, b: Vector3, w: float, c: Color) -> void:
	var d := (b - a).normalized(); var u := d.cross(Vector3.RIGHT if absf(d.x) < .8 else Vector3.UP).normalized() * w; var v := d.cross(u)
	var p := [u + v, v - u, -u - v, u - v]
	for i in 4:
		var s: Vector3 = p[i]; var e: Vector3 = p[(i + 1) % 4]; var k := c * (.85 + .15 * (i % 2))
		_board(st, a + s, a + e, b + e, b + s, k, 1.0)
	_board(st, b + p[0], b + p[1], b + p[2], b + p[3], c * 1.1, 1.0)

## One side of a piece of wood, its grain from the first edge to the second. `far`: light at the second edge.
func _board(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, tone: Color, far: float) -> void:
	var from := Vector2(fposmod(a.x * 7.13 + a.z * 3.71 + a.y * 1.9, 37.0), fposmod(a.y * 2.3 + a.x * 5.1, 41.0)); var wide := a.distance_to(b); var long := a.distance_to(d)
	var n := (c - a).cross(b - a).normalized(); var uv := [from, from + Vector2(wide, 0), from + Vector2(wide, long), from + Vector2(0, long)]; var p := [a, b, c, d]
	for i: int in [0, 1, 2, 0, 2, 3]: st.set_color(tone if i < 2 else tone * far); st.set_normal(n); st.set_uv(uv[i]); st.add_vertex(p[i])

# --- Waterfalls ---

func _fall(f: PackedFloat32Array) -> void:
	var st := _begin(); var dir := Vector3(f[3], 0, f[4]); var side := Vector3(-dir.z, 0, dir.x); var lip := Vector3(f[0], f[1], f[2])
	var line := [] # [place, half width, falls, seen]
	var a := -f[6] * .8
	while a < 0:
		line.append([lip + dir * a + Vector3(0, maxf(.55 - a * .05, _sim.height(lip.x + dir.x * a, lip.z + dir.z * a) - lip.y + .25), 0), f[5] * .55, 0.0, smoothstep(-f[6] * .8, -f[6] * .6, a)]); a += 3
	a = 0
	while a < 34:
		var p := lip + dir * a; var t := a / 4.2; p.y = maxf(lip.y + .55 - 4.9 * t * t, _sim.height(p.x, p.z) + .3)
		if p.y < .1: p.y = -.1
		line.append([p, f[5] * (.55 + .012 * a), 1.0, 1.0])
		if p.y < 0: break
		a += .5 if a < 8 else 1.0
	var run := 0.0
	for i in line.size() - 1:
		var p: Array = line[i]; var q: Array = line[i + 1]; var l: float = (q[0] - p[0]).length()
		for c in [[p, 0, run], [q, 0, run + l], [q, 1, run + l], [p, 0, run], [q, 1, run + l], [p, 1, run]]:
			var e: Array = c[0]; st.set_uv(Vector2(c[1], c[2])); st.set_uv2(Vector2(e[2], e[3])); st.add_vertex(e[0] + side * e[1] * (c[1] * 2 - 1))
		run += l
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/fall.gdshader"); m.set_shader_parameter("noise_map", _view._maps.noise_map)
	_put(st.commit(), m, 900).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var foot: Vector3 = line[-1][0]; feet.append(Vector4(foot.x, foot.z, 9.0, 0)); sprays.append([foot, f[5], lip.y])

var feet: Array[Vector4] = []
var sprays: Array = []

# --- Rocks along the cliffs ---

## White spray that hangs over the feet of the waterfalls.
func _spray() -> void:
	if sprays.is_empty(): return
	var round := GradientTexture2D.new(); round.fill = GradientTexture2D.FILL_RADIAL; round.fill_from = Vector2(.5, .5); round.fill_to = Vector2(.5, 0)
	round.gradient = Gradient.new(); round.gradient.colors = PackedColorArray([Color(1, 1, 1, .20), Color(1, 1, 1, .08), Color(1, 1, 1, 0)]); round.gradient.offsets = PackedFloat32Array([0, .5, 1])
	var m := StandardMaterial3D.new(); m.albedo_texture = round; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; m.billboard_keep_scale = true
	m.proximity_fade_enabled = true; m.proximity_fade_distance = 2.5; m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP; m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED; m.disable_receive_shadows = true
	var card := QuadMesh.new(); card.material = m
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = card; mm.instance_count = sprays.size() * 5
	for i in mm.instance_count:
		var s: Array = sprays[i / 5]; var k := i % 5; var wide: float = s[1]; var size := wide * (.8 + .22 * k)
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(size, size * .7, size)), s[0] + Vector3(sin(k * 2.4) * wide * .4, 1.0 + k * .9, cos(k * 2.4) * wide * .4)))
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)


func _boulder(seed: int, long: float) -> ArrayMesh:
	var noise := FastNoiseLite.new(); noise.seed = seed; noise.frequency = .55; noise.fractal_octaves = 3
	var st := _begin(); var n := 14; var m := 9; var grid: Array[PackedVector3Array] = []
	for j in m + 1:
		var row := PackedVector3Array(); var th := PI * j / m
		for i in n:
			var ph := TAU * i / n; var d := Vector3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph))
			# Between a ball and a box, with layers that stand out and step back.
			var box := d / maxf(maxf(absf(d.x), absf(d.y)), absf(d.z)); var p := d.lerp(box, .62)
			var layer := noise.get_noise_2d(floorf(p.y * 3.5) * 7.0, seed) * .34 + noise.get_noise_3dv(p * 2.2) * .42
			p *= Vector3(1 + layer, 1 + noise.get_noise_2d(p.x * 3, p.z * 3) * .25, 1 + layer); p.x *= long
			row.append(p)
		grid.append(row)
	for j in m:
		for i in n:
			var p := [grid[j][i], grid[j + 1][i], grid[j + 1][(i + 1) % n], grid[j][(i + 1) % n]]
			for tri in [[0, 1, 2], [0, 2, 3]]:
				if (p[tri[0]] - p[tri[1]]).cross(p[tri[2]] - p[tri[1]]).length() < 1e-5: continue
				var nor: Vector3 = (p[tri[2]] - p[tri[0]]).cross(p[tri[1]] - p[tri[0]]).normalized()
				if nor.dot(p[tri[0]] + p[tri[1]] + p[tri[2]]) < 0: nor = -nor
				for k: int in tri:
					var c := lerpf(.55, 1.12, smoothstep(-1, .7, p[k].y)); st.set_color(Color(c, c * .98, c * .95, lerpf(.45, 1, smoothstep(-1, .3, p[k].y)))); st.set_normal(nor.lerp(p[k].normalized(), .6).normalized()); st.add_vertex(p[k])
	st.index()
	return st.commit()

func _cliffs(rock: Material) -> void:
	var size := _sim.map_size(); var n := int(size / 4); var w := n + 1; var h := _view.heights
	var rng := RandomNumberGenerator.new(); rng.seed = 21
	var kinds: Array[ArrayMesh] = [_boulder(3, 1.5), _boulder(8, 1.1), _boulder(14, 2.1)]
	var chunks := {}; var side := 128.0
	var add := func(t: Transform3D) -> void:
		var key := Vector3i(floori(t.origin.x / side), floori(t.origin.z / side), rng.randi() % 3)
		if not chunks.has(key): chunks[key] = []
		chunks[key].append(t)
	for t: Transform3D in _stones: add.call(t)
	var often := .15 if size < 700 else .10; var rim := size * .07 if size > 700 else 0.0
	for z in range(2, n - 2):
		for x in range(2, n - 2):
			var i := z * w + x; var dx := h[i + 2] - h[i - 2]; var dz := h[i + 2 * w] - h[i - 2 * w]; var up := dx * dx + dz * dz
			if up < 300 or rng.randf() > often: continue # steeper than about 45 degrees
			var p := Vector2(x * 4 + rng.randf_range(-2, 2), z * 4 + rng.randf_range(-2, 2))
			if minf(minf(p.x, p.y), minf(size - p.x, size - p.y)) < rim or not _sim.blocked(p.x, p.y) or _view._in_castle(p, 20) or _near_hole(p): continue
			var out := atan2(-dx, -dz); var s := rng.randf_range(1.5, 3.6) * (1.0 if up < 900 else 1.35)
			var b := Basis(Vector3.UP, out + rng.randf_range(-.3, .3)) * Basis(Vector3.RIGHT, rng.randf_range(-.12, .12)) * Basis.from_scale(Vector3(s, s * rng.randf_range(.9, 1.7), s * .8))
			add.call(Transform3D(b, Vector3(p.x + dx / sqrt(up) * s * .4, h[i] - s * .5, p.y + dz / sqrt(up) * s * .4)))
	for key: Vector3i in chunks:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = kinds[key.z]; mm.instance_count = chunks[key].size()
		var at := Vector3((key.x + .5) * side, 0, (key.y + .5) * side)
		for i in mm.instance_count: mm.set_instance_transform(i, (chunks[key][i] as Transform3D).translated(-at))
		var node := MultiMeshInstance3D.new(); node.multimesh = mm; node.position = at; node.material_override = rock; node.visibility_range_end = 420; node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(node)

## Mouths of caves and waterfalls stay free.
func _near_hole(p: Vector2) -> bool:
	for v: PackedFloat32Array in facts.caves:
		var o := p - Vector2(v[0], v[1]); var a := o.x * v[2] + o.y * v[3]; var b := absf(o.y * v[2] - o.x * v[3])
		if absf(a) > v[4] - 16 and absf(a) < v[4] + 14 and b < v[8] + 6 or b < v[8] + absf(v[5]) + 4 and absf(a) < v[4]: return true
	for f: PackedFloat32Array in facts.falls:
		var o := p - Vector2(f[0], f[2]); var a := o.x * f[3] + o.y * f[4]
		if a > -f[6] and a < 36 and absf(o.y * f[3] - o.x * f[4]) < f[5]: return true
	return false
