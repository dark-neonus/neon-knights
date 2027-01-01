extends Button
## One saved battle in the list: picture, place, sides, state of the fight, date.

const Kit := preload("res://ui/kit/kit.gd")
const MONTHS := ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

var race := "human"
var about := {}
var _pic: Texture2D


func _init() -> void:
	flat = true
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	pressed.connect(func() -> void: Kit.click(self))
	for s: Signal in [focus_entered, focus_exited, mouse_entered, mouse_exited, button_down, button_up]: s.connect(queue_redraw)


## Pictures are unpacked only when the row comes into sight, so a long list opens at once.
func look(window: Rect2) -> void:
	if _pic or not about.has("picture") or not window.grow(300).intersects(get_global_rect()): return
	var i := Image.new()
	if i.load_jpg_from_buffer(about.picture) == OK:
		i.generate_mipmaps()
		_pic = ImageTexture.create_from_image(i)
	about.erase("picture")
	queue_redraw()


static func when(at: float) -> String:
	var zone: int = Time.get_time_zone_from_system().bias * 60
	var d := Time.get_datetime_dict_from_unix_time(int(at) + zone)
	var now := Time.get_datetime_dict_from_system()
	var clock := "%d:%02d" % [d.hour, d.minute]
	if d.year == now.year and d.month == now.month and d.day == now.day: return "Today, " + clock
	return "%d %s%s, %s" % [d.day, MONTHS[d.month - 1], "" if d.year == now.year else " %d" % d.year, clock]


func _draw() -> void:
	var skin := Kit.skin(race)
	var r := Rect2(Vector2.ZERO, size)
	if has_focus() or is_hovered(): Kit.nine(self, Kit.GLOW, r.grow(12), 40, 40, Color(skin.accent, .9 if has_focus() else .5))
	Kit.nine(self, Kit.pic(race, "token"), r, 26 * .85 * 2, 26, Color(1.15, 1.12, 1.06) if is_hovered() else Color.WHITE)
	var p := Rect2(16, 14, (size.y - 28) * 16 / 9, size.y - 28)
	draw_rect(p, Color(.03, .03, .035))
	if _pic: draw_texture_rect(_pic, p, false)
	draw_rect(p, Color(skin.accent, .7), false, 2)
	var x := p.end.x + 26
	Kit.carved(self, Kit.title, Vector2(x, 42), about.get("title", ""), 30, skin.light)
	Kit.carved(self, Kit.bold, Vector2(x, 74), about.get("sides", ""), 23, skin.light)
	Kit.carved(self, Kit.body, Vector2(x, 104), about.get("state", ""), 23, skin.light)
	Kit.carved(self, Kit.bold, Vector2(size.x - 26, 42), when(about.at), 23, skin.accent, Kit.RIGHT)
	if about.get("slot", false): Kit.carved(self, Kit.body, Vector2(size.x - 26, 74), "Saved by itself", 21, skin.light, Kit.RIGHT)
	if about.get("auto", false): Kit.carved(self, Kit.body, Vector2(size.x - 26, 74), "Saved on leaving", 21, skin.light, Kit.RIGHT)
