extends Control
## The battlefield from above, north at the top: relief once drawn from the simulation, over it flags, castles, camps, soldiers and the player.

const Kit := preload("res://ui/kit/kit.gd")
var bands := preload("res://ui/hud/bands.gd").new() # our groups
var mist := preload("res://ui/hud/mist.gd").new() # the fog of war
const SMALL := 272.
const LARGE := 900.
const VIEW := 560.            # metres shown by the small map
const EDGE := 14. / 288.      # the frame's bar, as a share of its picture
## Metres of the castle's pieces on the map as [long, wide]; `long` follows the piece's scale along x. Walls are drawn wider than built, to be read.
const BOLD := 1.4                 # walls and houses are drawn this much thicker than given, for the small map
const WALLS := {"B01": [15., 8.], "B02": [15., 8.], "B03": [15., 9.], "B04": [15., 8.], "B05": [18., 12.]}
const TOWERS := {"B07": 6.5, "B09": 7.}   # radius
const HOUSES := {"B10": [8., 8.], "B11": [9., 7.], "B12": [10., 8.], "B13": [10., 8.], "B23": [28., 24.], "B24": [10., 16.], "B25": [16., 12.], "B26": [14., 10.], "B27": [14., 10.]}
const ROOFS := {"human": Color("8a4b36"), "elf": Color("6e8f7a"), "necropolis": Color("574a5e")}
const TONES := {"human": [Color("46603a"), Color("b49a62"), Color("e6dcc0")], "elf": [Color("2f5a34"), Color("86984f"), Color("dcdca4")], "necropolis": [Color("3b4438"), Color("77705e"), Color("b9b1a0")]}

var race := "human"
var state := {}
var own := PackedVector3Array()
var foes := PackedVector3Array()
var bases: Array = []
var castles: Array = []
var sites: Array = []         # places.rs: camps, shrines, watchtowers, relics
var hero := Vector2.INF       # the enemy's, if he lives
var hero_race := "human"
var last := false              # few enemies are left: their dots grow
var mode := 1                 # 0 off, 1 small, 2 large
var _ground: ImageTexture
var _work := -1               # the thread that draws it
var _made := ""               # what the ground was drawn from
var _world := 512.
var _land := Control.new()
var _marks := Control.new()
var _arrow := Control.new()
var _frame := Control.new()
var _win := Rect2()           # metres shown
var _next := 0.


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for c: Control in [_land, mist, _marks, _arrow, _frame]:
		c.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(c)
	_land.draw.connect(_draw_land)
	_marks.draw.connect(_draw_marks)
	_arrow.draw.connect(_draw_arrow)
	_frame.draw.connect(func() -> void: _nine(Kit.pic(race, "map")))


func _nine(tex: Texture2D) -> void:
	var side := 40. if mode == 1 else 56.
	Kit.nine(_frame, tex, Rect2(Vector2.ZERO, size), tex.get_width() * 42. / 288., side, Color.WHITE, side, tex.get_height() * 42. / 288.)


func place(to: int, screen: Vector2) -> void:
	mode = to
	visible = mode > 0
	var s := LARGE if mode == 2 else SMALL
	size = Vector2(s, s)
	position = ((screen - size) * .5 + Vector2(0, 50)).round() if mode == 2 else Vector2(14, 14)
	if mode == 2: position.y = minf(position.y, screen.y - s - 8)
	modulate.a = .96 if mode == 2 else 1.
	for c: Control in [_land, _marks, _arrow, _frame]: c.size = size
	_next = 0.
	_frame.queue_redraw()


## Colours by height, light from the upper left, water, then from the painted ground the woods and roads, and the walls and houses
## of the castles. Made once per battle on a thread of its own: on a large land it takes a while, and the battle does not wait for it.
func ground(heights: PackedFloat32Array, world: float, pieces: Array, key: String, painted: Texture2D = null) -> void:
	if key == _made or heights.is_empty(): return
	_made = key
	_world = world
	_finish()
	var n := int(sqrt(heights.size()))
	var mask: Image = painted.get_image() if painted else null # red: roads, green: woods
	if mask: mask.convert(Image.FORMAT_RGBA8); mask.clear_mipmaps(); mask.resize(n, n, Image.INTERPOLATE_BILINEAR)
	var colours := BattleSim.chart(heights, mask.get_data() if mask else PackedByteArray(), PackedColorArray(TONES[race])) # Rust answers only to the main thread
	_work = WorkerThreadPool.add_task(_paint.bind(Image.create_from_data(n, n, false, Image.FORMAT_RGB8, colours), world, pieces, race))


## The ground as it was painted, null if it is not ready.
func picture() -> Texture2D: return _ground


func _finish() -> void:
	if _work >= 0: WorkerThreadPool.wait_for_task_completion(_work); _work = -1


func _exit_tree() -> void: _finish()


func _paint(img: Image, world: float, pieces: Array, people: String) -> void:
	var n := img.get_width()
	var fine := clampi(roundi(world / n), 2, 4) # about a dot for each metre
	img.resize(n * fine, n * fine, Image.INTERPOLATE_CUBIC)
	var k := n * fine / world
	for pass_ in 2: # houses first, the walls over them; each dark round a lighter middle
		for p: Dictionary in pieces:
			var at := Vector2(p.pos.x, p.pos.z) * k
			var yaw := deg_to_rad(p.yaw)
			var along := Vector2(cos(yaw), -sin(yaw))
			if pass_ == 0 and HOUSES.has(p.id):
				var d: Array = HOUSES[p.id]
				_bar(img, at, along, d[0] * BOLD * k, d[1] * BOLD * k, Color("1e1916"))
				_bar(img, at, along, (d[0] * BOLD - 4.) * k, (d[1] * BOLD - 4.) * k, ROOFS[people])
			elif pass_ == 1 and WALLS.has(p.id):
				var d: Array = WALLS[p.id]
				var long: float = d[0] * p.scale.x + 1.
				_bar(img, at, along, long * k, d[1] * BOLD * k, Color("191614"))
				_bar(img, at, along, long * k, d[1] * BOLD * .4 * k, Color("e8c98a") if p.id == "B05" else Color("a9a295"))
			elif pass_ == 1 and (TOWERS.has(p.id) or p.id in ["B18", "B20"]):
				var r: float = TOWERS.get(p.id, 16. if p.id == "B18" else 11.) * k
				_disc(img, at, r, Color("191614"))
				_disc(img, at, r * .6, ROOFS[people].lightened(.25))
	img.generate_mipmaps()
	_show.call_deferred(img)


func _show(img: Image) -> void:
	_finish()
	_ground = ImageTexture.create_from_image(img)


## A filled strip on the ground picture, `long` and `wide` in its pixels, lying along `along`.
func _bar(img: Image, at: Vector2, along: Vector2, long: float, wide: float, tone: Color) -> void:
	var across := along.orthogonal()
	for i in range(int(long / .8) + 1):
		var from := at + along * (minf(i * .8, long) - long * .5)
		for j in range(int(wide / .8) + 1):
			var q := Vector2i((from + across * (minf(j * .8, wide) - wide * .5)).floor())
			if q.x >= 0 and q.y >= 0 and q.x < img.get_width() and q.y < img.get_height(): img.set_pixelv(q, tone)


func _disc(img: Image, at: Vector2, r: float, tone: Color) -> void:
	for y in range(int(-r), int(r) + 1):
		var half := sqrt(maxf(r * r - y * y, 0.))
		img.fill_rect(Rect2i(int(at.x - half), int(at.y) + y, int(half * 2.) + 1, 1), tone)


func update(s: Dictionary, delta: float) -> void:
	state = s
	if not visible: return
	_next -= delta
	if _next <= 0.:
		_next = .1
		var wide := _world if mode == 2 else minf(VIEW, _world)
		var at := (Vector2(s.pos) - Vector2(wide, wide) * .5).clamp(Vector2.ZERO, Vector2.ONE * maxf(_world - wide, 0.))
		_win = Rect2(at, Vector2(wide, wide))
		_land.queue_redraw()
		mist.lay(_inner(), _win)
		_marks.queue_redraw()
	_arrow.position = _on(s.pos)
	_arrow.rotation = PI - s.yaw # a greater yaw turns left; at PI he looks north


func _inner() -> Rect2:
	var e := 13. if mode == 1 else 18.
	return Rect2(Vector2(e, e), size - Vector2(e, e) * 2.)


func _on(at: Vector2) -> Vector2:
	var r := _inner()
	return r.position + (at - _win.position) / _win.size * r.size


func _draw_land() -> void:
	if not _ground: return
	var k := _ground.get_width() / _world
	_land.draw_texture_rect_region(_ground, _inner(), Rect2(_win.position * k, _win.size * k))
	var r := _inner() # the frame throws its shadow on the map
	for i in 7:
		var c := Color(0, 0, 0, .34 * (1. - i / 7.))
		_land.draw_rect(Rect2(r.position + Vector2(0, i), Vector2(r.size.x, 1)), c)
		_land.draw_rect(Rect2(r.position + Vector2(i, 0), Vector2(1, r.size.y)), c)


func _dots(all: PackedVector3Array, tone: Color, big: float) -> void:
	var r := _inner().grow(-3.)
	var lines := PackedVector2Array()
	for p in all:
		var w := Vector2(p.x, p.z)
		var at := _on(w)
		if r.has_point(at): lines.append_array([at - Vector2(big * .5, 0), at + Vector2(big * .5, 0)])
	if lines: _marks.draw_multiline(lines, tone, big)


func _draw_marks() -> void:
	if state.is_empty(): return
	var k := 1. if mode == 1 else 1.7
	var r := _inner().grow(-9. * k)
	if Settings.map_own:
		bands.join(_win.size.x / _inner().size.x, k)
		bands.draw(_marks, _on, _inner().grow(-2.), k)
		_dots(own, Color(.62, .80, 1., .55), 2.4 * k)
	if Settings.map_foes: _dots(foes, Color(1., .30, .20, .95 if last else .7), (2.4 if not last else 6.) * k)
	for i in bases.size():
		var at := _on(bases[i]).clamp(r.position, r.end)
		Kit.icon(_marks, Kit.ICONS.tent, at, 19. * k, Kit.TEAM[i].lightened(.25))
	for c: Dictionary in castles:
		var at := _on(c.pos).clamp(r.position, r.end); var under := 42.
		for f: Dictionary in state.flags: # a flag in the keep would cover it
			if _on(f.pos).clamp(r.position, r.end).distance_to(at) < 20. * k:
				at.y -= 22. * k; under = 88.
				break
		_marks.draw_circle(at, 12. * k, Color(.05, .04, .04, .72))
		Kit.icon(_marks, Kit.ICONS.castle, at, 18. * k, Kit.TEAM[c.owner].lightened(.2), false)
		if mode == 2: Kit.text(_marks, Kit.bold, at + Vector2(0, under), c.name, 24, Kit.PAPER, Kit.CENTER, 7)
	for p: Dictionary in sites:
		if p.kind == 3 and p.owner == 0 or p.gone: continue # fetched, or its tower has fallen
		var at := _on(Vector2(p.pos.x, p.pos.z))
		if not r.has_point(at): continue # only flags wait at the rim
		var tone: Color = Color("ffd98a") if p.kind == 3 else Kit.NEUTRAL.lightened(.25) if p.owner < 0 else Kit.TEAM[p.owner].lightened(.3)
		_marks.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -10) * k, at + Vector2(10, 0) * k, at + Vector2(0, 10) * k, at + Vector2(-10, 0) * k]), Color(.05, .04, .04, .8))
		if absf(p.progress) > .02 and absf(p.progress) < .98: _marks.draw_arc(at, 10. * k, -PI / 2, -PI / 2 + TAU * absf(p.progress), 24, Kit.TEAM[0 if p.progress > 0. else 1].lightened(.2), 2. * k, true)
		Kit.icon(_marks, Kit.ICONS[["tent", "shrine", "tower", "gem"][p.kind]], at, 13. * k, tone, false)
	for f: Dictionary in state.flags:
		var at := _on(f.pos)
		var out := not r.has_point(at)
		at = at.clamp(r.position, r.end)
		var tone: Color = Kit.NEUTRAL if f.owner < 0 else Kit.TEAM[f.owner]
		_marks.draw_circle(at, 9.5 * k, Color(.05, .04, .04, .9), true, -1, true)
		_marks.draw_circle(at, 7.8 * k, tone.darkened(.45 if f.owner >= 0 else .5), true, -1, true)
		_marks.draw_arc(at, 8.4 * k, 0, TAU, 24, tone if not out else Color(tone, .5), 1.6 * k, true)
		_marks.draw_string(Kit.title, at + Vector2(-Kit.title.get_string_size(f.name, Kit.LEFT, -1, int(12 * k)).x * .5, 4.4 * k), f.name, Kit.LEFT, -1, int(12 * k), Color.WHITE)
	if Settings.map_own:
		var taken := [Rect2(_on(state.pos) - Vector2(12, 12) * k, Vector2(24, 24) * k)]
		for f: Dictionary in state.flags: taken.append(Rect2(_on(f.pos) - Vector2(9, 9) * k, Vector2(18, 18) * k))
		for c: Dictionary in castles: taken.append(Rect2(_on(c.pos) - Vector2(12, 34) * k, Vector2(24, 46) * k) if mode == 1 else Rect2(_on(c.pos) - Vector2(75, 58), Vector2(150, 116)))
		for p: Dictionary in sites: taken.append(Rect2(_on(Vector2(p.pos.x, p.pos.z)) - Vector2(7, 7) * k, Vector2(14, 14) * k))
		bands.write(_marks, _on, _inner().grow(-4.), k, taken)
	if hero != Vector2.INF and Settings.map_hero: # the crest of his people on a dark disc with a red rim, also from the edge
		var at := _on(hero); var out := not r.has_point(at)
		at = at.clamp(r.position, r.end)
		var s := 15. * k * (1. + .06 * sin(Time.get_ticks_msec() * .006))
		_marks.draw_circle(at, s, Color(.07, .02, .02, .95), true, -1, true)
		_marks.draw_arc(at, s, 0, TAU, 32, Color(1., .28, .16, .6 if out else 1.), 2.2 * k, true)
		var crest: Texture2D = Kit.pic(hero_race, "crest"); var t := crest.get_size(); t *= 1.5 * s / t.y
		_marks.draw_texture_rect(crest, Rect2(at - t * .5, t), false)
	# Directions and what M does.
	Kit.text(_marks, Kit.title, Vector2(size.x * .5, _inner().position.y + 17. * k), "N", int(16 * k), Kit.skin(race).accent, Kit.CENTER, 5)
	Kit.text(_marks, Kit.bold, _inner().end - Vector2(7, 7), "M", int(17 * minf(k, 1.4)), Kit.PAPER, Kit.RIGHT, 5)


func _draw_arrow() -> void:
	var k := 1. if mode == 1 else 1.6
	var cone := PackedVector2Array([Vector2.ZERO, Vector2(-20, -36) * k, Vector2(20, -36) * k])
	_arrow.draw_polygon(cone, [Color(1, .95, .75, .5), Color(1, .95, .75, 0.), Color(1, .95, .75, 0.)])
	var head := PackedVector2Array([Vector2(0, -11), Vector2(8, 9), Vector2(0, 5), Vector2(-8, 9)])
	for i in 4: head[i] *= k
	var big := PackedVector2Array([Vector2(0, -16), Vector2(12, 13), Vector2(0, 8), Vector2(-12, 13)])
	for i in 4: big[i] *= k
	_arrow.draw_colored_polygon(big, Color(.04, .03, .03, .85))
	_arrow.draw_colored_polygon(head, Color("fff3c8"))
