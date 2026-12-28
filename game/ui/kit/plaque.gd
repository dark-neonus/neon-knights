extends Button
## Button made of a picture of the skin. Styles: sign (hanging board), token (small plank), portrait (framed picture),
## card (map drawing), cloth (hanging banner). Pictures are drawn at half of their size, with stretched middles.

const Kit := preload("res://ui/kit/kit.gd")

var style := "token"
var race := "human"
var caption := ""
var picture: Texture2D
var locked := false: set = _set_locked
var dye := -2           # for cloth: 0 or 1 is a side, -1 undyed, -2 draws the picture as it is
var font_size := 24
var hot := 0.


static func make(new_style: String, new_race: String, new_caption: String, box: Vector2, pic: Texture2D = null) -> Button:
	var b: Button = load("res://ui/kit/plaque.gd").new()
	b.style = new_style
	b.race = new_race
	b.caption = new_caption
	b.picture = pic
	b.custom_minimum_size = box
	b.size = box
	return b


func _init() -> void:
	flat = true
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	pressed.connect(func() -> void: Kit.click(self))
	for s: Signal in [toggled, focus_entered, focus_exited, mouse_entered, mouse_exited, button_down, button_up]:
		s.connect(func(_a: Variant = null) -> void: queue_redraw())


func _set_locked(value: bool) -> void:
	locked = value
	disabled = value
	focus_mode = FOCUS_NONE if value else FOCUS_ALL
	tooltip_text = "Not built yet" if value else ""
	queue_redraw()


func _draw() -> void:
	var skin := Kit.skin(race)
	var r := Rect2(Vector2.ZERO, size)
	var on := button_pressed and toggle_mode
	var tone := Color(.42, .4, .4) if locked else Color.WHITE
	if is_hovered() and not locked: tone = Color(1.22, 1.18, 1.1)
	if button_pressed and not toggle_mode: tone = Color(.8, .78, .75)
	if has_focus() and not locked: Kit.nine(self, Kit.GLOW, r.grow(20), 40, 40, Color(skin.accent, .95))
	var ink: Color = Color(skin.light, .5) if locked else skin.light
	match style:
		"sign":
			Kit.nine(self, Kit.pic(race, "sign"), r, 100 * .8 * 2, 100, tone)
			Kit.carved(self, Kit.title, Vector2(size.x * .5, size.y * .55 + font_size * .36), caption, font_size, ink, Kit.CENTER)
		"token":
			Kit.nine(self, Kit.pic(race, "token_on" if on else "token"), r, 26 * .85 * 2, 26, tone)
			var x := size.x * .5
			if locked:
				draw_texture_rect(Kit.pic(race, "lock"), Rect2(size.x - 48, size.y * .5 - 15, 28, 30), false, Color(.75, .75, .75))
				x -= 10
			Kit.carved(self, Kit.bold, Vector2(x, size.y * .5 + font_size * .33), caption, font_size, Color.WHITE if on else ink, Kit.CENTER)
		"portrait":
			var inside := r.grow(-9)
			draw_rect(inside, Color(.035, .03, .032))
			if picture:
				draw_texture_rect_region(picture, inside, cover(picture, inside.size), Color(.2, .2, .23) if locked else Color(1.1, 1.08, 1.02) if on or is_hovered() else Color(.78, .77, .78))
			Kit.nine(self, Kit.pic(race, "frame_on" if on else "frame"), r, 44, 22, tone, 24)
			if locked: draw_texture_rect(Kit.pic(race, "lock"), Rect2(size * .5 - Vector2(18, 20), Vector2(36, 39)), false, Color(.85, .85, .85))
			if caption:
				var lines := _lines(caption, size.x - 8)
				draw_texture_rect(Kit.BRUSH, Rect2(-2, size.y - 30 - (lines.size() - 1) * font_size, size.x + 8, 32 + (lines.size() - 1) * font_size), false, Color(.02, .015, .015, .92))
				for n in lines.size(): Kit.carved(self, Kit.bold, Vector2(size.x * .5, size.y - 7 - (lines.size() - 1 - n) * font_size), lines[n], _fit_size(lines[n], size.x - 8), ink, Kit.CENTER)
		"card":
			draw_texture_rect(picture, r.grow_side(SIDE_BOTTOM, -30), false, Color(1, 1, 1, .4 if locked else 1.) * (Color.WHITE if on or locked else Color(1, 1, 1, .75)))
			if locked: draw_texture_rect(Kit.pic(race, "lock"), Rect2(size.x * .5 - 22, size.y * .5 - 40, 44, 47), false)
			if on: draw_texture_rect(Kit.pic(race, "seal"), Rect2(size.x - 62, size.y - 92, 64, 64), false)
			Kit.carved(self, Kit.bold, Vector2(size.x * .5, size.y - 6), caption, 23, Color(skin.ink, .55 if locked else 1.), Kit.CENTER, false)
		"cloth":
			var c := r
			if not on and toggle_mode: tone = Color(.42, .4, .42) if not is_hovered() else Color(.75, .74, .74)
			if locked: tone = Color(.36, .35, .37)
			draw_texture_rect(picture, c, false, tone)
			if locked: draw_texture_rect(Kit.pic(race, "lock"), Rect2(size * .5 - Vector2(20, 22), Vector2(40, 43)), false)
			if caption: Kit.text(self, Kit.title, Vector2(size.x * .5, size.y * .55 if material else size.y + 16.), caption, _fit_size(caption, size.x - 14), skin.light if not locked and (on or not toggle_mode) else Kit.DIM, Kit.CENTER, 6)


## The part of a portrait that fills a box without being stretched: the sides are cut off, or the feet, never the head.
static func cover(pic: Texture2D, box: Vector2) -> Rect2:
	var have := pic.get_size(); var k := box.x / box.y
	var w := minf(have.x, have.y * k)
	return Rect2((have.x - w) * .5, 0, w, w / k)


## A long name takes two lines, broken where the two are most alike, instead of shrinking.
func _lines(s: String, width: float) -> PackedStringArray:
	var words := s.split(" ")
	if words.size() < 2 or Kit.bold.get_string_size(s, Kit.LEFT, -1, font_size).x <= width: return [s]
	var best := PackedStringArray(); var least := INF
	for i in range(1, words.size()):
		var two := PackedStringArray([" ".join(words.slice(0, i)), " ".join(words.slice(i))])
		var most := maxi(two[0].length(), two[1].length())
		if most < least: least = most; best = two
	return best


func _fit_size(s: String, width: float) -> int:
	var w := Kit.bold.get_string_size(s, Kit.LEFT, -1, font_size).x
	return font_size if w <= width else int(font_size * width / w)
