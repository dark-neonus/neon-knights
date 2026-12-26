extends Control
## The page of the hero's skills: four branches side by side, 1920 x 1080. Used by the title menu and the pause page.

const Kit := preload("res://ui/kit/kit.gd")
const HIGH := 158.
const SIDE := 116.
var race := "human"
var over := -1 ## skill under the pointer
var _t := 0.
var _flash := {} ## skill: seconds since it was learned


func _ready() -> void:
	size = Vector2(1920, 1080)
	mouse_exited.connect(func() -> void: over = -1)


func spot(i: int) -> Vector2:
	if i == Skills.WINGS: return Vector2(1352, 956)
	for b in 4:
		var k: int = Skills.TREE[b].find(i)
		if k == 0: return Vector2(255 + b * 470, 222)
		if k > 0: return Vector2(255 + b * 470 + (-98 if k % 2 else 98), 222 + (k + 1) / 2 * HIGH)
	return Vector2.ZERO


func _at(p: Vector2) -> int:
	for i in Skills.ALL.size(): if Rect2(spot(i) - Vector2.ONE * SIDE * .5, Vector2.ONE * SIDE).has_point(p): return i
	return -1


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion: over = _at(e.position)
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		var i := _at(e.position)
		if i < 0: return
		var had := Skills.ranks[i]
		if Skills.press(i) and Skills.ranks[i] > had: _flash[i] = 0.
		accept_event()


func _process(dt: float) -> void:
	if not is_visible_in_tree(): return
	_t += dt
	for k: int in _flash.keys():
		_flash[k] += dt
		if _flash[k] > .8: _flash.erase(k)
	queue_redraw()


func _draw() -> void:
	var light: Color = Kit.skin(race).light
	draw_rect(Rect2(-600, -600, 3200, 2400), Color(.02, .016, .03, .84))
	for b in 4:
		var c: Color = Skills.BRANCHES[b][1]; var x := 255. + b * 470
		for k in 12: draw_rect(Rect2(x - 215, 96 + k * 62.5, 430, 62.5), Color(c.r, c.g, c.b, .115 * (1. - k / 13.)))
		draw_rect(Rect2(x - 215, 96, 430, 750), Color(c, .42), false, 2.)
		draw_rect(Rect2(x - 209, 102, 418, 738), Color(c, .14), false, 1.)
		Kit.carved(self, Kit.title, Vector2(x, 142), Skills.BRANCHES[b][0], 40, c.lightened(.35), Kit.CENTER)
		for i: int in Skills.TREE[b]:
			var up: int = Skills.before(i)
			if up < 0: continue
			var p := spot(up); var q := spot(i); var lit: bool = Skills.ranks[up] > 0
			var way := PackedVector2Array([p, Vector2(p.x, (p.y + q.y) * .5), Vector2(q.x, (p.y + q.y) * .5), q])
			draw_polyline(way, Color(0, 0, 0, .7), 11., true)
			draw_polyline(way, Color(c, .95) if Skills.ranks[i] > 0 else Color(c, .5) if lit else Color(.3, .28, .3), 5., true)
			if lit and Skills.ranks[i] > 0: # light that wanders down the vein
				var s := fmod(_t * .5 + i * .37, 1.); var y := lerpf(p.y, q.y, s)
				draw_circle(Vector2(p.x if s < .5 else q.x, y), 5., c.lightened(.6))
		for i: int in Skills.TREE[b]: _node(i, c)
	var l := Skills.level(); var n := Skills.left()
	Kit.carved(self, Kit.title, Vector2(960, 62), "The Hero's Skills", 50, light, Kit.CENTER)
	Kit.text(self, Kit.bold, Vector2(42, 58), "Level %d" % l[0], 32, light)
	draw_rect(Rect2(170, 38, 300, 20), Color(0, 0, 0, .7)); draw_rect(Rect2(173, 41, 294. * l[1] / l[2], 14), Kit.GOLD); draw_rect(Rect2(170, 38, 300, 20), Color(Kit.GOLD, .6), false, 2.)
	Kit.text(self, Kit.body, Vector2(484, 57), "%d / %d" % [l[1], l[2]], 24, Kit.DIM)
	Kit.text(self, Kit.bold, Vector2(1878, 58), "Cheats: every skill is free" if Settings.cheats else "%d point%s to spend" % [n, "" if n == 1 else "s"] if n else "No points left", 32, Kit.GOLD if n else Kit.DIM, Kit.RIGHT)
	draw_rect(Rect2(1270, 858, 610, 196), Color(.03, .022, .03, .9)); draw_rect(Rect2(1270, 858, 610, 196), Color(Kit.GOLD, .45), false, 2.)
	_node(Skills.WINGS, Kit.GOLD); Kit.carved(self, Kit.title, Vector2(1440, 930), "Wings", 32, light); Kit.text(self, Kit.body, Vector2(1440, 966), "Known to every hero", 22, Kit.DIM); Kit.text(self, Kit.body, Vector2(1440, 996), "20 mana, then 2.5 a second", 22, Color(.62, .78, 1))
	_about(light)


func _node(i: int, c: Color) -> void:
	var p := spot(i); var r: int = Skills.ranks[i]; var free: bool = Skills.can(i); var active: bool = Skills.ACTIVE.has(i)
	var side := SIDE * (1.07 if i == over else 1.); var box := Rect2(p - Vector2.ONE * side * .5, Vector2.ONE * side)
	draw_texture_rect(Kit.GLOW, box.grow(34 if r else 24), false, Color(c, .75 if r else .30 + .22 * sin(_t * 3.) if free else .0))
	draw_rect(box.grow(7), Color(.02, .015, .02)); draw_rect(box.grow(5), c.darkened(.15) if r else Color(.42, .38, .36) if free else Color(.2, .18, .19))
	draw_rect(box.grow(2), Color(.03, .02, .03))
	draw_texture_rect(Skills.pic(i), box, false, Color.WHITE if r else Color(.62, .60, .62) if free else Color(.24, .23, .26))
	draw_line(box.position, box.position + Vector2(side, 0), Color(1, 1, 1, .35 if r else .12), 2.)
	if active: # corners of the skills that are used with a key
		for s: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			var q := p + s * (side * .5 + 5); draw_colored_polygon(PackedVector2Array([q + s * 5, q - Vector2(s.x * 20, 0), q - Vector2(0, s.y * 20)]), Kit.GOLD if r else Color(.45, .38, .26))
	if active: # its price in mana
		var q := p + Vector2(side * .5 - 12, side * .5 - 10); draw_circle(q, 18., Color(.02, .04, .13)); draw_arc(q, 18., 0, TAU, 28, Color(.36, .60, 1) if r else Color(.24, .30, .44), 2.5, true); Kit.text(self, Kit.bold, q + Vector2(0, 7), str(Skills.ACTIVE[i][1]), 22, Color(.80, .90, 1) if r else Color(.5, .55, .66), Kit.CENTER, 0)
	if i in Skills.ROOTS:
		for k in 3: draw_circle(p + Vector2((k - 1) * 22, side * .5 + 1), 9., Color.BLACK); draw_circle(p + Vector2((k - 1) * 22, side * .5 + 1), 6.5, c.lightened(.3) if k < r else Color(.25, .23, .24))
	if i in Skills.slots or i == Skills.WINGS:
		var q := p + Vector2(side * .5 - 8, -side * .5 + 8)
		draw_circle(q, 20., Color.BLACK); draw_circle(q, 17., Kit.GOLD); Kit.text(self, Kit.bold, q + Vector2(0, 9), Skills.WING_KEY[0] if i == Skills.WINGS else Skills.KEYS[Skills.slots.find(i)], 26, Color(.12, .07, .03), Kit.CENTER, 0)
	if _flash.has(i): var f: float = _flash[i] / .8; draw_rect(box.grow(f * 46), Color(c.lightened(.5), 1. - f), false, 7.); draw_rect(box, Color(1, 1, 1, .8 * (1. - f)))


func _about(light: Color) -> void:
	draw_rect(Rect2(40, 858, 1210, 196), Color(.03, .022, .03, .9)); draw_rect(Rect2(40, 858, 1210, 196), Color(Kit.GOLD, .45), false, 2.)
	if over < 0:
		Kit.text(self, Kit.bold, Vector2(70, 906), "Only the hero has these skills, whichever people he belongs to.", 28, light)
		Kit.text(self, Kit.body, Vector2(70, 948), "Golden corners: a spell that costs mana. Eight of them fit into the book: hold Q in battle and pick one, or use its letter. Press one to take it out or put it in.", 23, Kit.DIM)
		Kit.text(self, Kit.body, Vector2(70, 984), "Mana: 100, one comes back each second, two with every enemy slain. Experience: 100 for a battle won, 35 for one lost, 1 for every enemy slain.", 23, Kit.DIM)
		return
	var a: Array = Skills.ALL[over]; var r: int = Skills.ranks[over]
	draw_texture_rect(Skills.pic(over), Rect2(58, 876, 160, 160), false)
	Kit.carved(self, Kit.title, Vector2(244, 912), a[1], 36, light)
	draw_multiline_string(Kit.body, Vector2(244, 950), a[2], Kit.LEFT, 980, 23, 2, light)
	var kind := ("Takes %d mana" % Skills.ACTIVE[over][1] + ("" if Skills.ACTIVE[over][0] < 2 else ", ready again after %d seconds" % Skills.ACTIVE[over][0])) if Skills.ACTIVE.has(over) else "Rank %d of 3, always at work" % r if over in Skills.ROOTS else "Always at work"
	Kit.text(self, Kit.body, Vector2(244, 1008), kind, 23, Kit.DIM)
	var now := ""
	if over == Skills.WINGS: now = "On key %s, and between the pages of the book" % Skills.WING_KEY[0]
	elif Skills.can(over): now = "Press to learn"
	elif r > 0: now = ("In the book, key %s. Press to take it out" % Skills.KEYS[Skills.slots.find(over)] if over in Skills.slots else "Press to put it into the book" if -1 in Skills.slots else "The book is full: press one of the eight first") if Skills.ACTIVE.has(over) else "Learned"
	elif Skills.ranks[Skills.before(over)] == 0 if Skills.before(over) >= 0 else false: now = "First learn " + Skills.ALL[Skills.before(over)][1]
	else: now = "No points left"
	Kit.text(self, Kit.bold, Vector2(244, 1038), now, 25, Kit.GOLD)
