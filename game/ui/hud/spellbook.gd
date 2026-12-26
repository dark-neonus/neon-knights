extends Control
## The hero's spellbook. Closed: a row of small pictures at the lower edge. Held open with Q: a small book, two pages of four spells and the wings between them.
## Move the mouse towards a spell and let go of Q, or press its number; a short press of Q uses the last spell again. The letter of a place works without the book.
signal used(skill: int)
const Kit := preload("res://ui/kit/kit.gd")
const BOOK := Vector2(520, 270)
const CELL := 74.
const SHORT := .22 # seconds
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
var _time := 0.
var _move := Vector2.ZERO
var _drawn := 0
var _flash := {} ## place: seconds
var _poor := 0.


func _ready() -> void: mouse_filter = MOUSE_FILTER_IGNORE; texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func skill_at(k: int) -> int: return Skills.WINGS if k == Skills.PLACES else Skills.slots[k] if k >= 0 else -1
func _wait(i: int) -> float: var n := Skills.order(i); return waits[n] if n < waits.size() else 0.
func _paid(i: int) -> bool: return Settings.cheats or mana >= Skills.ACTIVE[i][1] or i == Skills.WINGS and flying
func ready_for(i: int) -> bool: return _paid(i) and _wait(i) <= 0. and (i == Skills.WINGS or not flying)


## Middle of a place, from the middle of the open book.
static func place(k: int) -> Vector2:
	if k == Skills.PLACES: return Vector2(0, -BOOK.y * .5 - 8)
	return Vector2((-172. if k % 4 < 2 else 86.) + (k % 2) * 86., -40. + (k / 4) * 84.)


## True if the event was for the book.
func input(e: InputEvent) -> bool:
	if not on: _held = false; return false
	if e is InputEventKey and not e.echo:
		var key: Key = e.physical_keycode
		if key == Skills.BOOK[1]:
			if e.pressed: _held = true; _time = 0.; pick = -1; _move = Vector2.ZERO
			elif _held:
				_held = false
				if pick >= 0: _use(pick)
				elif _time < SHORT and last >= 0: _use(last)
			return true
		if not e.pressed: return false
		if _held and key >= KEY_1 and key <= KEY_9: _held = false; _use(key - KEY_1); return true
		if key in Skills.CODES: _held = false; _use(Skills.CODES.find(key)); return true
		if key == Skills.WING_KEY[1]: _held = false; _use(Skills.PLACES); return true
	if not _held: return false
	if e is InputEventMouseMotion:
		_move = (_move + e.relative).clamp(-BOOK * .5, BOOK * .5); var best := INF
		if _move.length() > 16:
			for k in Skills.PLACES + 1:
				if skill_at(k) < 0: continue
				var far := (place(k) * Vector2(1, .8) - _move * 1.5).length() # a short flick is enough
				if far < best: best = far; pick = k
		return true
	if e is InputEventMouseButton:
		if e.pressed and e.button_index == MOUSE_BUTTON_LEFT and pick >= 0: _held = false; _use(pick)
		elif e.pressed and e.button_index == MOUSE_BUTTON_RIGHT: _held = false; pick = -1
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
	if not on: open = 0.; _held = false; return
	race = s.race; skin = Kit.skin(race); mana = s.mana; waits = s.waits; flying = s.flying


func _process(dt: float) -> void:
	if not on: return
	_time += dt; _poor = maxf(0., _poor - dt); open = move_toward(open, 1. if _held and _time > .05 else 0., dt * 11.)
	for k: int in _flash.keys(): _flash[k] = move_toward(_flash[k], 0., dt); if _flash[k] == 0.: _flash.erase(k)
	var key := hash([open, pick, int(mana), Array(waits).map(func(w: float) -> int: return int(w * 40)), Skills.slots, flying, race, size]) + (Time.get_ticks_msec() if _flash else 0)
	if key != _drawn: _drawn = key; queue_redraw()


func _draw() -> void:
	if not on: return
	var low := Vector2(size.x * .5, size.y - 34.)
	if open < 1.: _row(low, 1. - open)
	if open > 0.: _book(Vector2(size.x * .5, size.y - BOOK.y * .5 - 14. + (1. - open) * 60.), open)


## What is ready, at a glance.
func _row(c: Vector2, a: float) -> void:
	var all := range(Skills.PLACES + 1).filter(func(k: int) -> bool: return skill_at(k) >= 0)
	for n in all.size():
		var k: int = all[n]; var i := skill_at(k); var p := c + Vector2((n - (all.size() - 1) * .5) * 47., 0); _picture(i, p, 40., a * (.95 if ready_for(i) else .8), k, false)


func _book(c: Vector2, a: float) -> void:
	var tone := Color(1, 1, 1, a); draw_texture_rect(Kit.pic(race, "book"), Rect2(c - BOOK * .5, BOOK), false, tone)
	for k in Skills.PLACES + 1:
		var i := skill_at(k); var p := c + place(k)
		if i < 0: draw_rect(Rect2(p - Vector2.ONE * CELL * .5, Vector2.ONE * CELL), Color(skin.ink, .16 * a), false, 2.); continue
		_picture(i, p, CELL * (1.14 if k == pick else 1.), a, k, true)
	if pick < 0: return
	var i := skill_at(pick); var top := c + Vector2(0, -BOOK.y * .5 - (66 if pick == Skills.PLACES else 26)); var text: String = Skills.ALL[i][1]; var w := Kit.title.get_string_size(text, Kit.LEFT, -1, 27).x
	if pick != Skills.PLACES: top.y -= 26
	draw_texture_rect(Kit.BRUSH, Rect2(top.x - w * .5 - 60, top.y - 30, w + 130, 44), false, Color(.04, .03, .035, .8 * a)); Kit.text(self, Kit.title, top, text, 27, Color(skin.light, a), Kit.CENTER, 5)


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
