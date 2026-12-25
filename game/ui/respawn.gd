extends "veil.gd"
## Choice of the next soldier and of the place to enter the battle.

signal chosen(unit: String, point: int)

var units: Array = []
var points: Array = []
var wait := 0.
var unit := 0            # stays the same for the next time
var point := 0
var ready_to_go := false
var go: Button
var shown := -1


func _start() -> void:
	hide()


## units: [{id, name}], points: [{name, owner}]; only points of side 0 can be chosen.
func open(new_units: Array, new_points: Array, new_wait: float, new_race := "human") -> void:
	units = new_units
	points = new_points
	wait = new_wait
	_set_race(new_race)
	ready_to_go = false
	unit = clampi(unit, 0, maxi(units.size() - 1, 0))
	if point >= points.size() or points[point].owner != 0:
		point = 0
		while point < points.size() - 1 and points[point].owner != 0: point += 1
	show()
	_build()


func _build() -> void:
	_clear()
	var sheet := _board(Rect2(360, 80, 1200, 800))
	var head: Label = sheet.write("You have fallen", Vector2(0, 44), 50, Kit.title)
	head.size.x = 1200
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sheet.write("Fight on as", Vector2(90, 124), 28, Kit.bold)
	var group := ButtonGroup.new()
	var step := minf(196., 1030. / maxf(units.size(), 1.))
	var x := 600. - step * units.size() * .5
	for i in units.size():
		var u: Dictionary = units[i]
		var b := _button("portrait", u.name, Rect2(x + i * step + 6, 166, step - 12, (step - 12) * 1.22), func() -> void: unit = i, 24, sheet, Kit.pic(race, "unit_" + u.id))
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = i == unit
		if i == unit: _focus(b)
	sheet.write("Enter the battle at", Vector2(90, 440), 28, Kit.bold)
	group = ButtonGroup.new()
	step = minf(150., 1030. / maxf(points.size(), 1.))
	x = 600. - step * points.size() * .5
	for i in points.size():
		var p: Dictionary = points[i]
		var b := _button("cloth", p.name, Rect2(x + i * step + (step - 124.) * .5, 490, 124, 186), func() -> void: point = i, 34 if p.name.length() < 3 else 28, sheet, Kit.pic(race, "flag"))
		b.material = Kit.shader("cloth", {"top": .14, "dye": Kit.DYE[clampi(p.owner, 0, 1)], "amount": 0. if p.owner < 0 else 1.})
		b.toggle_mode = true
		b.button_group = group
		b.locked = p.owner != 0
		b.tooltip_text = "" if p.owner == 0 else "Not in our hands"
		b.button_pressed = i == point and p.owner == 0
	go = _button("sign", "", Rect2(730, 850, 460, 154), func() -> void: ready_to_go = not ready_to_go, 38)
	shown = -1


func _process(delta: float) -> void:
	if not visible or units.is_empty(): return
	wait = maxf(0., wait - delta)
	var state := ceili(wait) * 2 + int(ready_to_go)
	if state != shown and go:
		shown = state
		go.caption = "To battle" if wait <= 0. else ("Ready: %d" if ready_to_go else "To battle in %d") % ceili(wait)
		go.queue_redraw()
	if ready_to_go and wait <= 0. and point < points.size():
		ready_to_go = false
		hide()
		chosen.emit(units[unit].id, point)
