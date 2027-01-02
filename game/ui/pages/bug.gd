extends "veil.gd"
## The page of a bug report: the picture of the moment, a field for words, a cross to throw it away, a large button to keep it.

signal kept(text: String)
signal dropped

const PICTURE := Rect2(352, 34, 1216, 684)

var field: TextEdit


func open(shot: Image, people: String) -> void:
	process_mode = PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); _set_race(people); _clear()
	var dark := ColorRect.new(); dark.color = Color(0, 0, 0, .55); dark.size = Vector2(3840, 2160); _put(dark, Vector2(-960, -540))
	var tone: Color = Kit.skin(race).accent
	var pic := TextureRect.new(); pic.texture = ImageTexture.create_from_image(shot); pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.size = PICTURE.size; _put(pic, PICTURE.position)
	var rim := Control.new(); rim.mouse_filter = MOUSE_FILTER_IGNORE; rim.size = PICTURE.size; _put(rim, PICTURE.position)
	rim.draw.connect(func() -> void:
		rim.draw_rect(Rect2(Vector2.ZERO, rim.size).grow(4), Color(.05, .04, .04), false, 8.); rim.draw_rect(Rect2(Vector2.ZERO, rim.size).grow(4), tone, false, 2.))
	field = TextEdit.new(); field.name = "Words"; field.placeholder_text = "What is wrong here?"; field.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	for s: String in ["normal", "focus"]:
		var box := StyleBoxFlat.new(); box.bg_color = Color(.045, .038, .04, .96); box.border_color = Color(tone, .9 if s == "focus" else .5); box.set_border_width_all(2); box.set_corner_radius_all(4); box.set_content_margin_all(16)
		field.add_theme_stylebox_override(s, box)
	field.add_theme_font_override("font", Kit.body); field.add_theme_font_size_override("font_size", 28)
	field.add_theme_color_override("font_color", Kit.PAPER); field.add_theme_color_override("font_placeholder_color", Color(Kit.PAPER, .45)); field.add_theme_color_override("caret_color", tone)
	field.size = Vector2(PICTURE.size.x, 172); _put(field, Vector2(PICTURE.position.x, 744))
	_button("sign", "Save the report", Rect2(730, 924, 460, 140), func() -> void: kept.emit(field.text.strip_edges()), 36).name = "Keep"
	_put(_cross(), Vector2(PICTURE.end.x - 30, PICTURE.position.y - 28))
	_focus(field)


func _cross() -> Button:
	var b := Button.new(); b.name = "Drop"; b.size = Vector2(58, 58); b.flat = true; b.focus_mode = FOCUS_NONE; b.tooltip_text = "Throw it away"
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	b.mouse_entered.connect(b.queue_redraw); b.mouse_exited.connect(b.queue_redraw)
	b.pressed.connect(func() -> void: Kit.click(self); dropped.emit())
	b.draw.connect(func() -> void:
		var mid := b.size * .5; var tone: Color = Kit.skin(race).accent
		b.draw_circle(mid, 27, tone, true, -1, true); b.draw_circle(mid, 25, Color(.32, .08, .06) if b.is_hovered() else Color(.07, .055, .055), true, -1, true)
		for s: float in [-1., 1.]: b.draw_line(mid + Vector2(-10, -10 * s), mid + Vector2(10, 10 * s), Kit.PAPER, 4., true))
	return b


func _input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed and not e.echo): return
	if e.physical_keycode == KEY_ESCAPE: # words already written are not lost by one key
		get_viewport().set_input_as_handled()
		if field.text.strip_edges() == "": dropped.emit()
	elif e.physical_keycode in [KEY_ENTER, KEY_KP_ENTER] and e.ctrl_pressed:
		get_viewport().set_input_as_handled(); kept.emit(field.text.strip_edges())
