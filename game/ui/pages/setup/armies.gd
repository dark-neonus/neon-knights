extends Control
## The soldiers of both sides, kind by kind. Lies on the menu's stage and changes the Muster it is given.

signal back
signal go

const Kit := preload("res://ui/kit/kit.gd")
const Board := preload("res://ui/kit/board.gd")
const Plaque := preload("res://ui/kit/plaque.gd")
const Rail := preload("res://ui/kit/rail.gd")
const Tick := preload("res://ui/pages/setup/tick.gd")
const Muster := preload("res://ui/pages/setup/muster.gd")
const STEPS := 1000. # of a slider

var muster: Muster
var race := "human"
var races := ["human", "necropolis"] # own and enemy
var rows: Array = [{}, {}]           # side -> kind -> its controls
var side_total: Array[Label] = []
var all_total: Label
var go_button: Button
var warning: Label


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_head()
	for side in 2: _side(side)
	_plaque("sign", "Back", Rect2(40, 962, 320, 100), self, 32).pressed.connect(func() -> void: back.emit())
	go_button = _plaque("sign", "To battle", Rect2(1440, 954, 440, 112), self, 42)
	go_button.pressed.connect(func() -> void: go.emit())
	warning = Kit.label("", 28, Kit.skin(race).light, Kit.bold)
	warning.add_theme_constant_override("outline_size", 8)
	warning.add_theme_color_override("font_outline_color", Kit.INK)
	warning.size = Vector2(1000, 40)
	warning.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_add(warning, Vector2(400, 992), self)
	_refresh()


func _add(c: Control, at: Vector2, on: Control) -> Control:
	on.add_child(c)
	c.position = at
	return c


func _plaque(style: String, caption: String, r: Rect2, on: Control, font_size := 26) -> Button:
	var b: Button = Plaque.make(style, race, caption, r.size)
	b.font_size = font_size
	_add(b, r.position, on)
	return b


func _board(r: Rect2) -> Control:
	var b: Control = Board.new()
	b.race = race
	b.size = r.size
	return _add(b, r.position, self)


func _head() -> void:
	var sheet := _board(Rect2(30, 14, 1860, 192))
	sheet.write("Armies", Vector2(70, 40), 46, Kit.title)
	var equal: Button = _add(Tick.make(race, "Equal armies", muster.equal, 250), Vector2(370, 46), sheet)
	equal.toggled.connect(func(on: bool) -> void:
		muster.set_equal(on)
		_refresh())
	_plaque("token", "Default mix", Rect2(660, 40, 220, 56), sheet).pressed.connect(func() -> void:
		muster.default_mix()
		_refresh())
	sheet.write("Soldiers in all", Vector2(72, 116), 27, Kit.bold)
	for i in Muster.SIZES.size():
		var n: int = Muster.SIZES[i]
		_plaque("token", str(n), Rect2(280 + i * 164, 106, 154, 54), sheet).pressed.connect(func() -> void:
			muster.resize_to(n)
			_refresh())
	all_total = sheet.write("", Vector2(1200, 66), 40, Kit.title)
	all_total.size.x = 580
	all_total.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT


func _side(side: int) -> void:
	var sheet := _board(Rect2(30 + side * 935, 214, 925, 732))
	var crest := TextureRect.new()
	crest.texture = Kit.pic(races[side], "crest")
	crest.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	crest.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	crest.size = Vector2(56, 70)
	_add(crest, Vector2(56, 30), sheet)
	sheet.write("Our army" if side == 0 else "The enemy", Vector2(128, 42), 34, Kit.title)
	var hero: Button = _add(Tick.make(race, "Our hero" if side == 0 else "Enemy hero", muster.heroes[side], 220), Vector2(420, 42), sheet)
	hero.toggled.connect(func(on: bool) -> void: muster.heroes[side] = on)
	var total: Label = sheet.write("", Vector2(620, 46), 32, Kit.title)
	total.size.x = 240
	total.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	side_total.push_back(total)
	var scroll := ScrollContainer.new()
	scroll.name = "list%d" % side
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.size = Vector2(840, 564)
	_add(scroll, Vector2(50, 108), sheet)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	column.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(column)
	for g: Array in UnitGroups.of(Muster.KINDS):
		var title := Kit.label(g[0], 28, Kit.skin(race).ink, Kit.title)
		title.custom_minimum_size = Vector2(820, 40)
		title.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
		column.add_child(title)
		for kind: int in g[1]: column.add_child(_row(side, kind))


func _row(side: int, kind: int) -> Control:
	var people: String = races[side]
	var ink: Color = Kit.skin(race).ink
	var row := Control.new()
	row.custom_minimum_size = Vector2(820, 76)
	row.draw.connect(func() -> void: row.draw_rect(Rect2(0, 75, 816, 1), Color(ink, .25)))
	var use: Button = _add(Tick.make(race, "", false), Vector2(0, 14), row)
	use.toggled.connect(func(on: bool) -> void:
		muster.set_on(side, kind, on)
		_refresh())
	var file := "res://ui/art/skins/%s/unit_%s.jpg" % [people, UnitGroups.id(kind)]
	var face: Texture2D = load(file) if ResourceLoader.exists(file) else null
	var portrait := Control.new()
	portrait.size = Vector2(60, 68)
	portrait.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	portrait.draw.connect(func() -> void:
		var r := Rect2(Vector2.ZERO, portrait.size)
		portrait.draw_rect(r, Color(.035, .03, .032))
		if face: portrait.draw_texture_rect_region(face, r.grow(-2), preload("res://ui/kit/plaque.gd").cover(face, r.grow(-2).size))
		else: Kit.icon(portrait, Kit.ICONS.helmet, r.get_center(), 36, Color(.55, .52, .48), false)
		portrait.draw_rect(r, Color(ink, .8), false, 2))
	_add(portrait, Vector2(48, 4), row)
	var words := Kit.label(Muster.name_of(people, kind), 24, ink, Kit.bold)
	words.size = Vector2(194, 76)
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_theme_constant_override("line_spacing", -6)
	_add(words, Vector2(120, 0), row)
	var rail: HSlider = Rail.new()
	rail.race = race
	rail.scrollable = false # the wheel moves the list
	rail.max_value = STEPS
	rail.step = 1
	rail.custom_minimum_size = Vector2(240, 44)
	rail.size = rail.custom_minimum_size
	_add(rail, Vector2(320, 16), row)
	rail.value_changed.connect(func(v: float) -> void:
		muster.set_count(side, kind, _from_rail(v))
		_refresh(rail))
	var minus := _plaque("token", "−", Rect2(572, 13, 48, 50), row, 32)
	var field := LineEdit.new()
	field.name = "n%d_%d" % [side, kind]
	field.size = Vector2(108, 50)
	field.max_length = 5
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	field.select_all_on_focus = true
	field.add_theme_font_override("font", Kit.bold)
	field.add_theme_font_size_override("font_size", 28)
	for c in ["font_color", "font_uneditable_color", "caret_color"]: field.add_theme_color_override(c, ink)
	for s in ["normal", "focus", "read_only"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Color(1, .97, .88, .1 if s == "read_only" else .34)
		box.border_color = Color(ink, .9 if s == "focus" else .45)
		box.set_border_width_all(3 if s == "focus" else 2)
		box.set_corner_radius_all(5)
		field.add_theme_stylebox_override(s, box)
	_add(field, Vector2(628, 13), row)
	var plus := _plaque("token", "+", Rect2(744, 13, 48, 50), row, 32)
	for pair: Array in [[minus, -1], [plus, 1]]:
		var way: int = pair[1]
		pair[0].pressed.connect(func() -> void:
			var n := muster.count(side, kind)
			muster.set_count(side, kind, n + way * _step(n if way > 0 else n - 1))
			_refresh())
	var typed := func(_s: Variant = null) -> void:
		var s := field.text.strip_edges()
		if field.editable and s.is_valid_int() and s.to_int() != muster.count(side, kind): muster.set_count(side, kind, s.to_int())
		_refresh()
	field.text_submitted.connect(typed)
	field.focus_exited.connect(typed)
	rows[side][kind] = {"use": use, "rail": rail, "minus": minus, "plus": plus, "field": field, "portrait": portrait, "words": words}
	return row


## Small numbers move one by one, large ones faster.
static func _step(n: int) -> int:
	return 1 if n < 20 else 5 if n < 100 else 10 if n < 500 else 50 if n < 2000 else 100


## The slider is finer at the small end.
static func _from_rail(v: float) -> int:
	var n := roundi(pow(v / STEPS, 3.) * Muster.LIMIT)
	return roundi(snappedf(n, _step(n)))


static func _to_rail(n: int) -> float:
	return pow(float(n) / Muster.LIMIT, 1. / 3.) * STEPS


func _refresh(dragged: HSlider = null) -> void:
	for side in 2:
		var locked := muster.equal and side == 1
		for kind: int in rows[side]:
			var r: Dictionary = rows[side][kind]
			var used: bool = muster.on[side][kind] != 0
			r.use.set_pressed_no_signal(used)
			r.use.disabled = locked
			r.use.queue_redraw()
			if r.rail != dragged: r.rail.set_value_no_signal(_to_rail(muster.counts[side][kind]))
			r.rail.editable = not locked
			r.rail.queue_redraw()
			var s := str(muster.counts[side][kind])
			if r.field.text != s: r.field.text = s
			r.field.editable = not locked
			r.minus.disabled = locked or not used
			r.plus.disabled = locked
			for c: Control in [r.rail, r.minus, r.plus, r.field]: c.modulate.a = .45 if locked else 1.
			for c: Control in [r.portrait, r.words]: c.modulate.a = 1. if used else .4
		side_total[side].text = str(muster.total(side))
	all_total.text = "%d of %d" % [muster.in_all(), Muster.LIMIT]
	var empty := muster.total(0) == 0 or muster.total(1) == 0
	go_button.disabled = empty
	go_button.modulate = Color(.55, .55, .55) if empty else Color.WHITE
	warning.text = "Each side needs at least one soldier" if empty else "The limit of %d soldiers is reached" % Muster.LIMIT if muster.in_all() >= Muster.LIMIT else ""
