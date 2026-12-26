extends HSlider
## Slider made of the skin's pictures: a coloured inlay in a metal channel and a round knob.

const Kit := preload("res://ui/kit/kit.gd")
var race := "human"


func _init() -> void:
	var none := ImageTexture.create_from_image(Image.create_empty(40, 40, false, Image.FORMAT_RGBA8))
	for i in ["grabber", "grabber_highlight", "grabber_disabled"]: add_theme_icon_override(i, none)
	for s in ["slider", "grabber_area", "grabber_area_highlight", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	custom_minimum_size = Vector2(300, 44)
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for s: Signal in [focus_entered, focus_exited, mouse_entered, mouse_exited, value_changed]:
		s.connect(func(_a: Variant = null) -> void: queue_redraw())


func _draw() -> void:
	var skin := Kit.skin(race)
	var y := size.y * .5
	var at := 20. + (size.x - 40.) * ratio
	if has_focus(): Kit.nine(self, Kit.GLOW, Rect2(-10, y - 30, size.x + 20, 60), 30, 30, Color(skin.accent, .95))
	draw_rect(Rect2(10, y - 7, size.x - 20, 14), Color(.02, .018, .018))
	draw_rect(Rect2(10, y - 7, at - 10, 14), Color(skin.health[1]).darkened(.35))
	draw_rect(Rect2(10, y - 7, at - 10, 5), Color(skin.health[1]).darkened(.05))
	Kit.nine(self, Kit.pic(race, "trough"), Rect2(0, y - 18, size.x, 36), 44, 22, Color.WHITE)
	draw_texture_rect(Kit.pic(race, "knob"), Rect2(at - 24, y - 24, 48, 48), false, Color(1.2, 1.18, 1.1) if has_focus() or is_hovered() else Color.WHITE)


func is_hovered() -> bool:
	return get_global_rect().has_point(get_global_mouse_position())
