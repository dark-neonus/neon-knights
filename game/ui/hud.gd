extends Control
## In-battle display. Each part is one node that redraws only when its own values change.
## The interface is described in docs/ARCHITECTURE.md.

const Kit := preload("kit.gd")
const VIEW := deg_to_rad(75.)      # half of the angle the compass shows
const COMPASS := Vector2(640, 56)
const SIDE := Vector2(310, 104)
const FEED_TIME := 6.
const HURT_TIME := 1.2
const LETTERS := "ABCDEFGHIJKLMNOP"
const POINTS := [["S", 0.], ["SE", PI / 4], ["E", PI / 2], ["NE", PI * .75], ["N", PI], ["NW", -PI * .75], ["W", -PI / 2], ["SW", -PI / 4]]

var state := {}
var bars: Control      # health, stamina, unit, healing packs
var items: Control
var top: Control       # scores and flags
var compass: Control
var aim: Control       # crosshair, hit marker, damage direction
var log_box: Control
var banner: Control
var edge: ColorRect

var bars_key := 0
var items_key := 0
var top_key := 0
var compass_key := 0
var aim_key := 0
var edge_amount := 0.
var trail := 1.        # health bar part that was just lost
var hurt_flash := 0.
var hit_left := 0.
var kill_left := 0.
var streak := 0
var streak_left := 0.
var hurts: Array[Vector2] = []     # angle, time left
var kills: Array[Dictionary] = []
var messages: Array[Dictionary] = []
var message := {}
var message_time := 0.

var panel := Kit.box(Color(Kit.INK, .66), Color(Kit.GOLD, .5), 2, 10)
var groove := Kit.box(Color(.03, .025, .03, .85), Color(0, 0, 0, .9), 2, 4)
var slot := Kit.box(Color(Kit.INK, .66), Color(Kit.GOLD, .35), 2, 9)
var slot_on := Kit.box(Color(.36, .25, .1, .85), Color("ffdf9a"), 3, 9)
var row := Kit.box(Color(Kit.INK, .6), Color.TRANSPARENT, 0, 6)
var row_mine := Kit.box(Color(.3, .21, .08, .8), Kit.GOLD, 2, 6)


func _ready() -> void:
	Kit.fit(self)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	edge = ColorRect.new()
	var mat := ShaderMaterial.new()
	mat.shader = preload("edge.gdshader")
	edge.material = mat
	edge.hide()
	_add(edge)
	bars = _layer(_draw_bars)
	items = _layer(_draw_items)
	top = _layer(_draw_top)
	compass = _layer(_draw_compass)
	aim = _layer(_draw_aim)
	log_box = _layer(_draw_log)
	banner = _layer(_draw_banner)
	banner.hide()
	resized.connect(_redraw_all)
	if get_tree().current_scene == self: add_child(load("res://ui/demo.gd").new())


func _layer(draw_with: Callable) -> Control:
	var c := Control.new()
	c.draw.connect(draw_with)
	_add(c)
	return c


func _add(c: Control) -> void:
	c.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(c)
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)


func _redraw_all() -> void:
	banner.pivot_offset = Vector2(size.x * .5, 236)
	for c: Control in [bars, items, top, compass, aim, log_box, banner]: c.queue_redraw()


## Called every frame with the battle state.
func update(s: Dictionary) -> void:
	state = s
	var share: float = clampf(s.hp / maxf(s.hp_max, 1.), 0., 1.)
	trail = maxf(share, minf(trail, 1.) - get_process_delta_time() * .45) if trail > share else share
	var key := hash([ceili(s.hp), s.hp_max, int(s.stamina * 200.), int(trail * 300.), s.unit, s.packs, s.blocking])
	if key != bars_key:
		bars_key = key
		bars.queue_redraw()
	key = s.items.hash()
	if key != items_key:
		items_key = key
		items.queue_redraw()
	key = hash([int(s.score.x), int(s.score.y), s.limit, s.pool, s.alive, int(s.time), s.flags.hash()])
	if key != top_key:
		top_key = key
		top.queue_redraw()
	key = hash([snappedf(s.yaw, .001), s.pos.snappedf(.25), top_key])
	if key != compass_key:
		compass_key = key
		compass.queue_redraw()
	key = hash([int(s.charge * 100.), s.blocking, s.hp > 0.])
	if key != aim_key:
		aim_key = key
		aim.queue_redraw()
	var low := smoothstep(.4, .05, share) * .85 if s.hp > 0. else .85
	var amount := snappedf(maxf(low, hurt_flash), .01)
	if amount != edge_amount:
		edge_amount = amount
		edge.visible = amount > 0.
		edge.material.set_shader_parameter("amount", amount)


func feed(killer: String, victim: String, team: int) -> void:
	kills.push_front({"killer": _short(killer), "victim": _short(victim), "team": team, "left": FEED_TIME})
	if kills.size() > 6: kills.resize(6)
	log_box.queue_redraw()


func hit(kill: bool) -> void:
	hit_left = .22
	if kill:
		kill_left = 1.4
		streak = streak + 1 if streak_left > 0. else 1
		streak_left = 5.
	aim.queue_redraw()


## angle in radians: 0 = from the front, positive = from the left.
func hurt(angle: float) -> void:
	if hurts.size() > 5: hurts.pop_front()
	hurts.push_back(Vector2(angle, HURT_TIME))
	hurt_flash = .55
	aim.queue_redraw()


## team 0 or 1 gives the colour, -1 is neutral.
func announce(text: String, team: int) -> void:
	if messages.size() > 3: messages.pop_front()
	messages.push_back({"text": text, "team": team})


func _process(delta: float) -> void:
	hurt_flash = maxf(0., hurt_flash - delta * 1.6)
	streak_left = maxf(0., streak_left - delta)
	if hit_left > 0. or kill_left > 0. or not hurts.is_empty():
		hit_left = maxf(0., hit_left - delta)
		kill_left = maxf(0., kill_left - delta)
		for i in range(hurts.size() - 1, -1, -1):
			hurts[i].y -= delta
			if hurts[i].y <= 0.: hurts.remove_at(i)
		aim.queue_redraw()
	if not kills.is_empty():
		var fading := false
		for k in kills:
			k.left -= delta
			fading = fading or k.left < .8
		if fading:
			while not kills.is_empty() and kills[-1].left <= 0.: kills.pop_back()
			log_box.queue_redraw()
	if message.is_empty():
		if messages.is_empty(): return
		message = messages.pop_front()
		message_time = 0.
		banner.show()
		banner.queue_redraw()
	message_time += delta
	var length := 3.2 if messages.is_empty() else 1.8
	banner.modulate.a = clampf(minf(message_time / .18, (length - message_time) / .4), 0., 1.)
	banner.scale = Vector2.ONE * (1. + .12 * maxf(0., 1. - message_time / .18))
	if message_time >= length:
		message = {}
		banner.hide()


static func _short(s: String) -> String:
	return s if s.length() <= 20 else s.left(19) + "…"


func _team(owner_id: int) -> Color:
	return Kit.TEAM[owner_id] if owner_id in [0, 1] else Kit.NEUTRAL


func _letter(i: int) -> String:
	var flag_name: String = state.flags[i].name
	return flag_name if flag_name.length() == 1 else LETTERS[i % LETTERS.length()]


func _bar(on: Control, r: Rect2, share: float, color: Color, from_right := false) -> void:
	on.draw_style_box(groove, r)
	var inner := r.grow(-3)
	var w := inner.size.x * clampf(share, 0., 1.)
	if w < 1.: return
	var x := inner.end.x - w if from_right else inner.position.x
	on.draw_rect(Rect2(x, inner.position.y, w, inner.size.y), color)
	on.draw_rect(Rect2(x, inner.position.y, w, inner.size.y * .4), Color(1, 1, 1, .22))


func _draw_bars() -> void:
	if state.is_empty(): return
	var o := Vector2(32, size.y - 156)
	bars.draw_style_box(panel, Rect2(o, Vector2(430, 124)))
	var hp: float = state.hp
	var full: float = maxf(state.hp_max, 1.)
	Kit.text(bars, Kit.title, o + Vector2(20, 34), state.unit, 23, Kit.GOLD, Kit.LEFT, 4)
	for i: int in state.packs:
		Kit.icon(bars, Kit.ICONS.pack, o + Vector2(402 - i * 32, 26), 24, Kit.GREEN)
	if state.blocking: Kit.icon(bars, Kit.ICONS.shield, o + Vector2(394 - int(state.packs) * 32, 26), 26, Kit.PAPER)
	var r := Rect2(o + Vector2(18, 48), Vector2(394, 34))
	bars.draw_style_box(groove, r)
	var inner := r.grow(-3)
	if trail > hp / full: bars.draw_rect(Rect2(inner.position, Vector2(inner.size.x * trail, inner.size.y)), Color("f7d9a0"))
	var w := inner.size.x * clampf(hp / full, 0., 1.)
	bars.draw_rect(Rect2(inner.position, Vector2(w, inner.size.y)), Kit.RED if hp / full < .35 else Color("b93328"))
	bars.draw_rect(Rect2(inner.position, Vector2(w, inner.size.y * .4)), Color(1, 1, 1, .16))
	Kit.text(bars, Kit.bold, o + Vector2(215, 74), "%d / %d" % [ceili(hp), ceili(full)], 25, Color.WHITE, Kit.CENTER, 6)
	_bar(bars, Rect2(o + Vector2(18, 90), Vector2(394, 18)), state.stamina, Color("e0b43f") if state.stamina > .2 else Color("a8763a"))


func _draw_items() -> void:
	if state.is_empty() or state.items.is_empty(): return
	var list: Array = state.items
	var step := 92.
	var x := size.x - 32. - step * list.size() + (step - 82.)
	var y := size.y - 114.
	for i in list.size():
		var it: Dictionary = list[i]
		var r := Rect2(x + i * step, y, 82, 82)
		items.draw_style_box(slot_on if it.active else slot, r)
		var empty: bool = it.ammo == 0
		Kit.icon(items, Kit.icon_for(it.name), r.get_center() + Vector2(4, 0 if it.ammo < 0 else -4), 46,
			Color(Kit.RED, .7) if empty else Color.WHITE if it.active else Color(Kit.PAPER, .75))
		Kit.text(items, Kit.bold, r.position + Vector2(9, 23), str(i + 1), 20, Kit.GOLD, Kit.LEFT, 4)
		if it.ammo >= 0:
			Kit.text(items, Kit.bold, r.end - Vector2(8, 8), str(it.ammo), 24, Kit.RED if empty else Color.WHITE, Kit.RIGHT, 6)
		if it.active: Kit.text(items, Kit.title, Vector2(size.x - 34, y - 14), it.name, 23, Kit.PAPER, Kit.RIGHT, 7)


func _draw_top() -> void:
	if state.is_empty(): return
	var mid := size.x * .5
	for team in 2:
		var right := team == 1
		var x := mid + COMPASS.x * .5 + 12 if right else mid - COMPASS.x * .5 - 12 - SIDE.x
		var color: Color = Kit.TEAM[team]
		top.draw_style_box(panel, Rect2(x, 16, SIDE.x, SIDE.y))
		var near := x + 18 if right else x + SIDE.x - 18      # side next to the compass
		var far := x + SIDE.x - 18 if right else x + 18
		var a := Kit.LEFT if right else Kit.RIGHT
		var b := Kit.RIGHT if right else Kit.LEFT
		Kit.text(top, Kit.bold, Vector2(near, 55), str(int(state.score[team])), 42, Color.WHITE, a, 6)
		Kit.text(top, Kit.title, Vector2(far, 50), "Enemy" if right else "Allies", 22, color.lightened(.25), b, 5)
		_bar(top, Rect2(x + 16, 64, SIDE.x - 32, 16), state.score[team] / maxf(state.limit, 1.), color, not right)
		var at := x + 34.
		Kit.icon(top, Kit.ICONS.helmet, Vector2(at, 101), 22, Kit.PAPER)
		Kit.text(top, Kit.bold, Vector2(at + 18, 108), str(state.alive[team]), 23, Kit.PAPER, Kit.LEFT, 5)
		at = x + 174.
		Kit.icon(top, Kit.ICONS.banner, Vector2(at, 101), 22, Kit.PAPER)
		Kit.text(top, Kit.bold, Vector2(at + 18, 108), "+%d" % state.pool[team], 23, Kit.RED.lightened(.2) if state.pool[team] <= 0 else Kit.PAPER, Kit.LEFT, 5)
	Kit.text(top, Kit.bold, Vector2(mid - 314, 104), "First to %d" % state.limit, 22, Kit.PAPER, Kit.LEFT, 5)
	Kit.text(top, Kit.bold, Vector2(mid + 314, 104), Kit.clock(state.time), 24, Kit.PAPER, Kit.RIGHT, 5)
	var flags: Array = state.flags
	var step := minf(92., 400. / maxf(flags.size(), 1.))
	for i in flags.size():
		_flag(top, Vector2(mid + (i - (flags.size() - 1) * .5) * step, 106), i, 19.)


## Owner colour inside, capture progress as a ring in the colour of the side that is taking it.
func _flag(on: Control, at: Vector2, i: int, r: float, alpha := 1.) -> void:
	var f: Dictionary = state.flags[i]
	var c := _team(f.owner)
	on.draw_circle(at, r + 5, Color(Kit.INK, .85 * alpha), true, -1., true)
	on.draw_circle(at, r - 1, Color(c.darkened(.42 if f.owner >= 0 else .62), alpha), true, -1., true)
	on.draw_arc(at, r + 2, 0, TAU, 32, Color(Kit.GOLD if f.contested else c.darkened(.3), alpha), 3., true)
	var p: float = f.progress
	if absf(p) > .01 and absf(p) < .995:
		on.draw_arc(at, r + 2, -PI / 2, -PI / 2 + TAU * absf(p), 32, Color(_team(0 if p > 0. else 1).lightened(.15), alpha), 5., true)
	Kit.text(on, Kit.bold, at + Vector2(0, r * .42), _letter(i), int(r * 1.25), Color(1, 1, 1, alpha), Kit.CENTER, 4)


func _draw_compass() -> void:
	if state.is_empty(): return
	var mid := size.x * .5
	var half := COMPASS.x * .5
	var o := Vector2(mid - half, 16)
	compass.draw_style_box(panel, Rect2(o, COMPASS))
	var yaw: float = state.yaw
	var scale_x := (half - 20.) / VIEW
	# A greater yaw turns left, so what lies at a smaller yaw is on the right.
	for i in 24:
		var rel := wrapf(yaw - i * PI / 12, -PI, PI)
		if absf(rel) > VIEW or i % 3 == 0: continue
		var x := mid + rel * scale_x
		compass.draw_line(Vector2(x, 24), Vector2(x, 32), Color(Kit.PAPER, .55 * _fade(rel)), 2.)
	for p: Array in POINTS:
		var rel := wrapf(yaw - p[1], -PI, PI)
		if absf(rel) > VIEW: continue
		var main: bool = p[0].length() == 1
		Kit.text(compass, Kit.title, Vector2(mid + rel * scale_x, 40), p[0], 24 if main else 18,
			Color(Kit.GOLD if main else Kit.DIM, _fade(rel)), Kit.CENTER, 0)
	var pos: Vector2 = state.pos
	for i: int in state.flags.size():
		var f: Dictionary = state.flags[i]
		var to: Vector2 = f.pos - pos
		var rel := wrapf(yaw - atan2(to.x, to.y), -PI, PI)
		var inside := absf(rel) <= VIEW
		var at := Vector2(mid + clampf(rel, -VIEW, VIEW) * scale_x, 57)
		var c := _team(f.owner)
		if inside:
			compass.draw_colored_polygon([at + Vector2(-13, -9), at + Vector2(13, -9), at + Vector2(13, 5), at + Vector2(0, 12), at + Vector2(-13, 5)], c.darkened(.35))
			Kit.text(compass, Kit.bold, at + Vector2(0, 5), _letter(i), 19, Color.WHITE, Kit.CENTER, 3)
		else:
			var d := signf(rel) * 8.
			compass.draw_colored_polygon([at + Vector2(d, 0), at + Vector2(-d, -8), at + Vector2(-d, 8)], Color(c, .8))
	compass.draw_colored_polygon([Vector2(mid - 8, 13), Vector2(mid + 8, 13), Vector2(mid, 23)], Color.WHITE)


func _fade(rel: float) -> float:
	return clampf((VIEW - absf(rel)) / .25, 0., 1.)


func _draw_aim() -> void:
	if state.is_empty() or state.hp <= 0.: return
	var c := size * .5
	var ink := Color(0, 0, 0, .6)
	var charge: float = state.charge
	if state.blocking:
		aim.draw_arc(c, 17, PI * .75, PI * 1.25, 12, ink, 6., true)
		aim.draw_arc(c, 17, -PI * .25, PI * .25, 12, ink, 6., true)
		aim.draw_arc(c, 17, PI * .75, PI * 1.25, 12, Color.WHITE, 3., true)
		aim.draw_arc(c, 17, -PI * .25, PI * .25, 12, Color.WHITE, 3., true)
	else:
		# The marks close in while the bow is drawn.
		var gap := lerpf(9., 4., charge)
		var tint := Color.WHITE if charge < .99 else Kit.GOLD
		for d: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
			aim.draw_line(c + d * (gap - 1), c + d * (gap + 9), ink, 5.)
			aim.draw_line(c + d * gap, c + d * (gap + 8), tint, 2.)
	aim.draw_circle(c, 3.2, ink)
	aim.draw_circle(c, 1.8, Color.WHITE)
	if charge > .01:
		aim.draw_arc(c, 27, 0, TAU, 40, Color(0, 0, 0, .35), 6., true)
		aim.draw_arc(c, 27, -PI / 2, -PI / 2 + TAU * charge, 40, Kit.GOLD if charge > .99 else Kit.PAPER, 4., true)
	if hit_left > 0.:
		var a := minf(1., hit_left / .12)
		var kill := kill_left > 1.
		var reach := 28. if kill else 22.
		for d: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			var n := d.normalized()
			aim.draw_line(c + n * 11., c + n * (reach + 1), Color(0, 0, 0, .6 * a), 6.)
			aim.draw_line(c + n * 12., c + n * reach, Color(Kit.RED if kill else Color.WHITE, a), 3.)
	if kill_left > 0.:
		var a := minf(1., kill_left / .4)
		var s := "Slain" if streak < 2 else "Slain x%d" % streak
		var half := Kit.title.get_string_size(s, Kit.LEFT, -1, 24).x * .5
		Kit.icon(aim, Kit.ICONS.skull, c + Vector2(-half - 4, 92), 26, Color(Kit.RED.lightened(.15), a))
		Kit.text(aim, Kit.title, c + Vector2(18, 100), s, 24, Color(Kit.PAPER, a), Kit.CENTER, 7)
	for h in hurts:
		var a := minf(1., h.y / .6)
		var at := -PI / 2 - h.x
		aim.draw_arc(c, 170, at - .3, at + .3, 20, Color(0, 0, 0, .4 * a), 16., true)
		aim.draw_arc(c, 170, at - .28, at + .28, 20, Color(Kit.RED, .9 * a), 9., true)


func _draw_log() -> void:
	var y := 140.
	for k in kills:
		var a: float = clampf(k.left / .8, 0., 1.)
		var c: Color = _team(k.team)
		var v: Color = _team(1 - k.team)
		var w1 := Kit.bold.get_string_size(k.killer, Kit.LEFT, -1, 22).x
		var w2 := Kit.bold.get_string_size(k.victim, Kit.LEFT, -1, 22).x
		var w := w1 + w2 + 68.
		var x := size.x - 32. - w
		var box: StyleBoxFlat = row_mine if k.killer == "You" or k.victim == "You" else row
		log_box.draw_set_transform(Vector2.ZERO)
		if a > .3: log_box.draw_style_box(box, Rect2(x, y, w, 34))
		Kit.text(log_box, Kit.bold, Vector2(x + 14, y + 25), k.killer, 22, Color(c.lightened(.3), a), Kit.LEFT, 4)
		Kit.icon(log_box, Kit.ICONS.sword, Vector2(x + w1 + 34, y + 17), 22, Color(Kit.PAPER, a))
		Kit.text(log_box, Kit.bold, Vector2(x + w1 + 54, y + 25), k.victim, 22, Color(v.lightened(.3), a), Kit.LEFT, 4)
		y += 40.


func _draw_banner() -> void:
	if message.is_empty(): return
	var c: Color = Kit.TEAM[message.team] if message.team in [0, 1] else Kit.GOLD
	var mid := size.x * .5
	var font_size := 46
	var w := Kit.title.get_string_size(message.text, Kit.LEFT, -1, font_size).x
	if w > 1100.:
		font_size = int(font_size * 1100. / w)
		w = 1100.
	var half := w * .5 + 130.
	# Band that fades out to both ends.
	for side: float in [-1., 1.]:
		var ink := Color(Kit.INK, .66)
		var none := Color(Kit.INK, 0)
		var x := mid + side * half
		banner.draw_polygon([Vector2(mid, 200), Vector2(x, 200), Vector2(x, 272), Vector2(mid, 272)], [ink, none, none, ink])
		for y: float in [200., 270.]:
			banner.draw_polygon([Vector2(mid, y), Vector2(x, y), Vector2(x, y + 3), Vector2(mid, y + 3)], [c, Color(c, 0), Color(c, 0), c])
	Kit.text(banner, Kit.title, Vector2(mid, 236 + font_size * .36), message.text, font_size, c.lightened(.45), Kit.CENTER, 8)
