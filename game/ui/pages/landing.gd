extends Control
## The land on the page of the fallen: where men stand now, where he fell, and the places where he can come back, to be clicked on.

signal picked(point: int)

const Kit := preload("res://ui/kit/kit.gd")
const WIDE := 54. # of a place

var race := "human"
var point := 0
var _points: Array = []  # {name, owner, at}, at in metres
var _land := {}          # ground, world, own, foes, fell
var _marks: Array[Button] = []


func _init() -> void:
	clip_contents = true
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## New state of the battle; the places themselves are made only once.
func show_land(points: Array, land: Dictionary) -> void:
	_points = points; _land = land
	while _marks.size() < points.size(): _marks.append(_mark(_marks.size()))
	var at := _spread()
	for i in points.size():
		var b := _marks[i]; var ours: bool = points[i].owner == 0
		b.position = at[i] - Vector2(WIDE, WIDE) * .5
		if b.disabled == ours:
			b.disabled = not ours; b.mouse_default_cursor_shape = CURSOR_POINTING_HAND if ours else CURSOR_ARROW
			b.tooltip_text = points[i].name if ours else points[i].name + ": not in our hands"
		b.queue_redraw()
	queue_redraw()


## Places on the picture. What lies too close together moves apart, so that each can be clicked.
func _spread() -> PackedVector2Array:
	var at := PackedVector2Array(); var k: float = size.x / maxf(_land.get("world", 1.), 1.)
	for p: Dictionary in _points: at.append(p.at * k)
	for turn in 12:
		for i in at.size():
			for j in i:
				var off := at[i] - at[j]
				if off.length() >= WIDE + 4.: continue
				var way := (off.normalized() if off.length() > 1. else Vector2.DOWN) * (WIDE + 4. - off.length()) * .5
				at[i] += way; at[j] -= way
			at[i] = at[i].clamp(Vector2.ONE * (WIDE * .5 + 6.), size - Vector2.ONE * (WIDE * .5 + 6.))
	return at


func _mark(i: int) -> Button:
	var b := Button.new(); b.name = "Point%d" % i; b.size = Vector2(WIDE, WIDE); b.flat = true; b.disabled = true
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	b.tooltip_text = _points[i].name + ": not in our hands"
	b.pressed.connect(func() -> void: Kit.click(self); picked.emit(i))
	for s: Signal in [b.mouse_entered, b.mouse_exited, b.focus_entered, b.focus_exited]: s.connect(b.queue_redraw)
	b.draw.connect(func() -> void:
		var mid := Vector2(WIDE, WIDE) * .5; var owner: int = _points[i].owner; var on := i == point; var hot := b.is_hovered() or b.has_focus()
		var tone: Color = Kit.NEUTRAL if owner < 0 else Kit.TEAM[owner]
		if on: b.draw_circle(mid, 26., Color(Kit.skin(race).accent, .95), true, -1, true)
		b.draw_circle(mid, 22.5, Color(.05, .04, .04, .95), true, -1, true)
		b.draw_circle(mid, 19.5, tone.darkened(.5 if owner else .1 if on else .25 if hot else .42), true, -1, true)
		b.draw_arc(mid, 20.5, 0, TAU, 40, Color(tone.lightened(.3 if hot and owner == 0 else 0.), 1. if owner == 0 else .6), 2.5, true)
		if i == 0: Kit.icon(b, Kit.ICONS.tent, mid, 28., Color.WHITE)
		else: Kit.text(b, Kit.title, mid + Vector2(0, 9), _points[i].name.right(1), 25, Color.WHITE if owner == 0 else Color(1, 1, 1, .55), Kit.CENTER, 4))
	add_child(b)
	return b


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size); var k: float = size.x / maxf(_land.get("world", 1.), 1.); var ground: Texture2D = _land.get("ground")
	if ground: draw_texture_rect(ground, r, false, Color(.86, .86, .86))
	else: draw_rect(r, Color(.16, .15, .13))
	for side: Array in [["own", Color(.62, .80, 1., .7)], ["foes", Color(1., .30, .20, .8)]]:
		var lines := PackedVector2Array()
		for p: Vector3 in _land.get(side[0], PackedVector3Array()): lines.append_array([Vector2(p.x * k - 1.3, p.z * k), Vector2(p.x * k + 1.3, p.z * k)])
		if lines: draw_multiline(lines, side[1], 2.6)
	var fell: Vector2 = _land.get("fell", Vector2.INF)
	if fell != Vector2.INF:
		for w: float in [7., 3.]:
			var tone := Color(.05, .02, .02) if w > 5. else Color("ffe27a")
			draw_line(fell * k - Vector2(8, 8), fell * k + Vector2(8, 8), tone, w, true); draw_line(fell * k + Vector2(-8, 8), fell * k + Vector2(8, -8), tone, w, true)
	draw_rect(r, Color(.05, .04, .04), false, 5.)
