extends "veil.gd"
## End of the battle. open({won, reason, score, kills, deaths, time, race})

signal again
signal menu


func _start() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	hide()


func open(r: Dictionary) -> void:
	_set_race(r.get("race", "human"))
	show()
	_clear()
	var sheet := _board(Rect2(510, 200, 900, 620))
	var won: bool = r.won
	var tune := preload("res://ui/pages/tune.gd").new()
	add_child(tune)
	tune.theme(race, "T15" if r.get("draw", false) else "T17" if won else "T18", r.get("draw", false))
	var cloth := TextureRect.new()
	cloth.texture = Kit.pic(race, "banner")
	cloth.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cloth.material = Kit.shader("cloth", {"dye": Kit.DYE[0 if won else 1]})
	cloth.mouse_filter = MOUSE_FILTER_IGNORE
	_put(cloth, Vector2(340, 60))
	cloth.size = Vector2(1240, 210)
	var title := Control.new()
	title.draw.connect(func() -> void: Kit.carved(title, Kit.title, Vector2.ZERO, "A draw" if r.get("draw", false) else "Victory" if won else "Defeat", 84, Color("fdf0d2"), Kit.CENTER))
	_put(title, Vector2(960, 194))
	var why: Label = sheet.write(r.get("reason", ""), Vector2(70, 104), 29, Kit.bold)
	why.size.x = 760
	why.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var rows := [["Our score", str(int(r.score.x))], ["Enemy score", str(int(r.score.y))], ["Enemies slain by you", str(r.kills)], ["Times you fell", str(r.deaths)], ["Length of the battle", Kit.clock(r.time)], ["Experience for the hero", "+%d" % r.get("xp", 0)]]
	var y := 178.
	for row: Array in rows:
		sheet.write(row[0], Vector2(130, y), 30)
		var v: Label = sheet.write(row[1], Vector2(570, y - 6), 38, Kit.title)
		v.size.x = 200
		v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		y += 58.
	var first := _button("sign", "Fight again", Rect2(530, 810, 420, 140), func() -> void: again.emit(), 34)
	_button("sign", "Main menu", Rect2(970, 810, 420, 140), func() -> void: menu.emit(), 34)
	_focus(first)
