extends Button
## A link out of the game on the title page: the author's round logo with his name, or a small plank of the skin that says "GitHub".

const Kit := preload("res://ui/kit/kit.gd")
const LOGO := preload("res://ui/art/author.png")

var race := "human"
var url := ""
var logo := false
var open: Callable = func(to: String) -> void: OS.shell_open(to) # replaced by the test


static func make(new_race: String, new_url: String, is_logo: bool, box: Vector2, tip: String) -> Button:
	var b: Button = load("res://ui/kit/link.gd").new()
	b.race = new_race
	b.url = new_url
	b.logo = is_logo
	b.size = box
	b.pivot_offset = box * .5
	b.tooltip_text = tip
	return b


func _init() -> void:
	flat = true
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_default_cursor_shape = CURSOR_POINTING_HAND
	pressed.connect(func() -> void:
		Kit.click(self)
		open.call(url))
	for s: Signal in [focus_entered, focus_exited, mouse_entered, mouse_exited, button_down, button_up]:
		s.connect(_look)


func _look() -> void:
	scale = Vector2.ONE * (1.08 if is_hovered() and not button_pressed else 1.)
	queue_redraw()


func _draw() -> void:
	var skin := Kit.skin(race)
	var r := Rect2(Vector2.ZERO, size)
	var lit := is_hovered() or has_focus()
	var tone := Color(1.22, 1.18, 1.1) if is_hovered() else Color.WHITE
	if button_pressed: tone = Color(.8, .78, .75)
	if has_focus(): Kit.nine(self, Kit.GLOW, r.grow(16), 40, 32, Color(skin.accent, .95))
	if logo:
		var c := size * .5
		var radius := size.x * .5
		draw_circle(c + Vector2(2, 4), radius + 2., Color(0, 0, 0, .5), true, -1., true) # it hangs before the picture
		draw_texture_rect(LOGO, r, false, tone)
		draw_circle(c, radius + 1., Color(Kit.INK, .9), false, 4., true)
		draw_circle(c, radius + 1., skin.light if lit else Color(skin.accent, .9), false, 2., true)
		return
	Kit.nine(self, Kit.pic(race, "token"), r, 26 * .85 * 2, 26, tone)
	var ink: Color = Color.WHITE if lit else skin.light
	_branch(Vector2(34, size.y * .5) + Vector2(1, 2), Color(Kit.INK, .9))
	_branch(Vector2(34, size.y * .5), ink)
	Kit.carved(self, Kit.bold, Vector2(size.x * .5 + 13, size.y * .5 + 8), "GitHub", 22, ink, Kit.CENTER)


## A code branch: a trunk with a commit at each end and a side branch that leaves it.
func _branch(c: Vector2, color: Color) -> void:
	var low := c + Vector2(-6, 11)
	var high := c + Vector2(-6, -11)
	var side := c + Vector2(8, -6)
	draw_line(low, high, color, 3., true)
	draw_polyline(PackedVector2Array([side, c + Vector2(7, 0), c + Vector2(3, 3), c + Vector2(-6, 5)]), color, 3., true)
	for p: Vector2 in [low, high, side]: draw_circle(p, 4.5, color, true, -1., true)
