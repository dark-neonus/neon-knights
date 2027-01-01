extends Control
## The fog of war on the map: a veil over all that none of ours sees now. What is clear comes from BattleSim.fog(), the same that our
## commander goes by. Ground, flags, castles and places stay readable under it; enemies there are not drawn at all. Its look: mist.gdshader.

const STEP := 26 # of 255, ten times a second: it lifts and falls within a second

var _plots := PackedByteArray()
var _small: ImageTexture


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = preload("res://ui/hud/mist.gdshader")
	material = m
	hide()


## null: no fog.
func take(sim: BattleSim) -> void:
	var now := sim.fog(0, _plots, STEP) if sim else PackedByteArray()
	if now == _plots: return
	_plots = now
	visible = not now.is_empty()
	if not visible: return
	var n := roundi(sqrt(now.size()))
	var img := Image.create_from_data(n, n, false, Image.FORMAT_R8, now)
	if _small and _small.get_width() == n: _small.update(img); return
	_small = ImageTexture.create_from_image(img)
	material.set_shader_parameter("plots", _small)
	material.set_shader_parameter("world", n * BattleSim.fog_plot())


## Where on the map's picture, and which metres are shown there.
func lay(inner: Rect2, metres: Rect2) -> void:
	material.set_shader_parameter("win", Vector4(metres.position.x, metres.position.y, metres.size.x, metres.size.y))
	if inner != Rect2(position, size): position = inner.position; size = inner.size; queue_redraw()


func _draw() -> void:
	draw_polygon([Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)], [Color.WHITE], [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN])
