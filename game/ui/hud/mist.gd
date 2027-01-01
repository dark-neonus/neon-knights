extends RefCounted
## The fog of war on the map: a veil over all that none of ours sees now. What is clear comes from BattleSim.fog(), the same that our
## commander goes by. Ground, flags, castles and places stay readable under it; enemies there are not drawn at all.

const TONE := Color(.05, .065, .10, .62)
const STEP := 26 # of 255, ten times a second: it lifts and falls within a second
const FINE := 4  # the plots are large; drawn finer, their edges are soft

var _plots := PackedByteArray()
var _veil: ImageTexture
var _metres := 48. # a dot of the veil


## null: no fog.
func take(sim: BattleSim) -> void:
	var now := sim.fog(0, _plots, STEP) if sim else PackedByteArray()
	if now == _plots: return
	_plots = now
	if now.is_empty(): _veil = null; return
	var n := roundi(sqrt(now.size())) * FINE
	var img := Image.create_from_data(n, n, false, Image.FORMAT_LA8, BattleSim.veil(now, FINE))
	_metres = BattleSim.fog_plot() / FINE
	if _veil and _veil.get_width() == n: _veil.update(img)
	else: _veil = ImageTexture.create_from_image(img)


func draw(on: Control, inner: Rect2, metres: Rect2) -> void:
	if _veil: on.draw_texture_rect_region(_veil, inner, Rect2(metres.position / _metres, metres.size / _metres), TONE)
