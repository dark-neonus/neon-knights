extends "veil.gd"
## End of the battle. open({won, reason, score, kills, deaths, time, race, story}); `story` comes from battle/chronicle.gd.

signal again
signal menu

const Footprint := preload("res://battle/footprint.gd")
## Name in the record, question, what 1 and what 10 mean.
const MARKS := [["liked", "How much did you like it?", "not at all", "very much"], ["hard", "How difficult was it?", "far too easy", "far too hard"], ["foes", "How well did the enemy fight?", "badly", "brilliantly"],
	["friends", "How well did your side fight?", "badly", "brilliantly"], ["use", "How much did you matter?", "nothing changed", "I decided it"], ["length", "How long did it feel?", "too short", "too long"], ["smooth", "How smoothly did it run?", "it stuttered", "perfectly"]]


func _start() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	hide()


func open(r: Dictionary) -> void:
	_set_race(r.get("race", "human"))
	show()
	_clear()
	var won: bool = r.won; var story: Dictionary = r.get("story", {})
	var sheet := _board(Rect2(60, 210, 560, 560)); var middle := _board(Rect2(640, 210, 620, 560)); var right := _board(Rect2(1280, 210, 580, 560))
	var tune := preload("res://ui/pages/tune.gd").new()
	add_child(tune)
	tune.theme(race, "T15" if r.get("draw", false) else "T17" if won else "T18", r.get("draw", false))
	var cloth := TextureRect.new()
	cloth.texture = Kit.pic(race, "banner")
	cloth.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cloth.material = Kit.shader("cloth", {"dye": Kit.DYE[0 if won else 1]})
	cloth.mouse_filter = MOUSE_FILTER_IGNORE
	_put(cloth, Vector2(340, 10))
	cloth.size = Vector2(1240, 190)
	var title := Control.new()
	title.draw.connect(func() -> void:
		Kit.carved(title, Kit.title, Vector2.ZERO, "A draw" if r.get("draw", false) else "Victory" if won else "Defeat", 76, Color("fdf0d2"), Kit.CENTER)
		Kit.carved(title, Kit.bold, Vector2(0, 40), r.get("reason", ""), 27, Color("fdf0d2"), Kit.CENTER))
	_put(title, Vector2(960, 118))
	_head(sheet, "The battle")
	var rows := [["Our score", str(int(r.score.x))], ["Enemy score", str(int(r.score.y))], ["Slain by you", str(r.kills)], ["Times you fell", str(r.deaths)], ["Length", Kit.clock(r.time)], ["Hero's experience", "+%d" % r.get("xp", 0)]]
	var y := 122.
	for row: Array in rows:
		sheet.write(row[0], Vector2(66, y), 28); _end(sheet, row[1], Vector2(494, y - 5), 34)
		y += 62.
	_deeds(middle, story)
	_way(right, story)
	_advice(story)
	var rated: bool = story.get("record", "") != ""; var x := 310. if rated else 530.
	var first := _button("sign", "Fight again", Rect2(x, 850, 420, 140), func() -> void: again.emit(), 34)
	_button("sign", "Main menu", Rect2(x + 440, 850, 420, 140), func() -> void: menu.emit(), 34)
	_focus(first)
	if story.get("record", "") == "": return
	_ask(story.record)
	Footprint.page(story.record, {"won": won, "draw": r.get("draw", false), "reason": r.get("reason", ""), "score": [int(r.score.x), int(r.score.y)], "kills": r.kills, "deaths": r.deaths, "time": roundi(r.time), "xp": r.get("xp", 0), "tip": story.get("tip", ""),
		"weapons": story.get("deeds", []).map(func(d: Dictionary) -> Dictionary: return {"name": d.name, "kills": int(d.kills), "harm": roundi(d.harm)}),
		"falls": story.get("falls", []).map(func(d: Dictionary) -> Dictionary: return {"t": roundi(d.t), "who": d.who, "far": roundi(d.far), "at": [roundi(d.at.x), roundi(d.at.y)]})})
	_keep(story.record)


## The page as a picture beside the record.
func _keep(file: String) -> void:
	for i in 3: await get_tree().process_frame # the page is laid out and drawn
	await RenderingServer.frame_post_draw
	if is_inside_tree() and is_visible_in_tree() and DisplayServer.get_name() != "headless": Footprint.picture(file, get_viewport().get_texture().get_image())


func _head(on: Control, text: String) -> void:
	var l: Label = on.write(text, Vector2(0, 46), 34, Kit.title)
	l.size.x = on.size.x; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER


## Text that ends at a place.
func _end(on: Control, text: String, at: Vector2, font_size: int) -> void:
	var l: Label = on.write(text, at - Vector2(200, 0), font_size, Kit.title)
	l.size.x = 200; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT


## Kills by weapon and spell, the best six, and what killed him.
func _deeds(on: Control, story: Dictionary) -> void:
	_head(on, "Your weapons")
	var all: Array = story.get("deeds", []).slice(0, 6); var most := 1.
	for d: Dictionary in all: most = maxf(most, d.kills)
	if not all: on.write("You harmed nobody.", Vector2(66, 122), 26)
	var y := 104.
	for d: Dictionary in all:
		on.write(d.name, Vector2(66, y), 25); _end(on, str(int(d.kills)), Vector2(554, y - 2), 27)
		var bar := Control.new(); var share: float = d.kills / most; var tone: Color = Kit.skin(race).ink
		bar.mouse_filter = MOUSE_FILTER_IGNORE
		bar.draw.connect(func() -> void:
			bar.draw_rect(Rect2(0, 0, 488, 7), Color(tone, .16))
			bar.draw_rect(Rect2(0, 0, maxf(488 * share, 2.), 7), Color(Kit.TEAM[0].darkened(.15), .9)))
		_put(bar, Vector2(66, y + 36), on)
		y += 48.
	var falls: Array = story.get("falls", []); y = 408.
	on.write("What felled you" if falls else "Nobody felled you", Vector2(66, y), 27, Kit.title)
	for d: Dictionary in falls.slice(maxi(0, falls.size() - 2)):
		y += 35.
		on.write("%s  %s%s" % [Kit.clock(d.t), d.who, ", from %d m" % roundi(d.far) if d.far > 4. else ""], Vector2(66, y), 24)


## The land with his way on it, yellow, and a cross where he fell.
func _way(on: Control, story: Dictionary) -> void:
	_head(on, "Your way")
	var map := Control.new(); var side := 404.
	map.mouse_filter = MOUSE_FILTER_IGNORE; map.clip_contents = true; map.size = Vector2(side, side)
	map.draw.connect(func() -> void:
		var ground: Texture2D = story.get("ground"); var k: float = side / maxf(story.get("world", 1.), 1.)
		if ground: map.draw_texture_rect(ground, Rect2(Vector2.ZERO, map.size), false, Color(.82, .82, .82))
		else: map.draw_rect(Rect2(Vector2.ZERO, map.size), Color(.16, .15, .13))
		var line := PackedVector2Array()
		for p: Vector2 in story.get("route", PackedVector2Array()):
			if p == Vector2.INF or line and (line[-1] / k).distance_to(p) > 60.: _line(map, line); line.clear()
			if p != Vector2.INF: line.append(p * k)
		_line(map, line)
		for f: Dictionary in story.get("flags", []):
			var at: Vector2 = f.pos * k
			map.draw_circle(at, 11, Color(.05, .04, .04, .9), true, -1, true)
			map.draw_circle(at, 9, (Kit.NEUTRAL if f.owner < 0 else Kit.TEAM[f.owner]).darkened(.4), true, -1, true)
			Kit.text(map, Kit.title, at + Vector2(0, 5), f.name, 13, Color.WHITE, Kit.CENTER, 0)
		for d: Dictionary in story.get("falls", []):
			for wide: float in [7., 3.]:
				var tone := Color(.05, .02, .02) if wide > 5. else Color("ff5a40")
				map.draw_line(d.at * k + Vector2(-9, -9), d.at * k + Vector2(9, 9), tone, wide, true); map.draw_line(d.at * k + Vector2(-9, 9), d.at * k + Vector2(9, -9), tone, wide, true)
		map.draw_rect(Rect2(Vector2.ZERO, map.size), Color(.05, .04, .04), false, 4.))
	_put(map, Vector2((on.size.x - side) * .5, 98), on)


static func _line(on: Control, line: PackedVector2Array) -> void:
	if line.size() < 2: return
	on.draw_polyline(line, Color(.05, .04, .02, .8), 5., true); on.draw_polyline(line, Color("ffe27a"), 2.5, true)


func _advice(story: Dictionary) -> void:
	if story.get("tip", "") == "": return
	var c := Control.new(); c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(func() -> void: Kit.text(c, Kit.bold, Vector2.ZERO, story.tip, 27, Color("ffe9c4"), Kit.CENTER, 7))
	_put(c, Vector2(960, 820))


## Only while battles are recorded: marks from 1 to 10 that go into the record. A mark counts once its slider was touched.
func _ask(file: String) -> void:
	var b := _button("sign", "How was it?", Rect2(1190, 850, 420, 140), func() -> void: _rate(file), 34)
	b.name = "Rate"


func _rate(file: String) -> void:
	var shade := ColorRect.new(); shade.color = Color(0, 0, 0, .6); shade.size = Vector2(3840, 2160); _put(shade, Vector2(-960, -540))
	var sheet := _board(Rect2(410, 130, 1100, 130 + MARKS.size() * 84 + 60)); var given := {}
	_head(sheet, "How was it?")
	for i in MARKS.size():
		var m: Array = MARKS[i]; var y := 122. + i * 84.
		sheet.write(m[1], Vector2(80, y), 27, Kit.bold)
		for e: Array in [[m[2], 540., HORIZONTAL_ALIGNMENT_LEFT], [m[3], 740., HORIZONTAL_ALIGNMENT_RIGHT]]:
			var l: Label = sheet.write(e[0], Vector2(e[1], y + 34), 20); l.size.x = 190; l.horizontal_alignment = e[2]
		var shown: Label = sheet.write("–", Vector2(950, y - 4), 34, Kit.title); shown.size.x = 70; shown.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var s := _rail(Rect2(530, y - 6, 410, 44), 1., 10., 1., 5., sheet)
		s.name = "Mark_" + m[0]; s.modulate.a = .55
		var mark := func(_v: Variant = null) -> void: given[m[0]] = int(s.value); shown.text = str(int(s.value)); s.modulate.a = 1.
		s.value_changed.connect(mark); s.drag_ended.connect(mark)
	var end := func() -> void:
		shade.queue_free(); sheet.queue_free()
		for n in ["RateSave", "RateNot"]: stage.get_node(n).queue_free()
	var y := 130. + sheet.size.y + 6.
	var ok := _button("sign", "Write down", Rect2(550, y, 400, 120), func() -> void:
		if given:
			Footprint.verdict(file, given); var b: Button = stage.get_node("Rate")
			b.caption = "Written down"; b.disabled = true; b.mouse_filter = MOUSE_FILTER_IGNORE; b.queue_redraw()
		end.call(); _keep(file), 32)
	ok.name = "RateSave"
	_button("sign", "Not now", Rect2(970, y, 400, 120), end, 32).name = "RateNot"
