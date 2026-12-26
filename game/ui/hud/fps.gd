extends CanvasLayer
## Frames per second in the upper right corner of every page and battle. F3 shows or hides it; the choice is kept.

const Kit := preload("res://ui/kit/kit.gd")
const FRAMES := 600  # the slowest hundredth is taken from so many last frames

var _times := PackedFloat32Array()
var _next := 0
var _last := 0
var _wait := 0.
var _label := Label.new()


func _ready() -> void:
	layer = 120
	process_mode = PROCESS_MODE_ALWAYS
	_label.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 10)
	_label.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_override("font", Kit.bold)
	_label.add_theme_font_size_override("font_size", 24)
	_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, .8))
	_label.add_theme_constant_override("outline_size", 6)
	add_child(_label)
	_show(Settings.fps)


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_F3:
		Settings.fps = not Settings.fps
		Settings.save()
		_show(Settings.fps)


func _show(on: bool) -> void:
	visible = on
	_times.clear(); _next = 0; _last = 0; _wait = 0.
	_label.text = ""


func _process(_delta: float) -> void:
	if visible != Settings.fps: _show(Settings.fps)  # the settings are read after this node starts
	if not visible: return
	var now := Time.get_ticks_usec()
	if _last > 0:
		var t := (now - _last) / 1e6
		if _times.size() < FRAMES: _times.append(t)
		else: _times[_next] = t
		_next = (_next + 1) % FRAMES
		_wait -= t
	_last = now
	if _wait > 0. or _times.size() < 10: return
	_wait = .25
	var sorted := _times.duplicate()
	sorted.sort()
	var n := maxi(sorted.size() / 100, 1)
	var slow := 0.
	for i in n: slow += sorted[-1 - i]
	var fps := Engine.get_frames_per_second()
	_label.text = "%d FPS   slowest 1%%: %d" % [fps, roundi(n / slow)]
	_label.add_theme_color_override("font_color", Color("a8f0a0") if fps >= 60 else Color("ffe08a") if fps >= 30 else Color("ff8a78"))
