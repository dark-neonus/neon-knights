extends Control
## The hero's spells. Closed: a row of small pictures at the lower edge. Held Q: time slows down and a wheel of the chosen spells opens in the middle of the screen.
## The wheel holds every spell the hero knows. Only the direction of its cursor counts; the spell pointed at swells, a left click casts it at the place looked at
## when Q was pressed. Letting go of Q closes the wheel without casting. A short press of Q uses the last spell again. The letter of a place works without the wheel.
signal used(skill: int, at: Variant) ## at: the point to cast at, null: where he looks now
signal denied
signal refused(skill: int, why: int) # numbers of deeds.rs: 1 not now, 2 no mana, 3 still waiting
var sight: Callable ## the point looked at, set by the battle
var cannot := false ## frozen, or his hands are full
var _mark: Variant = null
const Kit := preload("res://ui/kit/kit.gd")
const RADIUS := 340.
const ARC := 16 # points along each rim of a sector
const HUB := 150. # the middle of the wheel
const HOLD := .1 # seconds before the wheel opens, so that a tap does not flash it
const SLOW := .1 # speed of the battle while it is open
const DEAD := 12. # pixels round the centre that choose nothing yet
const CARD := 420. # width of the card that explains the spell pointed at, at the left edge, clear of the middle of the view
## The card: skill -> one plain sentence, then the numbers of native/src/sim/magic.rs (name, value). "%d" is damage, grown by the ranks.
const TOLD := {
	3: ["You jump ahead and land with a shockwave.", [["Jump", "16 m"], ["Shockwave", "8 m round"], ["Damage", "%d"]]],
	4: ["A crack runs ahead, throws men up and breaks gates.", [["Length", "34 m"], ["Damage", "%d"], ["Broken ground slows", "12 s"]]],
	5: ["You grow huge, hit harder and are hard to hurt.", [["Lasts", "15 s"], ["Your blows", "x1.8"], ["Harm taken", "half"], ["Heals at once", "50%"]]],
	6: ["Fallen comrades rise round a banner and hold that place.", [["Soldiers", "8"], ["Stay", "35 s"], ["Reach", "25 m"]]],
	10: ["Lightning jumps from enemy to enemy ahead of you.", [["Damage", "%d, less each jump"], ["Enemies", "up to 10"], ["Reach", "45 m"]]],
	11: ["Everyone near you freezes where they stand.", [["Radius", "14 m"], ["Frozen", "4.5 s"], ["Damage", "30"]]],
	12: ["Burning rocks fall where you look and break walls too.", [["Rocks", "15"], ["Damage", "%d each"], ["Area", "12 m round"], ["Falls for", "4 s"], ["Reach", "75 m"]]],
	13: ["A whirlwind goes where you look and throws men into the air.", [["Lasts", "8 s"], ["Radius", "8 m"], ["Damage", "55 at its heart"]]],
	16: ["Ghostly bowmen appear where you look and shoot from there.", [["Bowmen", "8"], ["Stay", "30 s"], ["Reach", "60 m"]]],
	17: ["The ground turns to swamp and holds men and horses fast.", [["Radius", "12 m"], ["Lasts", "14 s"], ["Reach", "50 m"]]],
	18: ["A wall of thorns stops men and arrows, and stings.", [["Length", "16 m"], ["Lasts", "18 s"], ["Damage", "18 a second"]]],
	19: ["Ghost riders burst out behind you and ride over everybody.", [["Horsemen", "10"], ["Ride for", "5.5 s"]]],
	20: ["A great guardian comes and follows you.", [["Stays", "40 s"]]],
	23: ["You are further on in an instant.", [["Distance", "20 m"]]],
	24: ["You tear life out of the enemies around you.", [["Enemies", "up to 8"], ["Radius", "15 m"], ["Damage", "45 each"], ["You heal", "16 each"]]],
	25: ["Images of you fight on while you cannot be seen.", [["Images", "3"], ["They last", "14 s"], ["Unseen", "6 s"]]],
	26: ["Black fog that nobody can see or shoot through.", [["Radius", "18 m"], ["Lasts", "18 s"], ["Reach", "60 m"]]],
	27: ["Fallen soldiers near you get up and fight for you.", [["Soldiers", "up to 12"], ["Stay", "35 s"]]],
	29: ["Light mends you and the comrades beside you.", [["You", "45% over 3 s"], ["Comrades", "25%"], ["Radius", "10 m"]]],
	30: ["You walk, run and fly much faster.", [["Speed", "x2"], ["Lasts", "6 s"]]],
}
var race := "human"
var skin := {}
var on := false ## the player is a hero and lives
var mana := 0.
var waits := PackedFloat32Array() ## share left, in the order of Skills.ACTIVE
var flying := false
var wind := false ## Swiftness carries him along
var open := 0. ## 0 closed, 1 open
var pick := -1 ## the skill pointed at on the wheel
var _wide := {} ## skill: angle it has on the wheel just now
var _turn := 0. # so that the swollen sector stays at its own place
var _moving := false
var _held := false
var _time := 0. # real seconds Q has been held
var _clock := 0 # of the last frame, microseconds: the wheel does not slow down with the battle
var _slowed := false
var _move := Vector2.ZERO
var _drawn := 0
var _flash := {} ## skill: seconds
var _poor := 0.


func _ready() -> void: mouse_filter = MOUSE_FILTER_IGNORE; texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func skill_at(k: int) -> int: return Skills.slots[k] if k >= 0 and k < Skills.PLACES else -1
func _wait(i: int) -> float: var n := Skills.order(i); return minf(waits[n], .99) if n < waits.size() else 0. # above 1 the shade over a picture would overlap itself and could not be filled
func _paid(i: int) -> bool: return Settings.cheats or mana >= Skills.ACTIVE[i][1]
func _why(i: int) -> int: return 2 if not _paid(i) else 3 if _wait(i) > 0. else 1
func ready_for(i: int) -> bool: return _paid(i) and _wait(i) <= 0. and (not flying or i != 3) and not cannot # on wings all but the leap (3), which needs ground


## The filled places, in the order of the types and within a type as Skills.TYPES lists them.
func places() -> Array:
	var all := range(Skills.PLACES).filter(func(k: int) -> bool: return skill_at(k) >= 0)
	all.sort_custom(func(a: int, b: int) -> bool: return _rank(skill_at(a)) < _rank(skill_at(b)))
	return all


func _rank(i: int) -> int: var t := Skills.type_of(i); return t * 100 + Skills.TYPES[t][2].find(i)
func _tone(i: int) -> Color: return Skills.TYPES[Skills.type_of(i)][1]


## Every spell the hero knows, by type.
func known() -> Array:
	var all := Skills.ACTIVE.keys().filter(func(i: int) -> bool: return i != Skills.WINGS and i < Skills.ranks.size() and Skills.ranks[i] > 0)
	all.sort_custom(func(a: int, b: int) -> bool: return _rank(a) < _rank(b))
	return all


func _apart(all: Array, n: int) -> float: return .10 if Skills.type_of(all[n]) != Skills.type_of(all[n - 1]) else .008


## The even layout, clockwise from the top: [skill, from, to]. The mouse chooses by this one, so nothing flickers while sectors grow.
func sectors() -> Array:
	var all := known(); var room := TAU
	for n in all.size(): room -= _apart(all, n)
	var step := room / maxi(all.size(), 1); var out := []; var at := -PI * .5 - step * .5
	for n in all.size():
		if n: at += _apart(all, n)
		out.append([all[n], at, at + step]); at += step
	return out


## Turns the choice to where the mouse points, with a little hold on the one already chosen.
func _choose(angle: float) -> void:
	var best := TAU; var found := -1
	for part: Array in sectors():
		var far := absf(angle_difference(angle, (part[1] + part[2]) * .5))
		if part[0] == pick and far < (part[2] - part[1]) * .65: return
		if far < best: best = far; found = part[0]
	pick = found


## The sectors as drawn: the chosen one swells, its neighbours a little, the rest share what is left.
func _shown(dt: float) -> Array:
	var base := sectors(); var n := base.size(); if n == 0: return []
	var even: float = base[0][2] - base[0][1]; var at := -1
	for k in n:
		if base[k][0] == pick: at = k
	var want := []; want.resize(n); want.fill(even)
	if at >= 0 and n > 2:
		var big := maxf(even * 1.15, .72); var near := even * (1.2 if n > 9 else 1.)
		var rest := (even * n - big - 2. * near) / maxi(n - 3, 1)
		if n > 3: want.fill(rest)
		want[(at + 1) % n] = near; want[(at + n - 1) % n] = near; want[at] = big
		if n == 3: want.fill((even * n - big) * .5); want[at] = big
	var k := 1. - exp(-18. * dt); _moving = false
	for m in n:
		var i: int = base[m][0]; var now: float = _wide.get(i, even)
		_moving = _moving or absf(now - want[m]) > .002
		_wide[i] = lerpf(now, want[m], k)
	var sum := 0.
	for part: Array in base: sum += _wide[part[0]]
	for part: Array in base: _wide[part[0]] *= even * n / sum # together they always fill the circle
	var out := []; var from: float = base[0][1]
	var all := known()
	for m in n:
		if m: from += _apart(all, m)
		out.append([base[m][0], from, from + _wide[base[m][0]]]); from += _wide[base[m][0]]
	var turn := 0.
	if at >= 0: turn = angle_difference((out[at][1] + out[at][2]) * .5, (base[at][1] + base[at][2]) * .5)
	_moving = _moving or absf(_turn - turn) > .002
	_turn = lerpf(_turn, turn, k)
	for part: Array in out: part[1] += _turn; part[2] += _turn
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
			if e.pressed: _held = true; _time = 0.; _clock = Time.get_ticks_usec(); pick = -1; _move = Vector2.ZERO; _wide.clear(); _turn = 0.; _mark = sight.call() if sight.is_valid() else null
			else: close() # nothing is cast
			return true
		if not e.pressed: return false
		if _held and key >= KEY_1 and key <= KEY_9: _try(skill_at(key - KEY_1)); return true
		if key in Skills.CODES:
			if _held: _try(skill_at(Skills.CODES.find(key)))
			else: _use(skill_at(Skills.CODES.find(key)))
			return true
	if not _held: return false
	if e is InputEventMouseMotion:
		_move = (_move + e.relative).clamp(-size * .5, size * .5) # the cursor of the wheel
		if _move.length() > DEAD: _choose(_move.angle())
		return true
	if e is InputEventMouseButton:
		if not e.pressed: return false # a button held from before is let go as usual
		if e.button_index == MOUSE_BUTTON_LEFT: _try(pick)
		return true
	return false


## A choice on the open wheel: what can be cast closes it, anything else is refused and the choice goes on.
func _try(i: int) -> void:
	if i < 0: return
	if ready_for(i):
		var at: Variant = _mark; close(); _use(i, at)
	else:
		_flash[i] = -.45; _poor = .5; pick = i; _drawn = 0; denied.emit(); refused.emit(i, _why(i))


func _use(i: int, at: Variant = null) -> void:
	if i < 0: return
	_flash[i] = .45 if ready_for(i) else -.3
	if not _paid(i): _poor = .5
	if ready_for(i): used.emit(i, at)
	else: refused.emit(i, _why(i))


func show_state(s: Dictionary) -> void:
	on = s.has("mana"); visible = on
	if not on: close(); return
	race = s.race; skin = Kit.skin(race); mana = s.mana; waits = s.waits; flying = s.flying; cannot = s.get("cannot", false); wind = s.get("haste", false)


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
	var key := hash([open, pick, int(mana), Array(waits).map(func(w: float) -> int: return int(w * 40)), Skills.slots, flying, race, size, _move]) + (Time.get_ticks_msec() if _flash or wind or open > 0. and (_moving or open < 1.) else 0)
	if key != _drawn: _drawn = key; queue_redraw()


func _draw() -> void:
	if not on: return
	if wind: _wind()
	if open < 1.: _row(Vector2(size.x * .5, size.y - 34.), 1. - open)
	if open > 0.: _wheel(size * .5, open); _cursor(size * .5 + _move, open)


## The wheel's own cursor, over everything.
func _cursor(at: Vector2, a: float) -> void:
	draw_circle(at, 9, Color(.02, .015, .02, .85 * a)); draw_circle(at, 6, Color(skin.get("light", Color.WHITE), a))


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
		var k: int = all[n]; var i := skill_at(k); _picture(i, c + Vector2((n - (all.size() - 1) * .5) * 47., 0), 40., a * (.95 if ready_for(i) else .8))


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
	var parts := _shown(clampf(get_process_delta_time() / maxf(Engine.time_scale, .05), .008, .05)); if parts.is_empty(): return
	var grow := .85 + .15 * a; var accent: Color = skin.accent; var inner := HUB * grow
	draw_texture_rect(Kit.GLOW, Rect2(c - Vector2.ONE * RADIUS * 1.5, Vector2.ONE * RADIUS * 3.), false, Color(.02, .015, .02, .55 * a))
	var bands := {} # type: [from, to]
	for part: Array in parts:
		var i: int = part[0]; var k := Skills.slots.find(i); var from: float = part[1]; var to: float = part[2]; var tone := _tone(i); var type := Skills.type_of(i)
		if not bands.has(type): bands[type] = [from, to]
		bands[type][1] = to
		var chosen := i == pick; var no: float = minf(_flash.get(i, 0.), 0.); var shake := sin(no * 60.) * no * .09; from += shake; to += shake; var free := ready_for(i); var outer := (RADIUS + (28. if chosen else 0.)) * grow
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
		if k >= 0: Kit.text(self, Kit.bold, c + mid * (inner + 28.) + Vector2(0, 7), Skills.KEYS[k], 19, Color(skin.light, a), Kit.CENTER, 6)
		var q := c + mid * (outer - 30.); var paid := _paid(i); draw_circle(q, 16, Color(.02, .04, .13, .9 * a)); draw_arc(q, 16, 0, TAU, 24, Color(.36, .60, 1, a) if paid else Color(.8, .25, .2, a), 2., true)
		Kit.text(self, Kit.bold, q + Vector2(0, 7), str(Skills.ACTIVE[i][1]), 19, Color(Color(.80, .90, 1) if paid else Color(1, .5, .45), a), Kit.CENTER, 0)
		if no < 0.: draw_colored_polygon(shape.slice(0, -1), Color(1, .12, .08, -no * 1.3 * a)); draw_polyline(shape, Color(1, .25, .2, a), 6., true)
	for type: int in bands: # the coloured band over each group, and its name outside
		var from: float = bands[type][0]; var to: float = bands[type][1]; var tone: Color = Skills.TYPES[type][1]; var mid := Vector2.from_angle((from + to) * .5)
		draw_polyline(_arc(c, (RADIUS + 40.) * grow, from, to), Color(tone, .9 * a), 7., true)
		var at := c + mid * (RADIUS + 62.) * grow + Vector2(0, 9 + mid.y * 6.)
		Kit.text(self, Kit.title, at, Skills.TYPES[type][0], 27, Color(tone.lightened(.25), a), Kit.LEFT if mid.x > .35 else Kit.RIGHT if mid.x < -.35 else Kit.CENTER, 7)
	if pick >= 0: _card(c, a)
	draw_circle(c, (HUB - 8.) * grow, Color(.04, .03, .035, .8 * a)); draw_arc(c, (HUB - 8.) * grow, 0, TAU, 72, Color(accent, a), 4., true)
	if pick < 0:
		Kit.text(self, Kit.title, c + Vector2(0, -4), "Spells", 34, Color(skin.light, a), Kit.CENTER, 5)
		Kit.text(self, Kit.body, c + Vector2(0, 30), "click to cast", 21, Color(Kit.DIM, a), Kit.CENTER, 4)
		return
	var i := pick; var words: String = Skills.ALL[i][1]; var wide := HUB * 1.65
	var high := Kit.title.get_multiline_string_size(words, Kit.CENTER, wide, 30).y
	draw_multiline_string(Kit.title, c + Vector2(-wide * .5, -high * .5 - 8), words, Kit.CENTER, wide, 30, -1, Color(skin.light, a))
	Kit.text(self, Kit.bold, c + Vector2(0, high * .5 + 18), "%d mana" % Skills.ACTIVE[i][1], 26, Color(Color(.62, .76, 1) if _paid(i) else Color(1, .45, .4), a), Kit.CENTER, 4)
	var w := _wait(i)
	Kit.text(self, Kit.bold, c + Vector2(0, high * .5 + 50), "ready again in %d s" % ceili(w * Skills.ACTIVE[i][0]) if w > .02 else "wait %d s after use" % ceili(Skills.ACTIVE[i][0]), 21, Color(Color(1, .7, .5) if w > .02 else Kit.DIM, a), Kit.CENTER, 4)


## Damage of a spell with the ranks the hero has: fire and lightning grow with Embers, the leap with Sharp Steel.
static func damage_of(i: int) -> int:
	var base: float = {3: 320., 4: 105., 10: 170., 12: 150.}.get(i, 0.)
	var rank := 0
	var k := 7 if i in [10, 12] else 0 if i == 3 else -1
	if k >= 0 and k < Skills.ranks.size(): rank = Skills.ranks[k]
	return roundi(base * (1. + (.12 if k == 7 else .10) * rank))


## [name, sentence, [[what, number]...]] of a spell, its mana and wait last.
static func told(i: int) -> Array:
	var t: Array = TOLD[i]
	var rows: Array = (t[1] as Array).map(func(r: Array) -> Array: return [r[0], (r[1] as String).replace("%d", str(damage_of(i)))])
	rows.append_array([["Mana", str(Skills.ACTIVE[i][1])], ["Wait", "%d s" % ceili(Skills.ACTIVE[i][0])]])
	return [Skills.ALL[i][1], t[0], rows]


func _card(c: Vector2, a: float) -> void:
	if not TOLD.has(pick): return
	var t := told(pick); var x := 28.; var inside := CARD - 44.
	var head := Kit.body.get_multiline_string_size(t[1], Kit.LEFT, inside, 25).y
	var box := Rect2(x, 0, CARD, 92. + head + (t[2] as Array).size() * 34.); box.position.y = c.y - box.size.y * .5
	draw_rect(box, Color(.04, .03, .035, .9 * a)); draw_rect(box, Color(skin.accent, .8 * a), false, 2.)
	Kit.text(self, Kit.title, box.position + Vector2(22, 46), t[0], 33, Color(_tone(pick).lightened(.25), a), Kit.LEFT, 4)
	draw_multiline_string(Kit.body, box.position + Vector2(22, 86), t[1], Kit.LEFT, inside, 25, -1, Color(skin.light, a))
	var y := box.position.y + 90. + head
	for row: Array in t[2]:
		y += 34.
		Kit.text(self, Kit.body, Vector2(x + 22, y - 6), row[0], 23, Color(Kit.DIM, a), Kit.LEFT, 0)
		Kit.text(self, Kit.bold, Vector2(x + CARD - 22, y - 6), row[1], 24, Color(skin.light, a), Kit.RIGHT, 0)


func _picture(i: int, p: Vector2, side: float, a: float) -> void:
	var paid := _paid(i); var free := ready_for(i); var box := Rect2(p - Vector2.ONE * side * .5, Vector2.ONE * side); var c := _tone(i)
	draw_rect(box.grow(3), Color(.03, .02, .02, a)); draw_rect(box.grow(1.5), Color(c.darkened(.1) if free else Color(.30, .27, .26), a))
	draw_texture_rect(Skills.pic(i), box, false, Color(1, 1, 1, a) if free else Color(.52, .52, .6, a) if paid else Color(.26, .26, .36, a))
	var w := _wait(i)
	if w > .02:
		var pie := PackedVector2Array([p]); var n := maxi(2, int(30 * w))
		for s in n + 1: var d := Vector2.UP.rotated(-TAU * w * s / n); pie.append(p + d / maxf(absf(d.x), absf(d.y)) * side * .5)
		if pie.size() > 3: draw_colored_polygon(pie, Color(.02, .015, .02, .66 * a))
	if _flash.has(i): var f: float = _flash[i]; draw_rect(box.grow((.45 - f) * 40 if f > 0 else 3.), Color(c.lightened(.5) if f > 0 else Color(1, .25, .2), minf(1., absf(f) * 2.4)), false, 4.)
