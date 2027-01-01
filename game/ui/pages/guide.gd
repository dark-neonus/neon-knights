extends "res://ui/kit/board.gd"
## How a battle works: the real bar of the battle with numbers on it, what wins, and what is worth a detour.
## The numbers told here come from native/src/sim: FLAG_POINTS, CAPTURE_TIME and FLAG_RADIUS in mod.rs, places.rs, ember.rs.

const SCALE := 1.32
const BAR := [
	["Points", "Each flag you hold gives 2 points in 5 seconds. The coloured bar shows how near a side is to victory."],
	["Men alive", "Soldiers of that side on the field now."],
	["Reinforcements", "Men who still come for the fallen. At 0 nobody comes any more."],
	["Points to win", "The first side to reach them wins."],
	["Time", "How long the battle has gone on, or what is left of it."],
	["Flags", "Where they lie: blue is ours, red is theirs, grey is nobody's. A small castle marks a castle."],
]
const WIN := [
	["Take flags", "Stand at a flag with more men than the enemy. Alone it takes 8 seconds, twice as long if they hold it, and less with friends."],
	["Or break their army", "A side with nobody alive and no reinforcements has lost."],
	["If you fall", "Choose your next soldier and where to enter."],
	["Castles", "There the bar counts lives, not points. Take the keep, or hold it."],
]
const DETOUR := [
	["tent", "Camp", "sends fresh men every minute"],
	["shrine", "Shrine", "your whole side strikes a tenth harder"],
	["tower", "Watchtower", "shows the enemies around it"],
	["gem", "Relic", "a gift for you alone, until the battle ends"],
]
# Where each number stands and what it points at, from the upper left corner of the bar.
const SIGNS := [[Vector2(-26, 52), Vector2(20, 56)], [Vector2(52, 132), Vector2(52, 94)], [Vector2(122, 132), Vector2(122, 94)], [Vector2(206, 132), Vector2(206, 94)], [Vector2(980, 132), Vector2(980, 94)], [Vector2(340, 138), Vector2(396, 128)]]


func _ready() -> void:
	write("How a battle works", Vector2(80, 36), 46, Kit.title)
	_bar(Vector2((size.x - 1040. * SCALE) * .5, 112))
	var y := 322.
	write("The bar above", Vector2(80, y), 31, Kit.title)
	y += 48.
	for i in BAR.size():
		var n := i + 1; var c := Control.new(); c.position = Vector2(98, y + 16); add_child(c)
		c.draw.connect(func() -> void: _number(c, Vector2.ZERO, n))
		y += _line(BAR[i][0], BAR[i][1], Vector2(128, y), 700.)
	y = 322.
	write("How to win", Vector2(920, y), 31, Kit.title)
	y += 48.
	for e: Array in WIN: y += _line(e[0], e[1], Vector2(920, y), 760.)
	y += 10.
	write("Worth a detour", Vector2(920, y), 31, Kit.title)
	y += 50.
	for e: Array in DETOUR:
		var pic: String = e[0]; var c := Control.new(); c.position = Vector2(936, y + 16); add_child(c)
		c.draw.connect(func() -> void: Kit.icon(c, Kit.ICONS[pic], Vector2.ZERO, 30, Kit.skin(race).ink, false))
		y += _line(e[1], e[2], Vector2(966, y), 720.)
	_line("Stone gate", "walk through it while your side holds its flag, and your weapon burns for half a minute", Vector2(920, y), 760.)


## A word in bold and what it means behind it; returns the height taken.
func _line(head: String, text: String, at: Vector2, wide: float) -> float:
	var l := RichTextLabel.new()
	l.bbcode_enabled = true; l.fit_content = true; l.scroll_active = false; l.mouse_filter = MOUSE_FILTER_IGNORE
	l.add_theme_font_override("normal_font", Kit.body); l.add_theme_font_override("bold_font", Kit.bold)
	l.add_theme_font_size_override("normal_font_size", 23); l.add_theme_font_size_override("bold_font_size", 23)
	l.add_theme_color_override("default_color", Kit.skin(race).ink); l.add_theme_constant_override("line_separation", -2)
	l.size = Vector2(wide, 30); l.position = at
	l.text = "[b]%s:[/b] %s" % [head, text]
	add_child(l)
	var long := Kit.bold.get_string_size(head + ": ", HORIZONTAL_ALIGNMENT_LEFT, -1, 23).x + Kit.body.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 23).x
	return 40. if long < wide * .97 else 67.


func _number(on: Control, at: Vector2, n: int) -> void:
	on.draw_circle(at, 17, Kit.INK, true, -1, true)
	on.draw_circle(at, 14.5, Kit.skin(race).accent, true, -1, true)
	on.draw_string(Kit.bold, at + Vector2(-20, 7), str(n), HORIZONTAL_ALIGNMENT_CENTER, 40, 22, Kit.INK)


## The interface of the battle itself with made-up numbers, cut to its upper edge.
func _bar(at: Vector2) -> void:
	var cut := Control.new(); cut.clip_contents = true; cut.mouse_filter = MOUSE_FILTER_IGNORE
	cut.size = Vector2(1120, 150); cut.scale = Vector2.ONE * SCALE; cut.position = at - Vector2(40, 0) * SCALE
	add_child(cut)
	var hud: Control = (load("res://ui/hud/hud.tscn") as PackedScene).instantiate()
	cut.add_child(hud); hud.set_anchors_preset(PRESET_TOP_LEFT); hud.size = Vector2(1920, 1080)
	hud.position = Vector2(40. - (1920. - 1040.) * .5, 0)
	hud.chart.hide(); hud.signs.hide()
	var flags := [["A", 0, 70.], ["B", -1, 0.], ["C", 1, -70.]]
	hud.update({"hp": 100., "hp_max": 100., "charge": 0., "unit": "", "items": [], "score": Vector2(310, 190), "limit": 500, "pool": Vector2i(640, 588), "alive": Vector2i(243, 217), "time": 754.,
		"flags": flags.map(func(f: Array) -> Dictionary: return {"name": f[0], "owner": f[1], "progress": [1., -1., 0.][f[1]], "pos": Vector2(256 + f[2], 456), "contested": false}),
		"yaw": 0., "pos": Vector2(256, 256), "mode": 1, "left": -1., "beast": 0., "blocking": false, "race": race})
	hud.process_mode = Node.PROCESS_MODE_DISABLED
	var signs := Control.new(); signs.scale = cut.scale; signs.position = at; signs.mouse_filter = MOUSE_FILTER_IGNORE
	signs.draw.connect(func() -> void:
		for i in SIGNS.size():
			signs.draw_line(SIGNS[i][0], SIGNS[i][1], Kit.INK, 4., true); signs.draw_line(SIGNS[i][0], SIGNS[i][1], Kit.skin(race).accent, 1.8, true)
			_number(signs, SIGNS[i][0], i + 1))
	add_child(signs)
