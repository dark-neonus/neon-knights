extends Control
## Everything the game is made of: a searchable list, the model on a lit ground, and what is known about it.

signal back
signal sounding(on: bool)

const Kit := preload("res://ui/kit/kit.gd")
const Board := preload("res://ui/kit/board.gd")
const Plaque := preload("res://ui/kit/plaque.gd")
const Catalog := preload("res://ui/pages/gallery/catalog.gd")
const Stage := preload("res://ui/pages/gallery/stage.gd")
const SoundBar := preload("res://ui/pages/gallery/sound_bar.gd")
const THUMB := 68

var race := "human"
var items: Array[Dictionary] = []
var shown: Array[Dictionary] = [] # what the filters let through
var current := {}
var kind := "All"
var people := "All"
var search: LineEdit
var list: ItemList
var count: Label
var stage: Stage
var map: TextureRect
var note: Label
var bar: SoundBar
var info: VBoxContainer
var _thumbs := {}       # key -> picture
var _painter: Stage     # paints the pictures of the list, one after another
var _painting := {}
var _frames := 0
var _ink: Color


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_ink = Kit.skin(race).ink
	items = Catalog.build()
	_painter = Stage.new(Vector2i(160, 160), false)
	_painter.still = true
	_painter.visible = false
	add_child(_painter)
	_left()
	_middle()
	_right()
	_filter()
	if shown: show_item(shown[0])


func _board(r: Rect2) -> Control:
	var b: Control = Board.new()
	b.race = race
	b.size = r.size
	b.position = r.position
	add_child(b)
	return b


func _token(caption: String, box: Vector2, font_size := 20) -> Button:
	var b: Button = Plaque.make("token", race, caption, box)
	b.font_size = font_size
	return b


func _left() -> void:
	var sheet := _board(Rect2(20, 20, 510, 1040))
	sheet.write("Gallery", Vector2(64, 34), 44, Kit.title)
	count = sheet.write("", Vector2(300, 52), 22, Kit.bold)
	count.size.x = 160
	count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	search = LineEdit.new()
	search.placeholder_text = "Search by name or ID"
	search.position = Vector2(48, 100)
	search.size = Vector2(414, 48)
	search.clear_button_enabled = true
	search.add_theme_font_size_override("font_size", 24)
	for c in ["font_color", "caret_color", "clear_button_color"]: search.add_theme_color_override(c, _ink)
	search.add_theme_color_override("font_placeholder_color", Color(_ink, .5))
	for s in ["normal", "focus"]: search.add_theme_stylebox_override(s, _box(Color(1, .97, .88, .35), Color(_ink, .9 if s == "focus" else .45)))
	search.text_changed.connect(func(_t: String) -> void: _filter())
	sheet.add_child(search)
	var kinds := ButtonGroup.new()
	var all := ["All"] + Catalog.KINDS
	for i in all.size():
		var b := _token(all[i], Vector2(136, 44))
		b.position = Vector2(48 + i % 3 * 139, 156 + i / 3 * 47)
		b.toggle_mode = true
		b.button_group = kinds
		b.button_pressed = all[i] == kind
		b.pressed.connect(func() -> void:
			kind = all[i]
			_filter())
		sheet.add_child(b)
	var peoples := ButtonGroup.new()
	var names := ["All"] + Catalog.PEOPLE.values()
	var widths := [56, 88, 56, 132, 82]
	var x := 48.
	for i in names.size():
		var b := _token(names[i], Vector2(widths[i], 44), 18)
		b.position = Vector2(x, 352)
		x += widths[i]
		b.toggle_mode = true
		b.button_group = peoples
		b.button_pressed = names[i] == people
		b.pressed.connect(func() -> void:
			people = names[i]
			_filter())
		sheet.add_child(b)
	list = ItemList.new()
	list.position = Vector2(46, 406)
	list.size = Vector2(420, 576)
	list.fixed_icon_size = Vector2i(THUMB, THUMB)
	list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	list.add_theme_font_override("font", Kit.bold)
	list.add_theme_font_size_override("font_size", 21)
	for c in ["font_color", "font_hovered_color", "font_selected_color", "font_hovered_selected_color"]: list.add_theme_color_override(c, _ink)
	list.add_theme_constant_override("v_separation", 6)
	list.add_theme_constant_override("h_separation", 10)
	for s in ["panel", "focus", "cursor", "cursor_unfocused"]: list.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	for s in ["hovered", "selected", "selected_focus", "hovered_selected", "hovered_selected_focus"]:
		list.add_theme_stylebox_override(s, _box(Color(1, .9, .65, .25) if s == "hovered" else Color(Kit.skin(race).accent, .55), Color(_ink, .0 if s == "hovered" else .7)))
	list.item_selected.connect(func(i: int) -> void: show_item(shown[i]))
	sheet.add_child(list)


func _box(fill: Color, rim: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = rim
	box.set_border_width_all(2)
	box.set_corner_radius_all(5)
	box.content_margin_left = 8
	box.content_margin_right = 8
	return box


func _middle() -> void:
	var back_of := ColorRect.new()
	back_of.color = Color(.05, .045, .05)
	back_of.position = Vector2(546, 20)
	back_of.size = Vector2(828, 896)
	add_child(back_of)
	stage = Stage.new(Vector2i(1230, 1332))
	stage.position = Vector2(550, 24)
	stage.size = Vector2(820, 888)
	add_child(stage)
	map = TextureRect.new()
	map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	map.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	map.position = stage.position
	map.size = stage.size
	add_child(map)
	note = Kit.label("", 30, Kit.PAPER, Kit.title)
	note.position = stage.position + Vector2(40, 340)
	note.size = Vector2(740, 200)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(note)
	bar = SoundBar.new()
	bar.race = race
	bar.position = Vector2(546, 930)
	bar.size = Vector2(828, 130)
	bar.sounding.connect(func(on: bool) -> void: sounding.emit(on))
	add_child(bar)


func _right() -> void:
	var sheet := _board(Rect2(1390, 20, 510, 930))
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.position = Vector2(48, 40)
	scroll.size = Vector2(424, 850)
	sheet.add_child(scroll)
	info = VBoxContainer.new()
	info.custom_minimum_size.x = 408
	info.add_theme_constant_override("separation", 8)
	scroll.add_child(info)
	var leave: Button = Plaque.make("sign", race, "Back", Vector2(320, 100))
	leave.font_size = 32
	leave.position = Vector2(1485, 960)
	leave.pressed.connect(func() -> void: back.emit())
	add_child(leave)


func _filter() -> void:
	var words := search.text.strip_edges().to_lower()
	shown.clear()
	list.clear()
	for it in items:
		if kind != "All" and it.kind != kind or people != "All" and Catalog.PEOPLE[it.people] != people: continue
		if words and not words in (it.id + " " + it.name).to_lower(): continue
		shown.push_back(it)
		var i := list.add_item(it.name, _thumbs.get(_key(it), _plain(it)))
		list.set_item_tooltip(i, "%s  %s" % [it.id, it.name])
	count.text = "%d" % shown.size()
	list.get_v_scroll_bar().value = 0


func _key(it: Dictionary) -> String:
	return it.kind + "/" + it.id


## What stands in the list until the model has been painted; sounds keep it.
func _plain(it: Dictionary) -> Texture2D:
	return Kit.ICONS.banner if it.kind == "Music" else Kit.ICONS.skull if it.kind == "Voices" else Kit.ICONS.shield if it.kind == "Effects" else Kit.ICONS.helmet


func show_item(it: Dictionary) -> void:
	current = it
	var sound: bool = it.kind in ["Music", "Effects", "Voices"]
	stage.visible = not sound and it.kind != "Maps"
	stage.run(stage.visible)
	map.visible = it.kind == "Maps"
	note.visible = sound
	if it.kind == "Maps": map.texture = load(it.image)
	elif sound:
		note.text = it.name
		bar.play(it)
	else: stage.put(it)
	_tell()


func _text(s: String, font_size := 22, font: Font = null) -> Label:
	var l := Kit.label(s, font_size, _ink, font if font else Kit.body)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 408
	info.add_child(l)
	return l


## A heading and a row of buttons that wraps. Entries: [caption, pressed, action].
func _row(heading: String, entries: Array) -> void:
	_text(heading, 22, Kit.title)
	var flow := HFlowContainer.new()
	flow.custom_minimum_size.x = 408
	flow.add_theme_constant_override("h_separation", 2)
	flow.add_theme_constant_override("v_separation", 2)
	info.add_child(flow)
	for e: Array in entries:
		var w := maxf(80., Kit.bold.get_string_size(e[0], Kit.LEFT, -1, 19).x + 34)
		var b := _token(e[0], Vector2(w, 42), 19)
		b.toggle_mode = e[1] != null
		if b.toggle_mode: b.button_pressed = e[1]
		b.pressed.connect(e[2])
		flow.add_child(b)


## Everything on the right about the item shown, with its controls.
func _tell() -> void:
	for c in info.get_children():
		info.remove_child(c)
		c.queue_free()
	var it := current
	var meta: Dictionary = it.meta
	var model: bool = stage.visible
	_text(it.name, 30, Kit.title)
	var lines := ["ID  %s" % it.id, "%s, %s" % [Catalog.PEOPLE[it.people], it.kind.to_lower()]]
	if model:
		var tris: Variant = meta.get("tris_by_state", {}).get(stage.state)
		lines.push_back("%d triangles" % (int(tris) if tris != null else stage.triangles()))
		var s: Vector3 = stage.size_of()
		if meta.has("size"): s = Vector3(meta.size[0], meta.size[1], meta.size[2])
		lines.push_back("%.1f × %.1f × %.1f m (wide, high, deep)" % [s.x, s.y, s.z])
	if meta.has("hp"): lines.push_back("%d hit points" % meta.hp)
	if meta.has("seconds"): lines.push_back("%.1f seconds" % meta.seconds)
	if meta.has("mood"): lines.push_back("%s, %s" % [meta.voice, meta.mood.to_lower()])
	_text("\n".join(lines))
	_text("Source and licence: %s" % meta.get("source", "Generated"), 19)
	if not model: return
	if it.kind in ["Buildings", "Machines"]:
		var states: Array = []
		for s: String in ["intact", "damaged", "rubble"]:
			states.push_back([s.capitalize(), stage.state == s, func() -> void:
				stage.set_state(s)
				_tell.call_deferred()])
		states.push_back(["Break", null, func() -> void:
			stage.smash()
			_tell.call_deferred()])
		_row("State", states)
	if it.kind == "Units":
		var groups := {}
		for m: Array in stage.moves():
			var name: String = m[1]
			if not groups.has(m[0]): groups[m[0]] = []
			groups[m[0]].push_back([RegEx.create_from_string("^u\\d+b?_").sub(name, "").replace("_", " "), stage.clip == name, func() -> void:
				stage.play(name)
				_tell.call_deferred()])
		for g: String in ["Move", "Attack", "Hit", "Death"]:
			if groups.has(g): _row(g, groups[g])
		var speeds: Array = []
		for v: float in [1.0, .25]:
			speeds.push_back(["%sx" % v if v < 1. else "1x", stage.speed == v, func() -> void:
				stage.speed = v
				_tell.call_deferred()])
		_row("Speed", speeds)
		if not stage.is_beast():
			var lods: Array = []
			for i in 3:
				lods.push_back(["LOD%d" % i, stage.lod == i, func() -> void:
					stage.lod = i
					stage.put(current, true)
					_tell.call_deferred()])
			_row("Detail", lods)
	if it.kind != "Props":
		var teams: Array = []
		for name: String in Stage.TEAMS:
			teams.push_back([name, stage.team == name, func() -> void:
				stage.set_team(name)
				_tell.call_deferred()])
		_row("Team", teams)
	if it.kind == "Units": _voices(it.id)


## The sounds that belong to a unit.
func _voices(id: String) -> void:
	var groups := {}
	for s in items:
		if not id in s.meta.get("units", []): continue
		var group: String = s.meta.get("voice", "Sounds")
		if not groups.has(group): groups[group] = []
		var caption: String = s.meta.mood.to_lower() if s.meta.has("mood") else s.name
		var n: int = groups[group].filter(func(e: Array) -> bool: return e[0].begins_with(caption)).size()
		if n: caption += " %d" % (n + 1)
		var sound := s
		groups[group].push_back([caption, null, func() -> void: bar.play(sound)])
	for g: String in groups: _row(g, groups[g])


## Paints the pictures of the rows in view, one at a time.
func _process(_delta: float) -> void:
	if _painting:
		_frames -= 1
		if _frames > 0: return
		var img := _painter.picture()
		_thumbs[_key(_painting)] = ImageTexture.create_from_image(img) if img else _plain(_painting)
		var i := shown.find(_painting)
		if i >= 0: list.set_item_icon(i, _thumbs[_key(_painting)])
		_painting = {}
		_painter.run(false)
		return
	if shown.is_empty(): return
	var from := maxi(list.get_item_at_position(Vector2(40, 8)), 0)
	for i in range(from, mini(from + 9, shown.size())):
		var it := shown[i]
		if it.kind in ["Music", "Effects", "Voices"] or _thumbs.has(_key(it)): continue
		var face := "res://ui/art/skins/%s/unit_%s.jpg" % [Assets.RACES[it.people], it.id.substr(2)]
		if it.kind == "Maps" or it.kind == "Units" and ResourceLoader.exists(face):
			_thumbs[_key(it)] = load(it.image if it.kind == "Maps" else face)
			list.set_item_icon(i, _thumbs[_key(it)])
			continue
		_painting = it
		_frames = 3
		_painter.run(true)
		_painter.put(it)
		return


func _exit_tree() -> void:
	CastleView._scenes.clear()
	CastleView._mats.clear()
