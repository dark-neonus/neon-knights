extends Control
## In-battle display. Pictures of the race's skin with shaders for everything that moves; the few text layers
## redraw only when their own values change. The interface is described in docs/ARCHITECTURE.md.

const Kit := preload("res://ui/kit/kit.gd")
const VIEW := deg_to_rad(75.)      # half of the angle the compass shows
const FEED_TIME := 6.
const HURT_TIME := 1.4
const UNFURL := .45
const FEW := 10                    # from here on the last enemies are marked, if the battle does not say otherwise (`few`, see exodus.rs)
const ORDER_TIME := 5.
const Chart := preload("res://ui/hud/map.gd")
const Cfg := preload("res://profile/settings.gd")
const Marks := preload("res://ui/hud/marks.gd")
# Size of each picture on the screen; the openings below are the same in every skin.
const VITALS := Vector2(410, 118)
const HEALTH := Rect2(108, 46, 284, 34)
const TROUGH := Vector2(300, 36)
const BEAST_BAR := Rect2(14, 13, 272, 10)
const TOP := Vector2(1040, 104)               # scores and compass, one piece
const SCORE_BAR := Rect2(20, 50, 204, 11)     # mirrored for the enemy
const WINDOW := Rect2(262, 16, 516, 36)
const FLAG := Vector2(38, 57)
const HANG := 70.                             # height at which flags and castles hang under the compass
const BANNER := Vector2(1000, 150)

var race := ""
var skin := {}
var state := {}
var fills := {}                    # name: ColorRect behind an opening of the frames
var frames: Control
var bars_text: Control             # unit, health, healing packs
var items: Control
var top_text: Control              # scores, time
var clock: Control                 # the hour of the day
var hour := -1.0:
	set(h):
		if clock and int(h * 60.0) != int(hour * 60.0): clock.queue_redraw()
		hour = h
var strip: TextureRect
var marks: Array[Dictionary] = []     # flags and castles under the compass: {node, tick, wide, x, flag or castle; a flag over a keep also has keep}
var marked := 0                         # flags and castles they were made for
var chart := Chart.new()              # the map in the corner
var foes_layer: Control               # the last enemies
var beast_frame: Control
var signs := Marks.new()              # over the soldiers' heads, in the world
var order_line: Control            # the commanders' last word
var book := preload("res://ui/hud/spellbook.gd").new()
var speed := preload("res://ui/hud/speed.gd").new() # how fast the player moves
var mana_text: Control
var mana_key := 0
var aim: ColorRect                 # crosshair, hit marker, damage direction
var slain: Control
var log_box: Control
var cloth: Control                 # announcement
var cloth_text: Control
var edge: ColorRect

var known := false     # learn() was called
var land := {}         # bases, castles
var foes := PackedVector3Array()
var last := PackedVector4Array()   # the last enemies in groups, w: how many
var seen := PackedVector4Array()   # the same, moving smoothly
var few := false
var map_was := -1
var looked := Vector3.INF   # place and direction for which the marks were last laid out
var settled := 0.
var told := false
var help := false      # F1 was pressed; the battle opens the page and clears it
var order_text := ""
var order_side := 0
var order_left := 0.
var bars_key := 0
var items_key := 0
var head_left := 0.
var top_key := 0
var edge_amount := 0.
var trail := 1.        # health bar part that was just lost
const HARM := Color("8c0a05")
var hurt_flash := 0.
var hit_left := 0.
var glint_left := 0.          # the charge is full
var _hit_frame := -1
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
	for part: String in ["health", "beast", "mana", "score0", "score1"]: fills[part] = _rect(Kit.shader("liquid"))
	strip = TextureRect.new()
	strip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	strip.texture_repeat = TEXTURE_REPEAT_ENABLED
	strip.material = Kit.shader("strip", {"half_view": VIEW})
	_add(strip)
	frames = _layer(_draw_frames)
	bars_text = _layer(_draw_bars_text)
	items = _layer(_draw_items)
	top_text = _layer(_draw_top_text)
	clock = _layer(_draw_clock)
	beast_frame = _layer(func() -> void:
		beast_frame.draw_texture_rect(Kit.pic(race, "trough"), Rect2(_beast_at(), TROUGH), false)
		Kit.text(beast_frame, Kit.bold, _beast_at() + Vector2(14, 7), "Your beast", 19, skin.light, Kit.LEFT, 6))
	mana_text = _layer(func() -> void:
		mana_text.draw_texture_rect(Kit.pic(race, "trough"), Rect2(_mana_at(), TROUGH), false)
		Kit.text(mana_text, Kit.bold, _mana_at() + Vector2(TROUGH.x - 18, 7), str(int(state.get("mana", 0.))), 21, Color("d3e4ff"), Kit.RIGHT, 6))
	add_child(book)
	book.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(chart)
	add_child(speed)
	add_child(signs)
	foes_layer = _layer(_draw_foes)
	order_line = _layer(_draw_order)
	order_line.hide()
	Cfg.load()
	aim = _rect(Kit.shader("aim", {"claw": preload("res://ui/art/skins/shared/claw.png")}))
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
	if get_tree().current_scene == self: add_child(load("res://tests/ui_demo.gd").new())


func set_race(new_race: String) -> void:
	if new_race == race: return
	race = new_race if Kit.SKINS.has(new_race) else "human"
	skin = Kit.skin(race)
	strip.texture = Kit.pic(race, "strip")
	_dye(fills.health, skin.health, skin.kind)
	_dye(fills.beast, [Color("4a2c08"), Color("d99a3c")], 3)
	_dye(fills.mana, [Color("0b1a66"), Color("4f9dff")], skin.kind)
	chart.race = race
	speed.race = race; speed.queue_redraw()
	for team in 2: _dye(fills["score%d" % team], [Kit.DYE[team].darkened(.6), Kit.DYE[team].lightened(.25)], 3)
	fills.score0.material.set_shader_parameter("flip", 1.)
	aim.material.set_shader_parameter("blood", HARM) # red for every people: green marks said nothing
	aim.material.set_shader_parameter("full", skin.accent)
	edge.material.set_shader_parameter("color", HARM.darkened(.45))
	for m in marks:
		if m.has("flag"): m.node.texture = Kit.pic(race, "flag")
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


func _vitals_at() -> Vector2: return Vector2(14, size.y - VITALS.y - 12)
func _mana_at() -> Vector2: return _vitals_at() + Vector2(100, -30)
func _beast_at() -> Vector2: return _mana_at() + Vector2(0, -36. if state.has("mana") else 0.)
func _top_at() -> Vector2: return Vector2(roundf(size.x * .5 - TOP.x * .5), 4)


const DIAL := 27.0 # radius of the clock's face

## A little dial left of the compass: noon at the top, sun and moon opposite on their round, the hour under it.
func _draw_clock() -> void:
	if hour < 0.0: return
	var at := Vector2(_top_at().x - DIAL - 26.0, DIAL + 14.0)
	var night := WeatherPresets.night_at(hour)
	var ink: Color = skin.ink; var gold: Color = skin.accent
	clock.draw_circle(at, DIAL + 6.0, ink, true, -1.0, true)
	match race: # the frame of each people
		"elf":
			for k in 2: # leaves above and below
				var d := Vector2(0, -1 if k == 0 else 1)
				clock.draw_colored_polygon(PackedVector2Array([at + d * (DIAL + 15.0), at + d.rotated(.32) * (DIAL + 4.0), at + d.rotated(-.32) * (DIAL + 4.0)]), gold.darkened(.25))
		"necropolis":
			for k in 6:
				var d := Vector2.UP.rotated(k * TAU / 6.0)
				clock.draw_colored_polygon(PackedVector2Array([at + d * (DIAL + 13.0), at + d.rotated(.17) * (DIAL + 4.0), at + d.rotated(-.17) * (DIAL + 4.0)]), gold.darkened(.45))
		_:
			for k in 4: clock.draw_circle(at + Vector2.UP.rotated(k * PI / 2.0) * (DIAL + 6.0), 4.0, gold.darkened(.2), true, -1.0, true)
	clock.draw_circle(at, DIAL, Color(.27, .42, .60).lerp(Color(.05, .07, .15), night), true, -1.0, true)
	var ground := PackedVector2Array()
	for k in 17: ground.append(at + Vector2.RIGHT.rotated(.25 + (PI - .5) * k / 16.0) * DIAL)
	clock.draw_colored_polygon(ground, Color(.12, .11, .09))
	clock.draw_arc(at, DIAL + 2.0, 0.0, TAU, 40, gold.darkened(.3), 2.5, true)
	var sun := Vector2.DOWN.rotated(hour / 24.0 * TAU) * (DIAL - 9.0)
	clock.draw_circle(at + sun, 6.0, Color(.95, .70, .28), true, -1.0, true)
	clock.draw_circle(at - sun, 5.0, Color(.78, .84, .94), true, -1.0, true)
	clock.draw_circle(at - sun + Vector2(2.4, -1.6), 4.2, Color(.27, .42, .60).lerp(Color(.05, .07, .15), night), true, -1.0, true)
	Kit.text(clock, Kit.bold, at + Vector2(0, DIAL + 28.0), "%02d:%02d" % [int(hour), int(fposmod(hour, 1.0) * 60.0)], 19, skin.light, Kit.CENTER, 6)


func _place() -> void:
	edge.position = Vector2.ZERO
	edge.size = size
	_fit(fills.health, Rect2(_vitals_at() + HEALTH.position, HEALTH.size).grow(2))
	_fit(fills.beast, Rect2(_beast_at() + BEAST_BAR.position, BEAST_BAR.size).grow(1))
	_fit(fills.mana, Rect2(_mana_at() + BEAST_BAR.position, BEAST_BAR.size).grow(1))
	for team in 2:
		var r := SCORE_BAR
		if team == 1: r.position.x = TOP.x - r.end.x
		_fit(fills["score%d" % team], Rect2(_top_at() + r.position, r.size).grow(1))
	strip.position = _top_at() + WINDOW.position - Vector2(2, 2)
	strip.size = WINDOW.size + Vector2(4, 4)
	speed.position = Vector2(_vitals_at().x + VITALS.x + 62, size.y - 72)
	aim.position = size * .5 - aim.size * .5
	map_was = _map_mode(); chart.place(map_was, size)
	for c: Control in [frames, bars_text, items, top_text, beast_frame, mana_text, order_line, slain, log_box, cloth, cloth_text, clock]: c.queue_redraw()


func _fit(on: ColorRect, r: Rect2) -> void:
	on.position = r.position
	on.size = r.size
	on.material.set_shader_parameter("aspect", r.size.x / r.size.y)


## What the map shows now: 0 nothing, 1 small, 2 large.
func _map_mode() -> int: return 0 if Cfg.map == 1 and not Cfg.map_small else Cfg.map


## Called every frame with the battle state.
func update(s: Dictionary) -> void:
	state = s
	if _map_mode() != map_was: map_was = _map_mode(); chart.place(map_was, size) # M, or the settings in the pause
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
	book.show_state(s)
	speed.visible = s.hp > 0. and s.has("at")
	speed.follow(s.at if speed.visible else Vector3.INF, s.get("air", false), get_process_delta_time())
	var magic := s.has("mana")
	if magic != mana_text.visible or mana_key == 0:
		mana_key = 1
		mana_text.visible = magic
		fills.mana.visible = magic
		_place()
	if magic:
		fills.mana.material.set_shader_parameter("amount", s.mana / s.mana_most)
		fills.mana.material.set_shader_parameter("trail", 1. if book._poor > 0. else 0.)
		if int(s.mana) != mana_key - 2:
			mana_key = int(s.mana) + 2
			mana_text.queue_redraw()
	var beast: float = s.get("beast", 0.)
	fills.beast.visible = beast > 0.
	beast_frame.visible = beast > 0.
	fills.beast.material.set_shader_parameter("amount", beast)
	var key := hash([ceili(s.hp), s.hp_max, s.unit])
	if key != bars_key:
		bars_key = key
		bars_text.queue_redraw()
	key = s.items.hash()
	var shows := head_left > 0.
	head_left -= get_process_delta_time()
	if key != items_key or shows and head_left <= 0.:
		items_key = key
		items.queue_redraw()
	key = hash([int(s.score.x), int(s.score.y), s.limit, s.pool, s.alive, int(s.time), s.get("taken", -1), s.get("both", false)])
	if key != top_key:
		top_key = key
		top_text.queue_redraw()
		for team in 2: fills["score%d" % team].material.set_shader_parameter("amount", minf(1., s.score[team] / maxf(s.limit, 1.)))
	_update_marks()
	_update_foes(s)
	chart.update(s, get_process_delta_time())
	var low := smoothstep(.4, .05, share) if s.hp > 0. else 1.
	var amount := snappedf(maxf(low, hurt_flash), .01)
	if amount != edge_amount:
		edge_amount = amount
		edge.visible = amount > 0.
		edge.material.set_shader_parameter("amount", amount)


## Once per battle: {race, heights, size, bases, castles, pieces} as the simulation gives them.
func learn(about: Dictionary) -> void:
	known = true
	set_race(about.race)
	chart.ground(about.heights, about.size, about.pieces, "battle", about.get("painted"))
	land = {"bases": [], "castles": []}
	for b: Vector3 in about.bases: land.bases.append(Vector2(b.x, b.z))
	var count := [0, 0]
	for c: Dictionary in about.castles: count[c.team] += 1
	for c: Dictionary in about.castles:
		var whose: String = "Enemy castle" if c.team else "Our castle"
		if count[c.team] > 1: whose = ["Human", "Elf", "Necropolis"][c.race] + " castle"
		land.castles.append({"pos": Vector2(c.centre.x, c.centre.z), "owner": c.team, "name": whose})


## Ten times a second: places of the own and of the enemy's soldiers.
func survey(own: PackedVector3Array, enemies: PackedVector3Array) -> void:
	foes = enemies
	chart.own = own
	chart.foes = enemies


## Every frame: signs above all soldiers. part: time since the last step of the simulation, in steps of `step` seconds.
func crowd(sim: Object, part: float, step: float) -> void:
	signs.visible = Cfg.marks
	if Cfg.marks: signs.follow(sim, part, get_process_delta_time() / step)


func _unhandled_input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed and not e.echo): return
	match e.physical_keycode:
		KEY_M:
			Cfg.write("map", 3 - clampi(Cfg.map, 1, 2))
			_remember()
		KEY_F1: help = true


## Tests leave the player's settings alone.
func _remember() -> void:
	if OS.get_cmdline_user_args().is_empty(): Cfg.save()


func feed(killer: String, victim: String, team: int) -> void:
	kills.push_front({"killer": _short(killer), "victim": _short(victim), "team": team, "left": FEED_TIME})
	if kills.size() > 5: kills.resize(5)
	log_box.queue_redraw()


## An arrow in the head.
func head() -> void:
	head_left = .9
	items.queue_redraw()


func hit(kill: bool, grade := 1) -> void:
	if _hit_frame != Engine.get_process_frames(): # of several men in one sweep the first counts
		_hit_frame = Engine.get_process_frames()
		_mark(grade, [.16, .22, .4, .28, .4][grade])
	if kill:
		kill_left = 1.4
		streak = streak + 1 if streak_left > 0. else 1
		streak_left = 5.
		slain.show()
		slain.queue_redraw()


func parry() -> void:
	_mark(5, .5)


func glint() -> void:
	glint_left = .25


## The shape of the hit mark, see aim.gdshader.
func _mark(grade: int, time: float) -> void:
	hit_left = time
	aim.material.set_shader_parameter("grade", grade)


## angle in radians: 0 = from the front, positive = from the left.
func hurt(angle: float) -> void:
	hurt_angles[next_hurt] = angle
	hurt_left[next_hurt] = HURT_TIME
	next_hurt = (next_hurt + 1) % 4
	hurt_flash = .4


## One line under the compass: an order of the own commander (side 0) or news of the enemy (side 1). A new one replaces the old.
func order(text: String, side: int) -> void:
	order_text = text
	order_side = clampi(side, 0, 1)
	order_left = ORDER_TIME
	order_line.modulate.a = 0.
	order_line.show()
	order_line.queue_redraw()


func _draw_order() -> void:
	var tone: Color = Kit.TEAM[order_side].lightened(.45)
	var w := Kit.bold.get_string_size(order_text, Kit.LEFT, -1, 24).x
	var x := size.x * .5 - w * .5
	order_line.draw_texture_rect(Kit.BRUSH, Rect2(x - 80, 139, w + 170, 42), false, Color(.04, .03, .035, .78))
	Kit.icon(order_line, Kit.ICONS.banner, Vector2(x - 16, 160), 24, tone)
	Kit.text(order_line, Kit.bold, Vector2(x + 4, 168), order_text, 24, tone, Kit.LEFT, 5)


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
	glint_left = maxf(0., glint_left - delta)
	mat.set_shader_parameter("glint", glint_left / .25)
	mat.set_shader_parameter("kill", 1. if kill_left > 1. else 0.)
	mat.set_shader_parameter("hurt_angles", hurt_angles)
	mat.set_shader_parameter("hurt_alphas", (hurt_left / .7).min(Vector4.ONE) * (1. - book.open))
	if order_left > 0.:
		order_left -= delta
		order_line.modulate.a = clampf(minf(order_left / .5, (ORDER_TIME - order_left) / .2), 0., 1.)
		if order_left <= 0.: order_line.hide()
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


## Where a place lies on the compass, -1 to 1, and whether it is outside the view. A greater yaw turns left, so what lies at a smaller yaw is on the right; the drum squeezes its sides.
func _bearing(to: Vector2) -> Vector2:
	var rel := wrapf(state.yaw - atan2(to.x, to.y), -PI, PI)
	return Vector2(sin(clampf(rel / VIEW, -1., 1.) * PI * .5), 1. if absf(rel) > VIEW else 0.)


func _make_marks(list: Array) -> void:
	for m in marks:
		m.node.queue_free()
		m.tick.queue_free()
	marks.clear()
	# A castle whose keep flies a flag is one place and gets one mark.
	var castles: Array = []
	var keeps := {} # flag -> its castle
	for c: Dictionary in land.get("castles", []):
		var keep := -1
		for i in list.size(): if list[i].pos.distance_to(c.pos) < 60.: keep = i
		if keep < 0: castles.push_back(c)
		else: keeps[keep] = c
	marked = list.size() + land.get("castles", []).size()
	var named := list.size() * (FLAG.x + 4.) + castles.size() * 104. < WINDOW.size.x + 40.
	for i in list.size() + castles.size():
		var m := {"x": 0., "wide": FLAG.x + 4.}
		var tick := Control.new()
		_add(tick)
		tick.draw.connect(func() -> void:
			tick.draw_colored_polygon([Vector2(-8, 1), Vector2(0, -12), Vector2(8, 1)], Color(.03, .02, .02, .9))
			tick.draw_colored_polygon([Vector2(-5, 0), Vector2(0, -8.5), Vector2(5, 0)], Color.WHITE))
		m.tick = tick
		if i < list.size():
			var f := TextureRect.new()
			f.texture = Kit.pic(race, "flag")
			f.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			f.size = FLAG
			f.material = Kit.shader("cloth", {"top": .14, "sway": 1.})
			_add(f)
			var letter := Control.new()
			letter.mouse_filter = MOUSE_FILTER_IGNORE
			var title: String = list[i].name
			letter.draw.connect(func() -> void: Kit.text(letter, Kit.title, Vector2(FLAG.x * .5, 37), title, 21, Color("fff4dc"), Kit.CENTER, 6))
			f.add_child(letter)
			if keeps.has(i):
				var k: Dictionary = keeps[i]
				m.keep = k
				var sign := Control.new()
				sign.mouse_filter = MOUSE_FILTER_IGNORE
				sign.draw.connect(func() -> void:
					Kit.icon(sign, Kit.ICONS.castle, Vector2(FLAG.x * .5 + 1, FLAG.y + 12), 26, Color(.03, .02, .02, .8), false)
					Kit.icon(sign, Kit.ICONS.castle, Vector2(FLAG.x * .5, FLAG.y + 11), 24, Kit.TEAM[k.owner]))
				f.add_child(sign)
			m.merge({"node": f, "flag": i})
		else:
			var c: Dictionary = castles[i - list.size()]
			var n := Control.new()
			_add(n)
			m.wide = maxf(104., Kit.bold.get_string_size(c.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x + 8.) if named else 40.
			n.size = Vector2(m.wide, 56)
			n.draw.connect(func() -> void:
				Kit.icon(n, Kit.ICONS.castle, Vector2(n.size.x * .5 + 2, 21), 38, Color(.03, .02, .02, .8), false)
				Kit.icon(n, Kit.ICONS.castle, Vector2(n.size.x * .5, 19), 36, Kit.TEAM[c.owner])
				if named: Kit.text(n, Kit.bold, Vector2(n.size.x * .5, 53), c.name, 18, Kit.TEAM[c.owner].lightened(.55), Kit.CENTER, 6))
			m.merge({"node": n, "castle": c})
		for k: Control in [m.node, tick]: move_child(k, frames.get_index() + (0 if k == m.node else 1)) # hang behind the piece, ticks before it
		marks.append(m)


## Every mark hangs below its direction; neighbours push each other aside, and a tick on the compass keeps the true direction.
func _update_marks() -> void:
	var list: Array = state.flags
	if marked != list.size() + land.get("castles", []).size(): _make_marks(list)
	var look_at := Vector3(state.pos.x, state.pos.y, state.yaw * 200.)
	if look_at.distance_squared_to(looked) < .01 and settled > .5:
		settled += get_process_delta_time()
		if settled < 1.: return # nothing moved; the flags' colours are looked at twice a second
		settled = .5
	elif look_at.distance_squared_to(looked) >= .01: settled = 0.
	settled += get_process_delta_time()
	looked = look_at
	var o := _top_at()
	var middle := o.x + WINDOW.get_center().x
	var half := WINDOW.size.x * .5 - 6.
	var order: Array[Dictionary] = []
	for m in marks:
		var owner_ := 0
		var to: Vector2
		if m.has("flag"):
			var f: Dictionary = list[m.flag]
			owner_ = f.owner
			to = f.pos - state.pos
			var look := hash([f.progress, f.contested])
			if look != m.get("look", 0):
				m.look = look
				var mat: ShaderMaterial = m.node.material
				mat.set_shader_parameter("dye", Kit.DYE[0 if f.progress > 0. else 1])
				mat.set_shader_parameter("amount", absf(f.progress))
				mat.set_shader_parameter("glow", 1. if f.contested else 0.)
		else:
			owner_ = m.castle.owner
			to = m.castle.pos - state.pos
		var b := _bearing(to)
		m.near = to.length_squared()
		m.want = b.x * half
		m.at = m.want
		m.tick.position = Vector2(middle + m.want, o.y + WINDOW.end.y)
		if m.get("shown", Vector2(-9, 0)) != Vector2(owner_, b.y):
			m.shown = Vector2(owner_, b.y)
			m.tick.modulate = Kit.NEUTRAL if owner_ < 0 else Kit.TEAM[owner_].lightened(.15)
			m.tick.visible = b.y == 0.
			m.node.modulate = Color(.75, .75, .75, .9) if b.y > 0. else Color.WHITE
		order.append(m)
	order.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return p.want < q.want)
	# If all cannot hang side by side, they close up evenly.
	var all := 0.
	for m in order: all += m.wide
	var close := minf(1., (half + 14.) * 2. / maxf(all, 1.))
	for turn in 8:
		var clear := true
		for i in order.size() - 1:
			var p := order[i]
			var q := order[i + 1]
			var over: float = (p.wide + q.wide) * .5 * close - (q.at - p.at)
			if over > .5:
				clear = false
				p.at -= over * .5
				q.at += over * .5
		if clear: break
	var edge_x := -half - 14.
	for m in order: # nothing beyond the ends
		m.at = maxf(m.at, edge_x + m.wide * close * .5)
		edge_x = m.at + m.wide * close * .5
	edge_x = half + 14.
	for i in range(order.size() - 1, -1, -1):
		order[i].at = minf(order[i].at, edge_x - order[i].wide * close * .5)
		edge_x = order[i].at - order[i].wide * close * .5
	var soft := 1. - exp(-14. * get_process_delta_time())
	for m in order:
		m.x = lerpf(m.x, m.at, soft) if m.has("placed") else m.at
		m.placed = true
		m.node.position = Vector2(middle + m.x - m.node.size.x * .5, o.y + HANG)
	# Where marks still touch or pass each other, the nearer one lies on top.
	order.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return p.near > q.near)
	for m in order: move_child(m.node, frames.get_index() - 1) # each moves up to just behind the piece


func _update_foes(s: Dictionary) -> void:
	chart.bases = land.get("bases", [])
	chart.castles = land.get("castles", [])
	var left: int = int(s.alive.y) + int(s.pool.y)
	few = left > 0 and left <= s.get("few", FEW)
	chart.last = few
	if not few:
		if foes_layer.visible: foes_layer.hide()
		return
	if not told and last:
		told = true
		announce("The last enemies are marked", -1)
	if seen.size() != last.size(): seen = last.duplicate()
	var soft := 1. - exp(-10. * get_process_delta_time())
	for i in last.size(): # a group that changed its place in the list jumps
		seen[i] = seen[i].lerp(last[i], soft) if seen[i].w == last[i].w and seen[i].distance_to(last[i]) < 30. else last[i]
	foes_layer.visible = s.hp > 0.
	foes_layer.queue_redraw()


## Marks on the compass; over those in view a small mark with the distance; for the others an arrow at the edge.
func _draw_foes() -> void:
	var cam := get_viewport().get_camera_3d()
	var red := Color("ff5a40")
	var o := _top_at() + WINDOW.position
	var inner := Rect2(Vector2(60, 140), size - Vector2(120, 290))
	var texts: Array[Vector2] = []
	var aside: Array[Dictionary] = [] # arrows at the edge; those that would lie on each other become one
	for group in seen:
		var p := Vector3(group.x, group.y, group.z)
		var to := Vector2(p.x, p.z) - Vector2(state.pos)
		var far := "%d m" % roundi(to.length()) if group.w < 2. else "%d men, %d m" % [int(group.w), roundi(to.length())]
		var b := _bearing(to)
		var x := o + Vector2(WINDOW.size.x * .5 + b.x * (WINDOW.size.x * .5 - 8.), 9)
		foes_layer.draw_colored_polygon([x + Vector2(-8, -8), x + Vector2(8, -8), x + Vector2(0, 7)], Color(.03, .02, .02, .9))
		foes_layer.draw_colored_polygon([x + Vector2(-5, -6), x + Vector2(5, -6), x + Vector2(0, 4)], red)
		var above := p + Vector3(0, 2.3, 0)
		var on := Vector2(-1, -1)
		if cam and not cam.is_position_behind(above): on = cam.unproject_position(above)
		var label_at: Vector2
		if inner.has_point(on):
			if not Cfg.marks:
				foes_layer.draw_colored_polygon([on + Vector2(-10, -15), on + Vector2(10, -15), on + Vector2(0, 1)], Color(.03, .02, .02, .8))
				foes_layer.draw_colored_polygon([on + Vector2(-6.5, -13), on + Vector2(6.5, -13), on + Vector2(0, -3)], red)
			label_at = on + Vector2(0, -20)
		else:
			var rel := wrapf(state.yaw - atan2(to.x, to.y), -PI, PI)
			var way := Vector2(sin(rel), -cos(rel))
			var at := size * .5 + way * Vector2(size.x * .5 - 90., size.y * .5 - 170.)
			var same := aside.filter(func(a: Dictionary) -> bool: return a.at.distance_to(at) < 48.)
			if same: same[0].men += group.w; same[0].near = minf(same[0].near, to.length())
			else: aside.append({"at": at, "way": way, "men": group.w, "near": to.length()})
			continue
		if texts.all(func(t: Vector2) -> bool: return absf(t.x - label_at.x) > (56. if group.w < 2. else 130.) or absf(t.y - label_at.y) > 20.):
			texts.append(label_at)
			Kit.text(foes_layer, Kit.bold, label_at, far, 20, Color("ffe2d6"), Kit.CENTER, 6)
	for a in aside:
		var at: Vector2 = a.at; var way: Vector2 = a.way; var side := way.orthogonal()
		foes_layer.draw_colored_polygon([at + way * 22., at + side * 17. - way * 13., at - way * 5., at - side * 17. - way * 13.], Color(.03, .02, .02, .85))
		foes_layer.draw_colored_polygon([at + way * 16., at + side * 11. - way * 9., at - way * 3., at - side * 11. - way * 9.], red)
		var far := "%d m" % roundi(a.near) if a.men < 2. else "%d men, %d m" % [int(a.men), roundi(a.near)]
		var half := Kit.bold.get_string_size(far, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x * .5
		Kit.text(foes_layer, Kit.bold, at - way * 30. - Vector2(way.x * half, -7), far, 20, Color("ffe2d6"), Kit.CENTER, 6)


func _draw_frames() -> void:
	frames.draw_texture_rect(Kit.pic(race, "vitals"), Rect2(_vitals_at(), VITALS), false)
	frames.draw_texture_rect(Kit.pic(race, "top"), Rect2(_top_at(), TOP), false)


func _draw_bars_text() -> void:
	if state.is_empty(): return
	var o := _vitals_at()
	Kit.text(bars_text, Kit.title, o + Vector2(114, 40), state.unit, 20, skin.light, Kit.LEFT, 5)
	Kit.text(bars_text, Kit.bold, o + HEALTH.get_center() + Vector2(0, 11), "%d" % ceili(state.hp), 31, Color("fffaf0"), Kit.CENTER, 9)


func _draw_items() -> void:
	if state.is_empty(): return
	var list: Array = state.items
	if head_left > 0.: Kit.text(items, Kit.title, size * .5 + Vector2(0, 74), "Headshot", 30, Color("ffd27a"), Kit.CENTER, 8)
	for it: Dictionary in list: # the same waiting time around the crosshair
		if it.active and it.get("wait", 0.) > .02: items.draw_arc(size * .5, 30., -PI / 2 - TAU * it.wait, -PI / 2, 40, Color(1, 1, 1, .55), 3., true)
	var named := -INF; var lifted := false # right end of the last name, and whether it stood higher
	for i in list.size():
		var it: Dictionary = list[i]
		var side := 100. if it.active else 82.
		var c := Vector2(size.x - 68. - (list.size() - 1 - i) * 92., size.y - (70. if it.active else 61.))
		var empty: bool = it.ammo == 0
		var tone := Color.WHITE if it.active or it.get("on", false) else Color(.82, .8, .78)
		items.draw_texture_rect(Kit.pic(race, "slot_on" if it.active or it.get("on", false) else "slot"), Rect2(c - Vector2(side, side) * .5, Vector2(side, side)), false, tone)
		var pic: Texture2D = it.pic if it.has("pic") else Kit.item_pic(race, it.name)
		if pic:
			var big := side * 1.08
			if it.has("pic"): # a square painting, cut round to sit in the ring
				var ring := PackedVector2Array(); var uv := PackedVector2Array()
				for n in 40: var d := Vector2.from_angle(TAU * n / 40.); ring.append(c + d * side * .36); uv.append(Vector2.ONE * .5 + d * .5)
				items.draw_colored_polygon(ring, Color(.34, .3, .3) if empty else tone, uv, pic)
			else: items.draw_texture_rect(pic, Rect2(c - Vector2(big, big) * .5, Vector2(big, big)), false, Color(.34, .3, .3) if empty else tone)
		var wait: float = it.get("wait", 0.0)
		if wait > .02: # what is left of the waiting time, like the hand of a clock
			wait = minf(wait, .99) # a wait longer than its usual length would overlap itself, and such a shape cannot be filled
			var r := side * .40; var pie := PackedVector2Array([c]); var steps := maxi(2, int(40 * wait))
			for k in steps + 1: pie.append(c + Vector2.UP.rotated(-TAU * wait * k / steps) * r)
			items.draw_colored_polygon(pie, Color(.02, .015, .02, .62))
			items.draw_arc(c, r + 1, -PI / 2 - TAU * wait, -PI / 2, 48, Color(0, 0, 0, .6), 9., true)
			items.draw_arc(c, r + 1, -PI / 2 - TAU * wait, -PI / 2, 48, skin.accent, 5., true)
		if list.size() > 1: Kit.text(items, Kit.bold, c + Vector2(-side * .47, side * .5), it.get("key", str(i + 1)), 21, skin.accent, Kit.LEFT, 6)
		if it.ammo >= 0: Kit.text(items, Kit.bold, c + Vector2(side * .5, side * .5), str(it.ammo), 28, Color("ff6a52") if empty else Color("fff6e4"), Kit.RIGHT, 8)
		if it.active: # a name that would run into the one before it stands a line higher
			var half := Kit.title.get_string_size(it.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x * .5 + 5
			var up := not lifted and c.x - half < named
			Kit.text(items, Kit.title, c + Vector2(0, -side * .5 - (38 if up else 12)), it.name, 22, skin.light, Kit.CENTER, 7)
			lifted = up; named = c.x + half


func _draw_top_text() -> void:
	if state.is_empty(): return
	var o := _top_at()
	for team in 2:
		var near := 806. if team else 234.     # side next to the compass
		var far := 1006. if team else 34.
		var a := Kit.LEFT if team else Kit.RIGHT
		var b := Kit.RIGHT if team else Kit.LEFT
		Kit.carved(top_text, Kit.title, o + Vector2(near, 43), str(int(state.score[team])) if not state.mode in [4, 5] else str(state.alive[team] + state.pool[team]), 31, Color("fff6e0"), a)
		Kit.carved(top_text, Kit.title, o + Vector2(far, 41), "Enemy" if team else "Allies", 20, Kit.TEAM[team].lightened(.35), b)
		for k in 2: # living soldiers and those still to come
			var at := o + Vector2((822. if team else 42.) + k * 66., 79)
			Kit.icon(top_text, Kit.ICONS.banner if k else Kit.ICONS.helmet, at, 17, skin.accent)
			Kit.carved(top_text, Kit.bold, at + Vector2(12, 7), ("+%d" % state.pool[team]) if k else str(state.alive[team]), 20, skin.light)
	Kit.carved(top_text, Kit.bold, o + Vector2(234, 86), "to %d" % state.limit if state.mode < 2 else "lives" if state.mode in [4, 5] else "slain", 20, skin.light, Kit.RIGHT)
	Kit.carved(top_text, Kit.bold, o + Vector2(1004, 86), Kit.clock(state.left if state.left >= 0. else state.time), 20, skin.light, Kit.RIGHT)
	var taken: int = state.get("taken", -1)
	if taken >= 0: # the objective once a keep has fallen
		var them := 1 - taken
		var say := "Kill the last defenders: %d left" % state.alive[them] if taken == 0 else "Our keep is lost: take theirs, or fall" if state.mode == 6 else "Our keep is lost: fight to the last"
		if state.get("both", false): say = "Both keeps have fallen: the last army wins"
		Kit.carved(top_text, Kit.title, o + Vector2(519, 202), say, 22, Color("ffe9d0"), Kit.CENTER)


func _draw_slain() -> void:
	var c := size * .5
	var s := "Slain" if streak < 2 else "Slain  x%d" % streak
	var w := Kit.title.get_string_size(s, Kit.LEFT, -1, 25).x + 90.
	slain.draw_texture_rect(Kit.BRUSH, Rect2(c + Vector2(-w * .5, 70), Vector2(w * 1.08, 42)), false, Color(.24, .01, .01, .85))
	Kit.carved(slain, Kit.title, c + Vector2(0, 100), s, 25, Color("ffe9d0"), Kit.CENTER)


func _draw_log() -> void:
	var y := 116.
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
