extends Control
## In-battle display. Pictures of the race's skin with shaders for everything that moves; the few text layers
## redraw only when their own values change. The interface is described in docs/ARCHITECTURE.md.

const Kit := preload("kit.gd")
const VIEW := deg_to_rad(75.)      # half of the angle the compass shows
const FEED_TIME := 6.
const HURT_TIME := 1.4
const UNFURL := .45
const LETTERS := "ABCDEFGHIJKLMNOP"
# Size of each picture on the screen; the openings below are the same in every skin.
const VITALS := Vector2(490, 170)
const SCORE := Vector2(310, 130)
const COMPASS := Vector2(660, 110)
const HEALTH := Rect2(130, 62, 310, 50)
const SCORE_BAR := Rect2(42, 58, 246, 14)     # mirrored for the enemy
const WINDOW := Rect2(38, 18, 584, 42)
const FLAG := Vector2(60, 90)
const BANNER := Vector2(1000, 150)

var race := ""
var skin := {}
var state := {}
var fills := {}                    # name: ColorRect behind an opening of the frames
var frames: Control
var bars_text: Control             # unit, health, healing packs
var items: Control
var top_text: Control              # scores, time
var strip: TextureRect
var flags: Array[TextureRect] = []    # hanging banners under the compass
var letters: Control
var markers: Array[TextureRect] = []  # the same flags on the compass
var aim: ColorRect                 # crosshair, hit marker, damage direction
var slain: Control
var log_box: Control
var cloth: Control                 # announcement
var cloth_text: Control
var edge: ColorRect

var bars_key := 0
var items_key := 0
var head_left := 0.
var top_key := 0
var edge_amount := 0.
var trail := 1.        # health bar part that was just lost
var hurt_flash := 0.
var hit_left := 0.
var kill_left := 0.
var streak := 0
var streak_left := 0.
var hurt_angles := Vector4.ZERO
var hurt_left := Vector4.ZERO
var next_hurt := 0
var kills: Array[Dictionary] = []
var messages: Array[Dictionary] = []
var message := {}
var message_time := 0.


func _ready() -> void:
	Kit.fit(self)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	edge = _rect(Kit.shader("edge"))
	edge.hide()
	for part: String in ["health", "score0", "score1"]: fills[part] = _rect(Kit.shader("liquid"))
	strip = TextureRect.new()
	strip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	strip.texture_repeat = TEXTURE_REPEAT_ENABLED
	strip.material = Kit.shader("strip", {"half_view": VIEW})
	_add(strip)
	frames = _layer(_draw_frames)
	bars_text = _layer(_draw_bars_text)
	items = _layer(_draw_items)
	top_text = _layer(_draw_top_text)
	letters = _layer(_draw_letters)
	aim = _rect(Kit.shader("aim", {"claw": preload("skins/shared/claw.png")}))
	aim.size = Vector2(480, 480)
	slain = _layer(_draw_slain)
	slain.hide()
	log_box = _layer(_draw_log)
	cloth = _layer(_draw_cloth)
	cloth.material = Kit.shader("cloth")
	cloth_text = _layer(_draw_cloth_text)
	cloth.hide()
	cloth_text.hide()
	resized.connect(_place)
	set_race("human")
	if get_tree().current_scene == self: add_child(load("res://ui/demo.gd").new())


func set_race(new_race: String) -> void:
	if new_race == race: return
	race = new_race if Kit.SKINS.has(new_race) else "human"
	skin = Kit.skin(race)
	strip.texture = Kit.pic(race, "strip")
	_dye(fills.health, skin.health, skin.kind)
	for team in 2: _dye(fills["score%d" % team], [Kit.DYE[team].darkened(.6), Kit.DYE[team].lightened(.25)], 3)
	fills.score0.material.set_shader_parameter("flip", 1.)
	aim.material.set_shader_parameter("blood", skin.blood)
	aim.material.set_shader_parameter("full", skin.accent)
	edge.material.set_shader_parameter("color", Color(skin.blood).darkened(.45))
	for f in flags + markers: f.texture = Kit.pic(race, "flag")
	_place()


func _dye(on: ColorRect, colors: Array, kind: int) -> void:
	on.material.set_shader_parameter("deep", colors[0])
	on.material.set_shader_parameter("bright", colors[1])
	on.material.set_shader_parameter("kind", kind)


func _layer(draw_with: Callable) -> Control:
	var c := Control.new()
	c.draw.connect(draw_with)
	_add(c)
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	return c


func _rect(mat: ShaderMaterial) -> ColorRect:
	var c := ColorRect.new()
	c.material = mat
	_add(c)
	return c


func _add(c: Control) -> void:
	c.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(c)


func _vitals_at() -> Vector2: return Vector2(12, size.y - 178)
func _compass_at() -> Vector2: return Vector2(size.x * .5 - COMPASS.x * .5, 6)
func _score_at(team: int) -> Vector2: return Vector2(size.x * .5 + (COMPASS.x * .5 - 12 if team == 1 else -COMPASS.x * .5 + 12 - SCORE.x), 8)


func _place() -> void:
	edge.position = Vector2.ZERO
	edge.size = size
	_fit(fills.health, Rect2(_vitals_at() + HEALTH.position, HEALTH.size))
	for team in 2:
		var r := SCORE_BAR
		if team == 1: r.position.x = SCORE.x - r.end.x
		_fit(fills["score%d" % team], Rect2(_score_at(team) + r.position, r.size))
	strip.position = _compass_at() + WINDOW.position
	strip.size = WINDOW.size
	aim.position = size * .5 - aim.size * .5
	for i in flags.size(): flags[i].position = _flag_at(i)
	for c: Control in [frames, bars_text, items, top_text, letters, slain, log_box, cloth, cloth_text]: c.queue_redraw()


func _fit(on: ColorRect, r: Rect2) -> void:
	on.position = r.position
	on.size = r.size
	on.material.set_shader_parameter("aspect", r.size.x / r.size.y)


## Called every frame with the battle state.
func update(s: Dictionary) -> void:
	state = s
	set_race(s.get("race", "human"))
	var share: float = clampf(s.hp / maxf(s.hp_max, 1.), 0., 1.)
	trail = maxf(share, trail - get_process_delta_time() * .45)
	var mat: ShaderMaterial = fills.health.material
	mat.set_shader_parameter("amount", share)
	mat.set_shader_parameter("trail", trail)
	strip.material.set_shader_parameter("yaw", s.yaw)
	mat = aim.material
	aim.visible = s.hp > 0.
	mat.set_shader_parameter("charge", s.charge)
	mat.set_shader_parameter("blocking", 1. if s.blocking else 0.)
	var key := hash([ceili(s.hp), s.hp_max, s.unit, s.packs])
	if key != bars_key:
		bars_key = key
		bars_text.queue_redraw()
	key = s.items.hash()
	var shows := head_left > 0.
	head_left -= get_process_delta_time()
	if key != items_key or shows and head_left <= 0.:
		items_key = key
		items.queue_redraw()
	key = hash([int(s.score.x), int(s.score.y), s.limit, s.pool, s.alive, int(s.time)])
	if key != top_key:
		top_key = key
		top_text.queue_redraw()
		for team in 2: fills["score%d" % team].material.set_shader_parameter("amount", minf(1., s.score[team] / maxf(s.limit, 1.)))
	_update_flags()
	var low := smoothstep(.4, .05, share) if s.hp > 0. else 1.
	var amount := snappedf(maxf(low, hurt_flash), .01)
	if amount != edge_amount:
		edge_amount = amount
		edge.visible = amount > 0.
		edge.material.set_shader_parameter("amount", amount)


func feed(killer: String, victim: String, team: int) -> void:
	kills.push_front({"killer": _short(killer), "victim": _short(victim), "team": team, "left": FEED_TIME})
	if kills.size() > 5: kills.resize(5)
	log_box.queue_redraw()


## An arrow in the head.
func head() -> void:
	head_left = .9
	items.queue_redraw()


func hit(kill: bool) -> void:
	hit_left = .25
	if kill:
		kill_left = 1.4
		streak = streak + 1 if streak_left > 0. else 1
		streak_left = 5.
		slain.show()
		slain.queue_redraw()


## angle in radians: 0 = from the front, positive = from the left.
func hurt(angle: float) -> void:
	hurt_angles[next_hurt] = angle
	hurt_left[next_hurt] = HURT_TIME
	next_hurt = (next_hurt + 1) % 4
	hurt_flash = .4


## team 0 or 1 gives the colour of the cloth, -1 leaves it undyed.
func announce(text: String, team: int) -> void:
	if messages.size() > 3: messages.pop_front()
	messages.push_back({"text": text, "team": team})


func _process(delta: float) -> void:
	hurt_flash = maxf(0., hurt_flash - delta)
	streak_left = maxf(0., streak_left - delta)
	hit_left = maxf(0., hit_left - delta)
	hurt_left = (hurt_left - Vector4.ONE * delta).max(Vector4.ZERO)
	var mat: ShaderMaterial = aim.material
	mat.set_shader_parameter("hit", minf(1., hit_left / .12))
	mat.set_shader_parameter("kill", 1. if kill_left > 1. else 0.)
	mat.set_shader_parameter("hurt_angles", hurt_angles)
	mat.set_shader_parameter("hurt_alphas", (hurt_left / .7).min(Vector4.ONE))
	if kill_left > 0.:
		kill_left -= delta
		slain.modulate.a = clampf(kill_left / .4, 0., 1.)
		if kill_left <= 0.: slain.hide()
	if not kills.is_empty():
		var fading := false
		for k in kills:
			k.left -= delta
			fading = fading or k.left < .8
		if fading:
			while not kills.is_empty() and kills[-1].left <= 0.: kills.pop_back()
			log_box.queue_redraw()
	_announce(delta)


func _announce(delta: float) -> void:
	if message.is_empty():
		if messages.is_empty(): return
		message = messages.pop_front()
		message_time = 0.
		cloth.material.set_shader_parameter("amount", 1. if message.team in [0, 1] else 0.)
		if message.team in [0, 1]: cloth.material.set_shader_parameter("dye", Kit.DYE[message.team])
		cloth.show()
		cloth_text.show()
		cloth_text.queue_redraw()
	if message_time < UNFURL: cloth.queue_redraw()
	message_time += delta
	var length := 3.4 if messages.is_empty() else 2.
	var fade := clampf((length - message_time) / .35, 0., 1.)
	cloth.modulate.a = minf(message_time / .1, fade)
	cloth_text.modulate.a = clampf((message_time - UNFURL * .6) / .25, 0., fade)
	if message_time >= length:
		message = {}
		cloth.hide()
		cloth_text.hide()


static func _short(s: String) -> String:
	return s if s.length() <= 20 else s.left(19) + "…"


func _letter(i: int) -> String:
	var flag_name: String = state.flags[i].name
	return flag_name if flag_name.length() == 1 else LETTERS[i % LETTERS.length()]


func _flag_at(i: int) -> Vector2:
	var step := minf(66., 330. / maxf(flags.size(), 1.))
	return Vector2(size.x * .5 + (i - (flags.size() - 1) * .5) * step - FLAG.x * .5, 72)


func _update_flags() -> void:
	var list: Array = state.flags
	if flags.size() != list.size():
		for old in flags + markers: old.queue_free()
		flags.clear()
		markers.clear()
		for i in list.size():
			for group: Array[TextureRect] in [flags, markers]:
				var f := TextureRect.new()
				f.texture = Kit.pic(race, "flag")
				f.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				f.size = FLAG if group == flags else FLAG * .42
				f.material = Kit.shader("cloth", {"top": .14, "sway": 1. if group == flags else 0.})
				_add(f)
				move_child(f, frames.get_index() + (0 if group == flags else 1))   # behind and in front of the compass
				group.push_back(f)
		for i in flags.size(): flags[i].position = _flag_at(i)
		letters.queue_redraw()
	var start := _compass_at() + WINDOW.position + Vector2(WINDOW.size.x * .5, 15)
	var yaw: float = state.yaw
	for i in list.size():
		var f: Dictionary = list[i]
		var p: float = f.progress
		var team: int = 0 if p > 0. else 1
		var mat: ShaderMaterial = flags[i].material
		mat.set_shader_parameter("dye", Kit.DYE[team])
		mat.set_shader_parameter("amount", absf(p))
		mat.set_shader_parameter("glow", 1. if f.contested else 0.)
		mat = markers[i].material
		mat.set_shader_parameter("dye", Kit.DYE[maxi(0, f.owner)])
		mat.set_shader_parameter("amount", 0. if f.owner < 0 else 1.)
		# A greater yaw turns left, so what lies at a smaller yaw is on the right. The drum squeezes its sides.
		var to: Vector2 = f.pos - state.pos
		var rel := wrapf(yaw - atan2(to.x, to.y), -PI, PI)
		var at := sin(clampf(rel / VIEW, -1., 1.) * PI * .5) * (WINDOW.size.x * .5 - 6.)
		markers[i].position = start + Vector2(at - FLAG.x * .21, 0)
		markers[i].modulate = Color.WHITE if absf(rel) < VIEW else Color(.6, .6, .6)


func _draw_frames() -> void:
	frames.draw_texture_rect(Kit.pic(race, "vitals"), Rect2(_vitals_at(), VITALS), false)
	for team in 2: frames.draw_texture_rect(Kit.pic(race, "score_r" if team else "score_l"), Rect2(_score_at(team), SCORE), false)
	frames.draw_texture_rect(Kit.pic(race, "compass"), Rect2(_compass_at(), COMPASS), false)


func _draw_bars_text() -> void:
	if state.is_empty(): return
	var o := _vitals_at()
	Kit.carved(bars_text, Kit.title, o + Vector2(142, 50), state.unit, 22, skin.light)
	Kit.text(bars_text, Kit.bold, o + Vector2(286, 98), "%d" % ceili(state.hp), 32, Color("fff6e4"), Kit.CENTER, 7)
	for i: int in state.packs:
		bars_text.draw_texture_rect(Kit.pic(race, "icon_pack"), Rect2(o + Vector2(140 + i * 42, 116), Vector2(52, 52)), false)


func _draw_items() -> void:
	if state.is_empty(): return
	var list: Array = state.items
	if head_left > 0.: Kit.text(items, Kit.title, size * .5 + Vector2(0, 74), "Headshot", 30, Color("ffd27a"), Kit.CENTER, 8)
	for it: Dictionary in list: # the same waiting time around the crosshair
		if it.active and it.get("wait", 0.) > .02: items.draw_arc(size * .5, 30., -PI / 2 - TAU * it.wait, -PI / 2, 40, Color(1, 1, 1, .55), 3., true)
	for i in list.size():
		var it: Dictionary = list[i]
		var side := 112. if it.active else 92.
		var c := Vector2(size.x - 80. - (list.size() - 1 - i) * 98., size.y - (84. if it.active else 72.))
		var empty: bool = it.ammo == 0
		var tone := Color.WHITE if it.active or it.get("on", false) else Color(.82, .8, .78)
		items.draw_texture_rect(Kit.pic(race, "slot_on" if it.active or it.get("on", false) else "slot"), Rect2(c - Vector2(side, side) * .5, Vector2(side, side)), false, tone)
		var pic := Kit.item_pic(race, it.name)
		if pic:
			var big := side * 1.08
			items.draw_texture_rect(pic, Rect2(c - Vector2(big, big) * .5, Vector2(big, big)), false, Color(.34, .3, .3) if empty else tone)
		var wait: float = it.get("wait", 0.0)
		if wait > .02: # what is left of the waiting time, like the hand of a clock
			var r := side * .40; var pie := PackedVector2Array([c]); var steps := maxi(2, int(40 * wait))
			for k in steps + 1: pie.append(c + Vector2.UP.rotated(-TAU * wait * k / steps) * r)
			items.draw_colored_polygon(pie, Color(.02, .015, .02, .62))
			items.draw_arc(c, r + 1, -PI / 2 - TAU * wait, -PI / 2, 48, Color(0, 0, 0, .6), 9., true)
			items.draw_arc(c, r + 1, -PI / 2 - TAU * wait, -PI / 2, 48, skin.accent, 5., true)
		if list.size() > 1: Kit.text(items, Kit.bold, c + Vector2(-side * .47, side * .5), it.get("key", str(i + 1)), 21, skin.accent, Kit.LEFT, 6)
		if it.ammo >= 0: Kit.text(items, Kit.bold, c + Vector2(side * .5, side * .5), str(it.ammo), 28, Color("ff6a52") if empty else Color("fff6e4"), Kit.RIGHT, 8)
		if it.active: Kit.text(items, Kit.title, c + Vector2(0, -side * .5 - 12), it.name, 22, skin.light, Kit.CENTER, 7)


func _draw_top_text() -> void:
	if state.is_empty(): return
	for team in 2:
		var o := _score_at(team)
		var near := 38. if team else SCORE.x - 38.     # side next to the compass
		var far := SCORE.x - 54. if team else 54.
		var a := Kit.LEFT if team else Kit.RIGHT
		var b := Kit.RIGHT if team else Kit.LEFT
		Kit.carved(top_text, Kit.title, o + Vector2(near, 46), str(int(state.score[team])), 36, skin.light, a)
		Kit.carved(top_text, Kit.title, o + Vector2(far, 43), "Enemy" if team else "Allies", 22, Kit.DYE[team].lightened(.55), b)
		# Living soldiers and those still to come, written on paper.
		var left := 52. if team else 66.
		for k in 2:
			var at := o + Vector2(left + 12 + k * 98, 102)
			Kit.icon(top_text, Kit.ICONS.banner if k else Kit.ICONS.helmet, at, 20, Color(skin.ink, .85), false)
			Kit.carved(top_text, Kit.bold, at + Vector2(16, 8), ("+%d" % state.pool[team]) if k else str(state.alive[team]), 23, skin.ink, Kit.LEFT, false)
	var o := _compass_at()
	Kit.carved(top_text, Kit.bold, o + Vector2(104, 89), "to %d" % state.limit if state.mode < 2 else "slain", 21, skin.ink, Kit.CENTER, false)
	Kit.carved(top_text, Kit.bold, o + Vector2(558, 89), Kit.clock(state.left if state.left >= 0. else state.time), 21, skin.ink, Kit.CENTER, false)


func _draw_letters() -> void:
	if state.is_empty(): return
	for i in flags.size():
		Kit.text(letters, Kit.title, _flag_at(i) + Vector2(FLAG.x * .5, 50), _letter(i), 25, Color("fff4dc"), Kit.CENTER, 5)


func _draw_slain() -> void:
	var c := size * .5
	var s := "Slain" if streak < 2 else "Slain  x%d" % streak
	var w := Kit.title.get_string_size(s, Kit.LEFT, -1, 25).x + 90.
	slain.draw_texture_rect(Kit.BRUSH, Rect2(c + Vector2(-w * .5, 70), Vector2(w * 1.08, 42)), false, Color(.24, .01, .01, .85))
	Kit.carved(slain, Kit.title, c + Vector2(0, 100), s, 25, Color("ffe9d0"), Kit.CENTER)


func _draw_log() -> void:
	var y := 148.
	for k in kills:
		var a: float = clampf(k.left / .8, 0., 1.)
		var mine: bool = k.killer == "You" or k.victim == "You"
		var w1 := Kit.bold.get_string_size(k.killer, Kit.LEFT, -1, 23).x
		var w := w1 + Kit.bold.get_string_size(k.victim, Kit.LEFT, -1, 23).x + 56.
		var x := size.x - 40. - w
		log_box.draw_texture_rect(Kit.BRUSH, Rect2(x - 34, y - 2, w + 96, 40), false, Color(.3, .16, .03, .92 * a) if mine else Color(.045, .035, .035, .82 * a))
		log_box.draw_string(Kit.bold, Vector2(x, y + 26), k.killer, Kit.LEFT, -1, 23, Color(Kit.TEAM[k.team].lightened(.35), a))
		var tool: String = k.killer
		if k.killer == "You":
			for it: Dictionary in state.get("items", []):
				if it.active: tool = it.name
		log_box.draw_texture_rect(Kit.item_pic(race, tool), Rect2(x + w1 + 8, y - 2, 40, 40), false, Color(1.25, 1.25, 1.25, a))
		log_box.draw_string(Kit.bold, Vector2(x + w1 + 56, y + 26), k.victim, Kit.LEFT, -1, 23, Color(Kit.TEAM[1 - k.team].lightened(.35), a))
		y += 41.


## The cloth rolls out from its middle; the ends keep their shape.
func _draw_cloth() -> void:
	if message.is_empty(): return
	var tex := Kit.pic(race, "banner")
	var t := clampf(message_time / UNFURL, 0., 1.)
	var end := 170.
	var inner := maxf(180., Kit.title.get_string_size(message.text, Kit.LEFT, -1, _title_size()).x - 20.) * (1. - pow(1. - t, 3.))
	var k := tex.get_width() / BANNER.x
	var x := size.x * .5 - inner * .5
	for part: Array in [[x - end, end, 0., end], [x, inner, end, BANNER.x - 2. * end], [x + inner, end, BANNER.x - end, end]]:
		if part[1] > 0.: cloth.draw_texture_rect_region(tex, Rect2(part[0], 186, part[1], BANNER.y * .8), Rect2(part[2] * k, 0, part[3] * k, tex.get_height()))


func _title_size() -> int:
	var w := Kit.title.get_string_size(message.text, Kit.LEFT, -1, 44).x
	return 44 if w < 900. else int(44. * 900. / w)


func _draw_cloth_text() -> void:
	if message.is_empty(): return
	var s := _title_size()
	Kit.carved(cloth_text, Kit.title, Vector2(size.x * .5, 246 + s * .35), message.text, s, Color("fdf0d2") if message.team in [0, 1] else skin.ink, Kit.CENTER, message.team in [0, 1])
