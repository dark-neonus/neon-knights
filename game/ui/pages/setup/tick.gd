extends Button
## A box with a tick, and its words to the right. Without words only the box.

const Kit := preload("res://ui/kit/kit.gd")

var race := "human"
var caption := ""


static func make(new_race: String, new_caption: String, on: bool, width := 46.) -> Button:
	var b: Button = load("res://ui/pages/setup/tick.gd").new()
	b.race = new_race
	b.caption = new_caption
	b.button_pressed = on
	b.custom_minimum_size = Vector2(width, 46)
	b.size = b.custom_minimum_size
	return b


func _init() -> void:
	flat = true
	toggle_mode = true
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	pressed.connect(func() -> void: Kit.click(self))
	for s: Signal in [toggled, focus_entered, focus_exited, mouse_entered, mouse_exited]:
		s.connect(func(_a: Variant = null) -> void: queue_redraw())


func _draw() -> void:
	var skin := Kit.skin(race)
	var box := Rect2(4, size.y * .5 - 18, 36, 36)
	if has_focus(): Kit.nine(self, Kit.GLOW, box.grow(14), 30, 24, Color(skin.accent, .95))
	draw_rect(box, Color(1, .97, .88, .5 if is_hovered() and not disabled else .28))
	draw_rect(box, Color(skin.ink, .4 if disabled else .9), false, 3)
	if button_pressed:
		draw_polyline(PackedVector2Array([box.position + Vector2(7, 18), box.position + Vector2(15, 28), box.position + Vector2(32, 5)]), Color(skin.blood, .45 if disabled else 1.), 7, true)
	if caption: Kit.carved(self, Kit.bold, Vector2(52, size.y * .5 + 9), caption, 26, Color(skin.ink, .5 if disabled else 1.), Kit.LEFT, false)
