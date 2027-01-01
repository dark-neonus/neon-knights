extends Control
## How fast the player moves, on a dial beside his health. Humans: a sword over spearheads; elves: a feather over leaves; the undead: a bone over fangs.
## The marks light up one after the other. On foot, in the saddle, on a beast, flying and falling.

const Kit := preload("res://ui/kit/kit.gd")
const Cfg := preload("res://profile/settings.gd")
const R := 43.
const FULL := 100.                 # km/h at the last mark
const MARKS := 15
const FROM := PI * .75             # lower left, over the top, to the lower right
const ROUND := PI * 1.5
const LEAP := 60.                  # m/s; anything faster is a change of place, no movement

var race := "human"
var pace := 0.                     # km/h, smooth
var _raw := 0.
var _was := Vector3.INF
var _shown := Vector3i(-1, -1, 0)


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE


## Every frame: where he is, and whether his feet are off the ground (else steps and stairs would count as speed).
func follow(at: Vector3, air: bool, dt: float) -> void:
	if dt <= 0.: return
	if at == Vector3.INF: # dead
		_was = at; _raw = 0.; pace = 0.
		return
	if _was != Vector3.INF:
		var way := at - _was
		if not air: way.y = 0.
		var now := way.length() / dt
		if now < LEAP: _raw = now * 3.6
	_was = at
	show_pace(lerpf(pace, _raw, 1. - exp(-9. * dt)))


func show_pace(kmh: float) -> void:
	pace = kmh
	var now := Vector3i(roundi(pace), roundi(pace * 4.), int(Cfg.metres)) # drawn again only when the needle or the number moves
	if now != _shown: _shown = now; queue_redraw()


func _draw() -> void:
	var skin := Kit.skin(race); var ink: Color = skin.ink; var gold: Color = skin.accent
	var metal: Color = {"human": Color("8a6a3c"), "elf": Color("7d7a45"), "necropolis": Color("b9ad8e")}[race]
	var share := clampf(pace / FULL, 0., 1.)
	draw_circle(Vector2.ZERO, R + 9., Color(ink.darkened(.35), .92), true, -1., true)
	draw_arc(Vector2.ZERO, R + 9., 0., TAU, 64, metal.darkened(.25), 3., true)
	draw_circle(Vector2.ZERO, R - 13., ink.darkened(.15), true, -1., true)
	draw_arc(Vector2.ZERO, R - 13., FROM, FROM + ROUND, 48, metal.darkened(.35), 1.5, true)
	for i in MARKS:
		var lit := clampf(share * MARKS - i, 0., 1.)
		_mark(Vector2.from_angle(FROM + ROUND * i / (MARKS - 1.)), metal.darkened(.55).lerp(gold, lit), .85 + .25 * lit)
	_needle(Vector2.from_angle(FROM + ROUND * share), metal.lightened(.3), gold)
	Kit.text(self, Kit.title, Vector2(0, R - 7.), "%.1f" % (pace / 3.6) if Cfg.metres else str(roundi(pace)), 27, Color("fffaf0"), Kit.CENTER, 8)
	Kit.text(self, Kit.bold, Vector2(0, R + 8.), "m/s" if Cfg.metres else "km/h", 15, skin.light, Kit.CENTER, 5)


## One mark of the ring, pointing outward.
func _mark(d: Vector2, tone: Color, big: float) -> void:
	var at := d * (R - 2.); var side := d.orthogonal(); var shape: Array
	match race:
		"elf": shape = [d * 9., d * 3. + side * 3.6, d * -3. + side * 2.8, d * -8., d * -4. - side * 1.4, d * 3. - side * 2.]
		"necropolis": shape = [d * 9. + side * 3., d * 1. + side * 2.8, d * -7. + side * 3.2, d * -7. - side * 3.2, d * 1. - side * 1.6]
		_: shape = [d * 9., d * 1. + side * 3.4, d * -3. + side * 1.3, d * -8. + side * 1.3, d * -8. - side * 1.3, d * -3. - side * 1.3, d * 1. - side * 3.4]
	draw_colored_polygon(PackedVector2Array(shape.map(func(p: Vector2) -> Vector2: return at + p * big)), tone)


func _needle(d: Vector2, pale: Color, gold: Color) -> void:
	var side := d.orthogonal(); var far := R - 12.
	match race:
		"elf": # a feather
			draw_colored_polygon(PackedVector2Array([d * far, d * far * .6 + side * 4.5, d * 4. + side * 2.5, d * -7., d * 4. - side * 2.5, d * far * .6 - side * 4.5]), pale)
			draw_line(d * -9., d * far, gold.darkened(.4), 1.5, true)
		"necropolis": # a bone, pointed in front
			draw_colored_polygon(PackedVector2Array([d * far, d * 12. + side * 2.6, d * -6. + side * 2., d * -6. - side * 2., d * 12. - side * 2.6]), pale)
			for k: float in [-1., 1.]: draw_circle(d * -8. + side * 3. * k, 3.6, pale, true, -1., true)
		_: # a sword
			draw_colored_polygon(PackedVector2Array([d * far, d * (far - 6.) + side * 2.6, d * 3. + side * 2.6, d * 3. - side * 2.6, d * (far - 6.) - side * 2.6]), pale)
			draw_line(d * 2. + side * 8., d * 2. - side * 8., gold.darkened(.2), 3.5, true)
			draw_line(d * 2., d * -7., gold.darkened(.5), 3.5, true); draw_circle(d * -8., 3., gold.darkened(.2), true, -1., true)
