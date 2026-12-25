## Shared look of the interface: colours, fonts, theme and drawing helpers.

const Cfg := preload("settings.gd")
const TEAM := [Color("5b9bf5"), Color("f0604a")]
const NEUTRAL := Color("d8d2c4")
const GOLD := Color("e6bd6a")
const PAPER := Color("f6ecd2")
const DIM := Color("bfb49c")
const INK := Color(.055, .047, .055)
const GREEN := Color("7cc95e")
const RED := Color("e8432f")
const LEFT := HORIZONTAL_ALIGNMENT_LEFT
const CENTER := HORIZONTAL_ALIGNMENT_CENTER
const RIGHT := HORIZONTAL_ALIGNMENT_RIGHT
const ICONS := {
	"sword": preload("icons/sword.svg"), "spear": preload("icons/spear.svg"), "bow": preload("icons/bow.svg"),
	"crossbow": preload("icons/crossbow.svg"), "hammer": preload("icons/hammer.svg"), "fire": preload("icons/fire.svg"),
	"shield": preload("icons/shield.svg"), "pack": preload("icons/pack.svg"), "helmet": preload("icons/helmet.svg"),
	"banner": preload("icons/banner.svg"), "skull": preload("icons/skull.svg"), "lock": preload("icons/lock.svg"),
	"horse": preload("icons/horse.svg"),
}
# Words looked for in an item or unit name, first match wins.
const WORDS := [["crossbow", "crossbow"], ["bow", "bow"], ["arch", "bow"], ["ranger", "crossbow"], ["horse", "horse"], ["rider", "horse"],
	["spear", "spear"], ["lance", "spear"], ["pike", "spear"], ["legion", "spear"], ["guard", "spear"], ["hammer", "hammer"], ["paladin", "hammer"],
	["fire", "fire"], ["mage", "fire"], ["lich", "fire"], ["druid", "fire"], ["heal", "pack"], ["pack", "pack"], ["knight", "shield"], ["shield", "shield"],
	["elephant", "helmet"], ["mammoth", "helmet"], ["hero", "helmet"]]

static var title: Font = _title(700)
static var body: Font = _body(preload("fonts/AlegreyaSans-Medium.ttf"))
static var bold: Font = _body(preload("fonts/AlegreyaSans-Bold.ttf"))
static var _theme: Theme
static var _click: AudioStreamPlayer


static func _title(weight: int) -> Font:
	var f := FontVariation.new()
	f.base_font = preload("fonts/Cinzel.ttf")
	f.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
	return f


## Figures of equal height and width, so counters do not jump.
static func _body(base: Font) -> Font:
	var f := FontVariation.new()
	f.base_font = base
	f.spacing_space = 2
	var ts := TextServerManager.get_primary_interface()
	f.opentype_features = {ts.name_to_tag("lnum"): 1, ts.name_to_tag("tnum"): 1}
	return f


## All layouts are made for 1920x1080 and scaled as a whole; 3D keeps the full resolution.
static func fit(node: Node) -> void:
	var w := node.get_window()
	w.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	w.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	w.content_scale_size = Vector2i(1920, 1080)


static func click(node: Node) -> void:
	if not is_instance_valid(_click):
		_click = AudioStreamPlayer.new()
		_click.stream = preload("../assets/audio/X-F22.ogg")
		_click.process_mode = Node.PROCESS_MODE_ALWAYS
		if AudioServer.get_bus_index("Effects") >= 0: _click.bus = "Effects"
		node.get_tree().root.add_child.call_deferred(_click)
		_click.ready.connect(_click.play)
	elif _click.is_inside_tree():
		_click.play()


static func icon_for(item: String) -> Texture2D:
	var lower := item.to_lower()
	for pair: Array in WORDS:
		if pair[0] in lower: return ICONS[pair[1]]
	return ICONS.sword


## Panel with cut corners and a thin edge.
static func box(fill: Color, edge: Color, width := 2, corner := 10, pad := 0) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = fill
	b.border_color = edge
	b.set_border_width_all(width)
	b.set_corner_radius_all(corner)
	b.corner_detail = 1
	b.set_content_margin_all(pad)
	return b


## pos is the baseline; with CENTER or RIGHT it is the middle or the right end of the text.
static func text(on: CanvasItem, font: Font, pos: Vector2, s: String, size: int, color: Color, align := LEFT, outline := 6) -> void:
	if align != LEFT:
		var w := font.get_string_size(s, LEFT, -1, size).x
		pos.x -= w if align == RIGHT else w * .5
	if outline > 0: on.draw_string_outline(font, pos, s, LEFT, -1, size, outline, Color(INK, color.a * .85))
	on.draw_string(font, pos, s, LEFT, -1, size, color)


static func icon(on: CanvasItem, tex: Texture2D, center: Vector2, size: float, color: Color, shadow := true) -> void:
	var r := Rect2(center - Vector2(size, size) * .5, Vector2(size, size))
	if shadow: on.draw_texture_rect(tex, Rect2(r.position + Vector2(2, 2), r.size), false, Color(INK, .8 * color.a))
	on.draw_texture_rect(tex, r, false, color)


static func clock(seconds: float) -> String:
	var t := maxi(0, int(seconds))
	return "%d:%02d" % [t / 60, t % 60]


static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = body
	t.default_font_size = 24
	t.set_color("font_color", "Label", PAPER)
	var normal := box(Color(.12, .1, .1, .88), Color(GOLD, .45), 2, 9, 12)
	var hover := box(Color(.24, .18, .11, .95), GOLD, 2, 9, 12)
	var pressed := box(Color(.42, .29, .12, .97), Color("ffdf9a"), 3, 9, 12)
	var off := box(Color(.09, .08, .085, .7), Color(DIM, .18), 2, 9, 12)
	var focus := box(Color.TRANSPARENT, Color("fff3cf"), 3, 11)
	focus.draw_center = false
	focus.set_expand_margin_all(4)
	for type in ["Button", "CheckButton"]:
		t.set_font("font", type, bold)
		t.set_stylebox("normal", type, normal)
		t.set_stylebox("hover", type, hover)
		t.set_stylebox("pressed", type, pressed)
		t.set_stylebox("hover_pressed", type, pressed)
		t.set_stylebox("disabled", type, off)
		t.set_stylebox("focus", type, focus)
		t.set_color("font_color", type, PAPER)
		t.set_color("font_hover_color", type, Color.WHITE)
		t.set_color("font_focus_color", type, PAPER)
		t.set_color("font_pressed_color", type, Color.WHITE)
		t.set_color("font_hover_pressed_color", type, Color.WHITE)
		t.set_color("font_disabled_color", type, Color(DIM, .6))
	var groove := box(Color(.05, .045, .05, .95), Color(GOLD, .4), 2, 5)
	groove.content_margin_top = 7
	groove.content_margin_bottom = 7
	t.set_stylebox("slider", "HSlider", groove)
	t.set_stylebox("grabber_area", "HSlider", box(Color(GOLD, .75), Color.TRANSPARENT, 0, 5))
	t.set_stylebox("grabber_area_highlight", "HSlider", box(GOLD, Color.TRANSPARENT, 0, 5))
	t.set_stylebox("focus", "HSlider", focus)
	t.set_icon("grabber", "HSlider", _knob(PAPER))
	t.set_icon("grabber_highlight", "HSlider", _knob(Color.WHITE))
	t.set_stylebox("panel", "PanelContainer", box(Color(INK, .86), Color(GOLD, .55), 2, 18, 32))
	var field := box(Color(.05, .045, .05, .95), Color(GOLD, .4), 2, 7, 10)
	t.set_stylebox("normal", "LineEdit", field)
	t.set_stylebox("focus", "LineEdit", focus)
	t.set_color("font_color", "LineEdit", PAPER)
	t.set_stylebox("panel", "TooltipPanel", box(Color(INK, .97), Color(GOLD, .6), 2, 7, 10))
	t.set_color("font_color", "TooltipLabel", PAPER)
	t.set_font_size("font_size", "TooltipLabel", 22)
	_theme = t
	return t


static func _knob(color: Color) -> Texture2D:
	var img := Image.create_empty(26, 26, false, Image.FORMAT_RGBA8)
	for y in 26:
		for x in 26:
			var d := absf(x - 12.5) + absf(y - 12.5)   # diamond
			var c := color if d < 9. else Color(.2, .13, .06)
			img.set_pixel(x, y, Color(c, clampf(13. - d, 0., 1.)))
	return ImageTexture.create_from_image(img)


static func label(s: String, size := 24, color := PAPER, font: Font = null) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font: l.add_theme_font_override("font", font)
	return l


static func button(s: String, size := 26, min_size := Vector2.ZERO) -> Button:
	var b := Button.new()
	b.text = s
	b.custom_minimum_size = min_size
	b.add_theme_font_size_override("font_size", size)
	b.pressed.connect(func() -> void: click(b))
	return b
