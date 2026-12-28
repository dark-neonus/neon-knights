extends Control
## The hero's spells. Closed: a row of small pictures at the lower edge. Held Q: time slows down and a wheel of the chosen spells opens in the middle of the screen.
## Turn the mouse towards a spell and let go of Q, or press its number; the right button closes without casting. A short press of Q uses the last spell again. The letter of a place works without the wheel.
signal used(skill: int)
const Kit := preload("res://ui/kit/kit.gd")
const RADIUS := 340.
const ARC := 16 # points along each rim of a sector
const HUB := 150. # the middle of the wheel
const SHORT := .22 # seconds
const HOLD := .1 # seconds before the wheel opens, so that a tap does not flash it
const SLOW := .1 # speed of the battle while it is open
const DEAD := 34. # pixels of the mouse's way that choose nothing
var race := "human"
var skin := {}
var on := false ## the player is a hero and lives
var mana := 0.
var waits := PackedFloat32Array() ## share left, in the order of Skills.ACTIVE
var flying := false
var wind := false ## Swiftness carries him along
var open := 0. ## 0 closed, 1 open
var pick := -1 ## place from 0
var last := -1
var _held := false
var _time := 0. # real seconds Q has been held
var _clock := 0 # of the last frame, microseconds: the wheel does not slow down with the battle
var _slowed := false
var _move := Vector2.ZERO
var _drawn := 0
var _flash := {} ## place: seconds
var _poor := 0.


func _ready() -> void: mouse_filter = MOUSE_FILTER_IGNORE; texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func skill_at(k: int) -> int: return Skills.slots[k] if k >= 0 else -1
func _wait(i: int) -> float: var n := Skills.order(i); return waits[n] if n < waits.size() else 0.
func _paid(i: int) -> bool: return Settings.cheats or mana >= Skills.ACTIVE[i][1]
func ready_for(i: int) -> bool: return _paid(i) and _wait(i) <= 0. and not flying


## The filled places, in the order of the types and within a type as Skills.TYPES lists them.
func places() -> Array:
	var all := range(Skills.PLACES).filter(func(k: int) -> bool: return skill_at(k) >= 0)
	all.sort_custom(func(a: int, b: int) -> bool: return _rank(skill_at(a)) < _rank(skill_at(b)))
	return all


func _rank(i: int) -> int: var t := Skills.type_of(i); return t * 100 + Skills.TYPES[t][2].find(i)
func _tone(i: int) -> Color: return Skills.TYPES[Skills.type_of(i)][1]


## Sectors clockwise from the top: [place, from, to] in radians, a wide gap between two types.
func sectors() -> Array:
	var all := places(); var types := all.map(func(k: int) -> int: return Skills.type_of(skill_at(k)))
	var groups := 0
	for n in all.size(): groups += int(types[n] != types[n - 1])
	var apart := .10 if groups else 0.; var step: float = (TAU - groups * apart - (all.size() - groups) * .008) / maxi(all.size(), 1)
	var out := []; var at := -PI * .5 - step * .5
	for n in all.size():
		if n: at += apart if types[n] != types[n - 1] else .008
		out.append([all[n], at, at + step]); at += step
	return out


## Closes the wheel without casting and gives time its usual speed back.
func close() -> void:
	_held = false; pick = -1; open = 0.; _slow(0.); queue_redraw()


## share: 0 usual speed, 1 slowed. The sounds drag a little with it.
func _slow(share: float) -> void:
	if share <= 0. and not _slowed: return
	_slowed = share > 0.
	Engine.time_scale = lerpf(1., SLOW, share); AudioServer.playback_speed_scale = lerpf(1., .7, share)


## True if the event was for the wheel.
func input(e: InputEvent) -> bool:
	if not on: _held = false; return false
	if e is InputEventKey and not e.echo:
		var key: Key = e.physical_keycode
		if key == Skills.BOOK[1]:
			if e.pressed: _held = true; _time = 0.; _clock = Time.get_ticks_usec(); pick = -1; _move = Vector2.ZERO
			elif _held:
				var k := pick; var tap := _time < SHORT; close()
				if k >= 0: _use(k)
				elif tap and last >= 0: _use(last)
			return true
		if not e.pressed: return false
		if _held and key >= KEY_1 and key <= KEY_9: close(); _use(key - KEY_1); return true
		if key in Skills.CODES: close(); _use(Skills.CODES.find(key)); return true
	if not _held: return false
	if e is InputEventMouseMotion:
		_move = (_move + e.relative).limit_length(120.) # short, so that a small movement turns the choice
		if _move.length() > DEAD:
			var best := TAU
			for part: Array in sectors():
				var far := absf(angle_difference(_move.angle(), (part[1] + part[2]) * .5))
				if far < best: best = far; pick = part[0]
		return true
	if e is InputEventMouseButton:
		if not e.pressed: return false # a button held from before is let go as usual
		if e.button_index == MOUSE_BUTTON_LEFT and pick >= 0: var k := pick; close(); _use(k)
		elif e.button_index == MOUSE_BUTTON_RIGHT: close()
		return true
	return false


func _use(k: int) -> void:
	var i := skill_at(k)
	if i < 0: return
	last = k
	_flash[k] = .45 if ready_for(i) else -.3
	if not _paid(i): _poor = .5
	if ready_for(i): used.emit(i)


func show_state(s: Dictionary) -> void:
	on = s.has("mana"); visible = on
	if not on: close(); return
	race = s.race; skin = Kit.skin(race); mana = s.mana; waits = s.waits; flying = s.flying; wind = s.get("haste", false)


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_EXIT_TREE, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_WINDOW_FOCUS_OUT]: close()


func _process(_dt: float) -> void:
	if not on: return
	var now := Time.get_ticks_usec(); var dt := minf((now - _clock) * 1e-6, .05); _clock = now # real time, not the battle's
	if _held: _time += dt
	var wheel := _held and _time > HOLD
	open = move_toward(open, 1. if wheel else 0., dt * 10.)
	if _held: _slow(open)
	_poor = maxf(0., _poor - dt)
	for k: int in _flash.keys(): _flash[k] = move_toward(_flash[k], 0., dt); if _flash[k] == 0.: _flash.erase(k)
	var key := hash([open, pick, int(mana), Array(waits).map(func(w: float) -> int: return int(w * 40)), Skills.slots, flying, race, size]) + (Time.get_ticks_msec() if _flash or wind else 0)
	if key != _drawn: _drawn = key; queue_redraw()


func _draw() -> void:
	if not on: return
	if wind: _wind()
	if open < 1.: _row(Vector2(size.x * .5, size.y - 34.), 1. - open)
	if open > 0.: _wheel(size * .5, open)


## A few thin streaks at the edges of the view while he runs like the wind.
func _wind() -> void:
	var c := size * .5; var t := Time.get_ticks_msec() * .001
	for n in 18:
		var d := Vector2.from_angle(n * 2.4 + floorf(t * 3. + n * .37) * 1.7); var s := fmod(t * 3. + n * .37, 1.)
		var edge := minf(c.x / maxf(absf(d.x), .01), c.y / maxf(absf(d.y), .01)); var from := c + d * edge * (.82 + .2 * s)
		draw_line(from, from + d * edge * .14, Color(.9, .95, 1, .16 * sin(s * PI)), 2., true)


## What is ready, at a glance.
func _row(c: Vector2, a: float) -> void:
	var all := places()
	for n in all.size():
		var k: int = all[n]; var i := skill_at(k); var p := c + Vector2((n - (all.size() - 1) * .5) * 47., 0); _picture(i, p, 40., a * (.95 if ready_for(i) else .8), k, false)


func _arc(c: Vector2, r: float, from: float, to: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for n in ARC + 1: out.append(c + Vector2.from_angle(lerpf(from, to, n / float(ARC))) * r)
	return out


## The part of the ring between two radii and two angles, its picture centred on it and covering all of it.
func _sector(c: Vector2, inner: float, outer: float, from: float, to: float, pic: Texture2D, tone: Color) -> PackedVector2Array:
	var shape := _arc(c, outer, from, to); var back := _arc(c, inner, from, to); back.reverse(); shape.append_array(back)
	var box := Rect2(shape[0], Vector2.ZERO)
	for p in shape: box = box.expand(p)
	var side := maxf(box.size.x, box.size.y); var uv := PackedVector2Array()
	for p in shape: uv.append((p - box.get_center()) / side + Vector2.ONE * .5)
	draw_colored_polygon(shape, tone, uv, pic)
	return shape


## A soft shade from one radius (dark) to another (clear), which melts the picture into the rim.
func _shade(c: Vector2, dark: float, clear: float, from: float, to: float, a: float) -> void:
	var one := _arc(c, dark, from, to); var two := _arc(c, clear, from, to); var full := Color(.03, .02, .03, a); var none := Color(.03, .02, .03, 0)
	for n in ARC: draw_polygon(PackedVector2Array([one[n], one[n + 1], two[n + 1], two[n]]), PackedColorArray([full, full, none, none]))


func _wheel(c: Vector2, a: float) -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(.02, .015, .025, .34 * a))
	var parts := sectors(); if parts.is_empty(): return
	var grow := .85 + .15 * a; var accent: Color = skin.accent; var inner := HUB * grow
	draw_texture_rect(Kit.GLOW, Rect2(c - Vector2.ONE * RADIUS * 1.5, Vector2.ONE * RADIUS * 3.), false, Color(.02, .015, .02, .55 * a))
	var bands := {} # type: [from, to]
	for part: Array in parts:
		var k: int = part[0]; var i := skill_at(k); var from: float = part[1]; var to: float = part[2]; var tone := _tone(i); var type := Skills.type_of(i)
		if not bands.has(type): bands[type] = [from, to]
		bands[type][1] = to
		var chosen := k == pick; var free := ready_for(i); var outer := (RADIUS + (28. if chosen else 0.)) * grow
		var light := Color.WHITE if chosen and free else Color(.86, .86, .86) if free else Color(.34, .33, .38)
		var shape := _sector(c, inner, outer, from, to, Skills.pic(i), Color(light, (.97 if chosen else .74) * a))
		_shade(c, inner, inner + 52., from, to, .85 * a); _shade(c, outer, outer - (26. if chosen else 48.), from, to, (.45 if chosen else .8) * a)
		var w := _wait(i)
		if w > .02:
			var sweep := _arc(c, outer, from, lerpf(from, to, w)); var low := _arc(c, inner, from, lerpf(from, to, w)); low.reverse(); sweep.append_array(low)
			if w > .06: draw_colored_polygon(sweep, Color(.01, .008, .015, .7 * a))
		shape.append(shape[0])
		if chosen:
			draw_polyline(shape, Color(tone, .35 * a), 14., true); draw_polyline(shape, Color(tone.lightened(.55), a), 4., true)
		else: draw_polyline(shape, Color(accent.darkened(.35), .7 * a), 1.5, true)
		var mid := Vector2.from_angle((from + to) * .5)
		Kit.text(self, Kit.bold, c + mid * (inner + 28.) + Vector2(0, 7), Skills.KEYS[k], 19, Color(skin.light, a), Kit.CENTER, 6)
		var q := c + mid * (outer - 30.); var paid := _paid(i); draw_circle(q, 16, Color(.02, .04, .13, .9 * a)); draw_arc(q, 16, 0, TAU, 24, Color(.36, .60, 1, a) if paid else Color(.8, .25, .2, a), 2., true)
		Kit.text(self, Kit.bold, q + Vector2(0, 7), str(Skills.ACTIVE[i][1]), 19, Color(Color(.80, .90, 1) if paid else Color(1, .5, .45), a), Kit.CENTER, 0)
		if _flash.has(k): draw_polyline(shape, Color(1, .25, .2, a), 6., true)
	for type: int in bands: # the coloured band over each group, and its name outside
		var from: float = bands[type][0]; var to: float = bands[type][1]; var tone: Color = Skills.TYPES[type][1]; var mid := Vector2.from_angle((from + to) * .5)
		draw_polyline(_arc(c, (RADIUS + 40.) * grow, from, to), Color(tone, .9 * a), 7., true)
		var at := c + mid * (RADIUS + 62.) * grow + Vector2(0, 9 + mid.y * 6.)
		Kit.text(self, Kit.title, at, Skills.TYPES[type][0], 27, Color(tone.lightened(.25), a), Kit.LEFT if mid.x > .35 else Kit.RIGHT if mid.x < -.35 else Kit.CENTER, 7)
	draw_circle(c, (HUB - 8.) * grow, Color(.04, .03, .035, .8 * a)); draw_arc(c, (HUB - 8.) * grow, 0, TAU, 72, Color(accent, a), 4., true)
	if _move.length() > DEAD and pick >= 0: draw_circle(c + _move.normalized() * (HUB - 8.) * grow, 9, Color(skin.light, a))
	if pick < 0:
		Kit.text(self, Kit.title, c + Vector2(0, -4), "Spells", 34, Color(skin.light, a), Kit.CENTER, 5)
		Kit.text(self, Kit.body, c + Vector2(0, 30), "right button: close", 21, Color(Kit.DIM, a), Kit.CENTER, 4)
		return
	var i := skill_at(pick); var words: String = Skills.ALL[i][1]; var wide := HUB * 1.65
	var high := Kit.title.get_multiline_string_size(words, Kit.CENTER, wide, 30).y
	draw_multiline_string(Kit.title, c + Vector2(-wide * .5, -high * .5 - 8), words, Kit.CENTER, wide, 30, -1, Color(skin.light, a))
	Kit.text(self, Kit.bold, c + Vector2(0, high * .5 + 18), "%d mana" % Skills.ACTIVE[i][1], 26, Color(Color(.62, .76, 1) if _paid(i) else Color(1, .45, .4), a), Kit.CENTER, 4)
	var w := _wait(i)
	Kit.text(self, Kit.bold, c + Vector2(0, high * .5 + 50), "ready again in %d s" % ceili(w * Skills.ACTIVE[i][0]) if w > .02 else "wait %d s after use" % ceili(Skills.ACTIVE[i][0]), 21, Color(Color(1, .7, .5) if w > .02 else Kit.DIM, a), Kit.CENTER, 4)


func _picture(i: int, p: Vector2, side: float, a: float, k: int, big: bool) -> void:
	var paid := _paid(i); var free := ready_for(i); var box := Rect2(p - Vector2.ONE * side * .5, Vector2.ONE * side); var c := _tone(i)
	var bright: bool = k == pick and big
	if bright: draw_texture_rect(Kit.GLOW, box.grow(side * .3), false, Color(c, .9 * a))
	draw_rect(box.grow(4 if big else 3), Color(.03, .02, .02, a)); draw_rect(box.grow(2.5 if big else 1.5), Color(c.lightened(.3) if bright else c.darkened(.1) if free else Color(.30, .27, .26), a))
	draw_texture_rect(Skills.pic(i), box, false, Color(1, 1, 1, a) if free else Color(.52, .52, .6, a) if paid else Color(.26, .26, .36, a))
	var w := _wait(i)
	if w > .02:
		var pie := PackedVector2Array([p]); var n := maxi(2, int(30 * w))
		for s in n + 1: var d := Vector2.UP.rotated(-TAU * w * s / n); pie.append(p + d / maxf(absf(d.x), absf(d.y)) * side * .5)
		if pie.size() > 3: draw_colored_polygon(pie, Color(.02, .015, .02, .66 * a))
	if big:
		var cost := str(Skills.ACTIVE[i][1]); var q := box.end - Vector2(6, 4); draw_circle(q + Vector2(-5, -7), 14, Color(.02, .04, .13, .92 * a)); draw_arc(q + Vector2(-5, -7), 14, 0, TAU, 24, Color(.36, .60, 1, a) if paid else Color(.8, .25, .2, a), 2., true)
		Kit.text(self, Kit.bold, q + Vector2(-5, 0), cost, 19, Color(Color(.80, .90, 1) if paid else Color(1, .5, .45), a), Kit.CENTER, 0); Kit.text(self, Kit.bold, box.position + Vector2(5, 17), Skills.KEYS[k], 19, Color(skin.light, a), Kit.LEFT, 6)
	if _flash.has(k): var f: float = _flash[k]; draw_rect(box.grow((.45 - f) * 40 if f > 0 else 3.), Color(c.lightened(.5) if f > 0 else Color(1, .25, .2), minf(1., absf(f) * 2.4)), false, 4.)
