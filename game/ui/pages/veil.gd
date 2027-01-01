extends Control
## Base of the full-screen pages: dark painted edges over the battle, a centred 1920x1080 stage, one skin.

const Kit := preload("res://ui/kit/kit.gd")
const Plaque := preload("res://ui/kit/plaque.gd")
const Rail := preload("res://ui/kit/rail.gd")
const Board := preload("res://ui/kit/board.gd")
const Cfg := preload("res://profile/settings.gd")
const SaveRow := preload("res://ui/kit/save_row.gd")

var race := "human"
var stage: Control


func _ready() -> void:
	Kit.fit(self)
	Cfg.load()
	theme = Kit.theme()
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	resized.connect(_center)
	_start()
	if get_tree().current_scene == self and name != &"Menu": add_child(load("res://tests/ui_demo.gd").new())


func _start() -> void: pass


func _set_race(new_race: String) -> void:
	race = new_race if Kit.SKINS.has(new_race) else "human"


## Empties the page for a new skin or new data.
func _clear(shade := true) -> void:
	for c in get_children():
		if c is Control:
			remove_child(c)
			c.queue_free()
	if shade:
		var dark := ColorRect.new()
		dark.material = Kit.shader("veil")
		add_child(dark)
		dark.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	stage = Control.new()
	stage.mouse_filter = MOUSE_FILTER_PASS
	add_child(stage)
	_center()


func _center() -> void:
	if stage: stage.position = ((size - Vector2(1920, 1080)) * .5).round()


## Later, and only if the page has not been rebuilt until then.
func _focus(c: Control) -> void:
	_focus_now.call_deferred(c.get_instance_id())


func _focus_now(id: int) -> void:
	var c := instance_from_id(id) as Control
	if c and c.is_visible_in_tree(): c.grab_focus()


func _put(c: Control, at: Vector2, on: Control = null) -> Control:
	(on if on else stage).add_child(c)
	c.position = at
	return c


func _button(style: String, caption: String, r: Rect2, action: Callable, font_size := 24, on: Control = null, pic: Texture2D = null) -> Button:
	var b: Button = Plaque.make(style, race, caption, r.size, pic)
	b.font_size = font_size
	if action.is_valid(): b.pressed.connect(action)
	_put(b, r.position, on)
	return b


func _rail(r: Rect2, low: float, high: float, step: float, value: float, on: Control) -> HSlider:
	var s: HSlider = Rail.new()
	s.race = race
	s.min_value = low
	s.max_value = high
	s.step = step
	s.value = value
	s.size = r.size
	_put(s, r.position, on)
	return s


func _board(r: Rect2) -> Control:
	var b: Control = Board.new()
	b.race = race
	b.size = r.size
	_put(b, r.position)
	return b


## The backing of one group of soldiers: a dark plate with a thin frame, its name set into the upper edge; the hero's in gold.
func _panel(r: Rect2, title: String, font_size: int, on: Control = null) -> void:
	var c := Control.new()
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(func() -> void:
		var skin := Kit.skin(race)
		var tone: Color = Kit.GOLD if title == "Hero" else skin.accent
		c.draw_rect(Rect2(Vector2.ZERO, r.size), Color(.035, .028, .03, .82))
		c.draw_rect(Rect2(Vector2.ZERO, r.size), Color(tone, .85), false, 2.)
		var size_now := font_size
		while size_now > 14 and Kit.title.get_string_size(title, Kit.LEFT, -1, size_now).x > r.size.x - 34: size_now -= 1
		var w := Kit.title.get_string_size(title, Kit.LEFT, -1, size_now).x
		c.draw_rect(Rect2((r.size.x - w) * .5 - 8, -size_now * .5 - 1, w + 16, size_now + 2), Color(.035, .028, .03))
		Kit.text(c, Kit.title, Vector2(r.size.x * .5, size_now * .36), title, size_now, Kit.GOLD if title == "Hero" else skin.light, Kit.CENTER, 4))
	c.size = r.size
	_put(c, r.position, on)


## Rows of the settings on a sheet of paper; used by the main menu and the pause.
func _settings(at: Vector2, back: Callable) -> void:
	var sheet := _board(Rect2(at, Vector2(900, 860)))
	sheet.write("Settings", Vector2(80, 48), 46, Kit.title)
	var rows := [["sensitivity", "Mouse speed", .05], ["fov", "Field of view", 1.], ["master", "All sound", .01], ["music", "Music", .01],
		["effects", "Battle sounds", .01], ["voices", "Voices", .01], ["shake", "Impact", .01], ["autosave", "Save by itself", 30.]]
	var y := 106.
	var first: Control
	for r: Array in rows:
		sheet.write(r[1], Vector2(80, y), 27, Kit.bold)
		var lim: Array = Cfg.LIMITS[r[0]]
		var s := _rail(Rect2(330, y - 4, 390, 44), lim[0], lim[1], r[2], Cfg.read(r[0]), sheet)
		var shown: Label = sheet.write("", Vector2(740, y), 27, Kit.bold)
		var show_value := func(v: float) -> void: shown.text = "%.2f" % v if r[0] == "sensitivity" else "%d°" % v if r[0] == "fov" else ("Never" if v < 1. else "30 s" if v < 60. else "%d min" % int(v / 60.) if int(v) % 60 == 0 else "%.1f min" % (v / 60.)) if r[0] == "autosave" else "%d%%" % roundi(v * 100.)
		show_value.call(s.value)
		s.value_changed.connect(func(v: float) -> void:
			Cfg.write(r[0], v)
			show_value.call(v)
			Cfg.apply())
		if r[0] == "autosave": s.tooltip_text = "How often a battle is saved without your doing. The last ten are kept. Far left: never"
		if not first: first = s
		y += 33.
	sheet.write("Enemy", Vector2(80, y + 10), 27, Kit.bold)
	var foes := ButtonGroup.new()
	for q in 5:
		var b := _button("token", ["Green", "Easy", "Medium", "Hard", "Deadly"][q], Rect2(330 + q * 99, y, 95, 54), func() -> void: Cfg.write("difficulty", q + 1), 20, sheet)
		b.tooltip_text = "Changes how fast, how far and how precisely the enemy fights, not how cleverly"
		b.toggle_mode = true
		b.button_group = foes
		b.button_pressed = Cfg.difficulty == q + 1
	y += 50.
	sheet.write("Picture quality", Vector2(80, y + 10), 27, Kit.bold)
	var group := ButtonGroup.new()
	for q in 3:
		var b := _button("token", ["Low", "Medium", "High"][q], Rect2(330 + q * 162, y, 154, 54), func() -> void: Cfg.write("quality", q), 25, sheet)
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = Cfg.quality == q
	y += 50.
	sheet.write("Whole screen", Vector2(80, y + 10), 27, Kit.bold)
	var full := _button("token", "On" if Cfg.fullscreen else "Off", Rect2(330, y, 154, 54), Callable(), 25, sheet)
	full.toggle_mode = true
	full.button_pressed = Cfg.fullscreen
	full.toggled.connect(func(on: bool) -> void:
		full.caption = "On" if on else "Off"
		Cfg.write("fullscreen", on)
		Cfg.apply())
	sheet.write("Old weather look", Vector2(505, y + 10), 27, Kit.bold)
	var old := _button("token", "On" if Cfg.old_weather else "Off", Rect2(715, y, 110, 54), Callable(), 25, sheet)
	old.toggle_mode = true
	old.button_pressed = Cfg.old_weather
	old.toggled.connect(func(on: bool) -> void:
		old.caption = "On" if on else "Off"
		Cfg.write("old_weather", on))
	y += 50.
	sheet.write("Marks above soldiers", Vector2(80, y + 10), 27, Kit.bold)
	var marks := _button("token", "On" if Cfg.marks else "Off", Rect2(370, y, 114, 54), Callable(), 25, sheet)
	marks.toggle_mode = true
	marks.button_pressed = Cfg.marks
	marks.toggled.connect(func(on: bool) -> void:
		marks.caption = "On" if on else "Off"
		Cfg.write("marks", on))
	sheet.write("Cheats", Vector2(505, y + 10), 27, Kit.bold)
	var cheats := _button("token", "On" if Cfg.cheats else "Off", Rect2(715, y, 110, 54), Callable(), 25, sheet)
	cheats.toggle_mode = true
	cheats.button_pressed = Cfg.cheats
	cheats.toggled.connect(func(on: bool) -> void:
		cheats.caption = "On" if on else "Off"
		Cfg.write("cheats", on)
		Skills.load())
	y += 50.
	sheet.write("Blood", Vector2(80, y + 10), 27, Kit.bold)
	var blood := _button("token", "On" if Cfg.blood else "Off", Rect2(370, y, 114, 54), Callable(), 25, sheet)
	blood.toggle_mode = true
	blood.button_pressed = Cfg.blood
	blood.toggled.connect(func(on: bool) -> void:
		blood.caption = "On" if on else "Off"
		Cfg.write("blood", on))
	const LIMITS := ["Screen", "60", "No limit"]
	sheet.write("Frame limit", Vector2(505, y + 10), 27, Kit.bold)
	var frames := _button("token", LIMITS[Cfg.frames], Rect2(715, y, 110, 54), Callable(), 22, sheet)
	frames.tooltip_text = "Screen: as many frames a second as your screen can show, so the computer rests when there is little to do"
	frames.pressed.connect(func() -> void:
		Cfg.write("frames", (Cfg.frames + 1) % 3)
		frames.caption = LIMITS[Cfg.frames])
	y += 50.
	sheet.write("Running with Shift", Vector2(80, y + 10), 27, Kit.bold)
	var run := _button("token", "Switch" if Cfg.run_toggle else "Hold", Rect2(370, y, 114, 54), Callable(), 22, sheet)
	run.tooltip_text = "Switch: press once to run, again to walk. Hold: run while it is held"
	run.pressed.connect(func() -> void:
		Cfg.write("run_toggle", not Cfg.run_toggle)
		run.caption = "Switch" if Cfg.run_toggle else "Hold")
	sheet.write("Look for updates", Vector2(505, y + 10), 27, Kit.bold)
	var news := _button("token", "On" if Cfg.updates else "Off", Rect2(715, y, 110, 54), Callable(), 25, sheet)
	news.toggle_mode = true
	news.button_pressed = Cfg.updates
	news.toggled.connect(func(on: bool) -> void:
		news.caption = "On" if on else "Off"
		Cfg.write("updates", on))
	y += 50.
	sheet.write("Focus on enemies", Vector2(80, y + 10), 27, Kit.bold)
	var focus := _button("token", "On" if Cfg.focus else "Off", Rect2(370, y, 114, 54), Callable(), 25, sheet)
	focus.tooltip_text = "The picture leans a little towards the enemies you look at"
	focus.toggle_mode = true
	focus.button_pressed = Cfg.focus
	focus.toggled.connect(func(on: bool) -> void:
		focus.caption = "On" if on else "Off"
		Cfg.write("focus", on))
	var always: bool = preload("res://battle/footprint.gd").home() != ""
	sheet.write("Record battles", Vector2(505, y + 10), 27, Kit.bold)
	var tape := _button("token", "On" if Cfg.record or always else "Off", Rect2(715, y, 110, 54), Callable(), 25, sheet)
	tape.tooltip_text = "Keeps what happened in every battle in a file on this computer, to look at it later. Nothing is sent." + (" Always on here: there is a folder analytics.local." if always else "")
	tape.disabled = always
	tape.toggle_mode = true
	tape.button_pressed = Cfg.record or always
	tape.toggled.connect(func(on: bool) -> void:
		tape.caption = "On" if on else "Off"
		Cfg.write("record", on))
	y += 50.
	sheet.write("Speed shown in", Vector2(80, y + 10), 27, Kit.bold)
	var unit := _button("token", "m/s" if Cfg.metres else "km/h", Rect2(370, y, 114, 54), Callable(), 25, sheet)
	unit.tooltip_text = "The number on the dial beside your health"
	unit.pressed.connect(func() -> void:
		Cfg.write("metres", not Cfg.metres)
		unit.caption = "m/s" if Cfg.metres else "km/h")
	y += 50.
	sheet.write("Map", Vector2(80, y + 10), 27, Kit.bold)
	for r: Array in [["map_small", "Shown", 145, 130], ["map_own", "Ours", 278, 112], ["map_foes", "Enemies", 393, 150], ["map_hero", "Enemy hero", 546, 182], ["map_fog", "Fog", 736, 100]]:
		var t: Button = load("res://ui/pages/setup/tick.gd").make(race, r[1], Cfg.read(r[0]), r[3])
		if r[0] == "map_small": t.tooltip_text = "The small map in the corner. Without it, M still opens the large one"
		_put(t, Vector2(r[2], y + 4), sheet)
		t.toggled.connect(func(on: bool) -> void: Cfg.write(r[0], on))
	_button("sign", "Back", Rect2(at + Vector2(290, 850), Vector2(320, 107)), back, 32)
	sheet.tree_exiting.connect(Cfg.save)
	_focus(first)


## All keys on one sheet; used by the main menu, the pause and F1.
func _skills(back: Callable) -> void:
	var t := preload("res://ui/pages/tree.gd").new()
	t.race = race
	_put(t, Vector2.ZERO)
	_button("sign", "Forget all", Rect2(1280, 880, 290, 130), Skills.forget, 28)
	_focus(_button("sign", "Back", Rect2(1590, 880, 290, 130), back, 32))


## How a battle works, see guide.gd. Used by the main menu and the pause.
func _guide(back: Callable) -> void:
	var g: Control = preload("res://ui/pages/guide.gd").new()
	g.race = race; g.size = Vector2(1760, 900)
	_put(g, Vector2(80, 20))
	_focus(_button("sign", "Back", Rect2(800, 930, 320, 107), back, 32))


func _controls(back: Callable) -> void:
	var sheet := _board(Rect2(210, 30, 1500, 890))
	sheet.write("Controls", Vector2(80, 44), 46, Kit.title)
	var light: Color = Kit.skin(race).ink
	var at := [Vector2(80, 126), Vector2(780, 126)]
	for i in Kit.KEYS.size():
		var part: Array = Kit.KEYS[i]
		var column := int(i == 0 or i == 1 or i == 2) - 1
		column = 0 if column == 0 else 1
		var p: Vector2 = at[column]
		sheet.write(part[0], p, 31, Kit.title)
		p.y += 40
		for line: Array in part[1]:
			var cap := Label.new()
			cap.text = line[0]
			cap.position = p
			cap.size = Vector2(158, 31)
			cap.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			cap.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			cap.add_theme_font_override("font", Kit.bold)
			cap.add_theme_font_size_override("font_size", 21)
			cap.add_theme_color_override("font_color", light)
			var box := StyleBoxFlat.new() # a key cap: lit from the upper left, resting on its shadow
			box.bg_color = Color(1, .97, .88, .30)
			box.border_color = Color(light, .75)
			box.set_border_width_all(1)
			box.border_width_bottom = 4
			box.set_corner_radius_all(6)
			box.shadow_color = Color(0, 0, 0, .25)
			box.shadow_size = 3
			box.shadow_offset = Vector2(2, 3)
			cap.add_theme_stylebox_override("normal", box)
			sheet.add_child(cap)
			var tell: Label = sheet.write(line[1], p + Vector2(178, 2), 24, Kit.body)
			tell.size = Vector2(440, 30)
			tell.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			tell.add_theme_constant_override("line_spacing", -4)
			p.y += 36 if line[1].length() < 54 else 54
		at[column] = p + Vector2(0, 10)
	_focus(_button("sign", "Back", Rect2(800, 925, 320, 107), back, 32))


## List of all saved battles; a click goes on with one. Used by the main menu and the pause.
func _saves(back: Callable, pick: Callable) -> void:
	var sheet := _board(Rect2(330, 40, 1260, 860))
	sheet.write("Saved battles", Vector2(80, 48), 46, Kit.title)
	var all := Saves.list()
	var count: Label = sheet.write("", Vector2(780, 66), 26, Kit.bold)
	count.size.x = 400
	count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var tell := func(n: int) -> void: count.text = "None yet. F5 saves a battle." if n == 0 else "1 battle" if n == 1 else "%d battles" % n
	tell.call(all.size())
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.size = Vector2(1130, 670)
	_put(scroll, Vector2(66, 120), sheet)
	var pad := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]: pad.add_theme_constant_override("margin_" + side, 14)
	scroll.add_child(pad)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	pad.add_child(column)
	var look := func(_v := 0.) -> void:
		for line in column.get_children(): line.get_child(0).look(scroll.get_global_rect())
	var leave := _button("sign", "Back", Rect2(800, 905, 320, 107), back, 32)
	for about: Dictionary in all:
		var line := HBoxContainer.new()
		line.add_theme_constant_override("separation", 12)
		var row: Button = SaveRow.new()
		row.race = race
		row.about = about
		row.custom_minimum_size = Vector2(950, 122)
		row.disabled = about.has("bad")
		row.pressed.connect(func() -> void: pick.call(about.file))
		line.add_child(row)
		var drop: Button = Plaque.make("token", race, "Delete", Vector2(130, 56))
		drop.size_flags_vertical = SIZE_SHRINK_CENTER
		drop.focus_exited.connect(func() -> void:
			drop.caption = "Delete"
			drop.queue_redraw())
		drop.pressed.connect(func() -> void:
			if drop.caption == "Delete": # the second press does it
				drop.caption = "Sure?"
				drop.queue_redraw()
				return
			Saves.remove(about.file)
			var i := line.get_index()
			column.remove_child(line)
			line.queue_free()
			tell.call(column.get_child_count())
			_focus(leave if column.get_child_count() == 0 else column.get_child(mini(i, column.get_child_count() - 1)).get_child(0))
			look.call_deferred())
		line.add_child(drop)
		column.add_child(line)
	scroll.get_v_scroll_bar().value_changed.connect(look)
	get_tree().process_frame.connect(func() -> void: if is_instance_valid(scroll): look.call(), CONNECT_ONE_SHOT)
	_focus(column.get_child(0).get_child(0) if not all.is_empty() else leave)
