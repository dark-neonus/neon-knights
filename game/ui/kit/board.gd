extends Control
## Large sheet of the skin's paper on its board. Children are placed by hand, in its own coordinates.

const Kit := preload("res://ui/kit/kit.gd")
var race := "human": set = _set_race


func _set_race(value: String) -> void:
	race = value
	queue_redraw()


func _init() -> void:
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _draw() -> void:
	Kit.nine(self, Kit.pic(race, "panel"), Rect2(Vector2.ZERO, size), 90 * .8 * 2, 72, Color.WHITE, 72, 90 * .8 * 2)


func write(s: String, at: Vector2, font_size := 24, font: Font = null) -> Label:
	var l := Kit.label(s, font_size, Kit.skin(race).ink, font)
	l.position = at
	add_child(l)
	return l
