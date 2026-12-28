extends Control
## The hero's spells. Closed: a row of small pictures at the lower edge. Held Q: time slows down and a wheel of the chosen spells opens in the middle of the screen.
## Turn the mouse towards a spell and let go of Q, or press its number; the right button closes without casting. A short press of Q uses the last spell again. The letter of a place works without the wheel.
signal used(skill: int)
const Kit := preload("res://ui/kit/kit.gd")
const RADIUS := 340.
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
var open := 0. ## 0 closed, 1 open
var pick := -1 ## place from 0, 8: wings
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


func skill_at(k: int) -> int: return Skills.WINGS if k == Skills.PLACES else Skills.slots[k] if k >= 0 else -1
func _wait(i: int) -> float: var n := Skills.order(i); return waits[n] if n < waits.size() else 0.
func _paid(i: int) -> bool: return Settings.cheats or mana >= Skills.ACTIVE[i][1] or i == Skills.WINGS and flying
func ready_for(i: int) -> bool: return _paid(i) and _wait(i) <= 0. and (i == Skills.WINGS or not flying)


## The filled places, clockwise from the top; the wings come last.
func places() -> Array: return range(Skills.PLACES + 1).filter(func(k: int) -> bool: return skill_at(k) >= 0)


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
		if key == Skills.WING_KEY[1]: close(); _use(Skills.PLACES); return true
	if not _held: return false
	if e is InputEventMouseMotion:
		_move = (_move + e.relative).limit_length(120.) # short, so that a small movement turns the choice
		var all := places()
		if _move.length() > DEAD and all: pick = all[posmod(roundi((_move.angle() + PI * .5) / TAU * all.size()), all.size())]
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
	if k < Skills.PLACES: last = k
	_flash[k] = .45 if ready_for(i) else -.3
	if not _paid(i): _poor = .5
	if ready_for(i): used.emit(i)


func show_state(s: Dictionary) -> void:
	on = s.has("mana"); visible = on
	if not on: close(); return
	race = s.race; skin = Kit.skin(race); mana = s.mana; waits = s.waits; flying = s.flying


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
	var key := hash([open, pick, int(mana), Array(waits).map(func(w: float) -> int: return int(w * 40)), Skills.slots, flying, race, size]) + (Time.get_ticks_msec() if _flash else 0)
	if key != _drawn: _drawn = key; queue_redraw()


func _draw() -> void:
	if not on: return
	if open < 1.: _row(Vector2(size.x * .5, size.y - 34.), 1. - open)
	if open > 0.: _wheel(size * .5, open)


## What is ready, at a glance.
func _row(c: Vector2, a: float) -> void:
	var all := range(Skills.PLACES + 1).filter(func(k: int) -> bool: return skill_at(k) >= 0)
	for n in all.size():
		var k: int = all[n]; var i := skill_at(k); var p := c + Vector2((n - (all.size() - 1) * .5) * 47., 0); _picture(i, p, 40., a * (.95 if ready_for(i) else .8), k, false)


## A sector between two radii and two angles.
func _sector(c: Vector2, inner: float, outer: float, from: float, to: float) -> PackedVector2Array:
	var out := PackedVector2Array(); var n := maxi(3, int((to - from) * 16))
	for s in n + 1: out.append(c + Vector2.from_angle(lerpf(from, to, s / float(n))) * outer)
	for s in n + 1: out.append(c + Vector2.from_angle(lerpf(to, from, s / float(n))) * inner)
	return out


func _wheel(c: Vector2, a: float) -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(.02, .015, .025, .42 * a))
	var all := places(); if all.is_empty(): return
	var grow := .85 + .15 * a; var step := TAU / all.size(); var accent: Color = skin.accent
	draw_texture_rect(Kit.GLOW, Rect2(c - Vector2.ONE * RADIUS * 1.5, Vector2.ONE * RADIUS * 3.), false, Color(.02, .015, .02, .85 * a))
	for n in all.size():
		var k: int = all[n]; var i := skill_at(k); var b := Skills.branch(i); var tone: Color = Skills.BRANCHES[b][1] if b >= 0 else Kit.GOLD
		var chosen := k == pick; var free := ready_for(i); var mid := -PI * .5 + n * step
		var outer := (RADIUS + (34. if chosen else 0.)) * grow; var shape := _sector(c, HUB * grow, outer, mid - step * .5 + .014, mid + step * .5 - .014)
		var fill := Color(tone.darkened(.35 if free else .8), .88 * a) if chosen else Color(.075, .06, .06, .88 * a)
		draw_colored_polygon(shape, fill)
		shape.append(shape[0]); draw_polyline(shape, Color(tone.lightened(.4) if chosen else accent.darkened(.25), a), 5. if chosen else 2.5, true)
		var p := c + Vector2.from_angle(mid) * (HUB + RADIUS + (30. if chosen else 0.)) * .5 * grow
		_picture(i, p, (116. if chosen else 88.) * grow, a, k, true)
	draw_circle(c, (HUB - 8.) * grow, Color(.04, .03, .035, .94 * a)); draw_arc(c, (HUB - 8.) * grow, 0, TAU, 72, Color(accent, a), 4., true)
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
	var paid := _paid(i); var free := ready_for(i); var box := Rect2(p - Vector2.ONE * side * .5, Vector2.ONE * side); var b := Skills.branch(i); var c: Color = Skills.BRANCHES[b][1] if b >= 0 else Kit.GOLD
	var bright: bool = k == pick and big or i == Skills.WINGS and flying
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
		Kit.text(self, Kit.bold, q + Vector2(-5, 0), cost, 19, Color(Color(.80, .90, 1) if paid else Color(1, .5, .45), a), Kit.CENTER, 0); Kit.text(self, Kit.bold, box.position + Vector2(5, 17), Skills.WING_KEY[0] if k == Skills.PLACES else Skills.KEYS[k], 19, Color(skin.light, a), Kit.LEFT, 6)
	if _flash.has(k): var f: float = _flash[k]; draw_rect(box.grow((.45 - f) * 40 if f > 0 else 3.), Color(c.lightened(.5) if f > 0 else Color(1, .25, .2), minf(1., absf(f) * 2.4)), false, 4.)
