extends "veil.gd"
## Choice of the next soldier and of the place to enter the battle.

signal chosen(unit: String, point: int)

const MAP := 620.

var units := {}           # kind number -> {id, name}
var points: Array = []
var land := {}            # for the map, see landing.gd
var wait := 0.
var unit := "U01"        # the soldier chosen
var point := 0
var ready_to_go := false
var go: Button
var map: Control
var where: Label
var shown := -1


func _start() -> void:
	hide()


## units: see above, shown in the order of UnitGroups; points: [{name, owner, at}], the first is the base; only points of side 0 can be chosen.
func open(new_units: Dictionary, new_points: Array, new_wait: float, new_race := "human", new_land := {}) -> void:
	units = new_units
	points = new_points
	land = new_land
	wait = new_wait
	_set_race(new_race)
	ready_to_go = false
	_valid()
	show()
	_build()


## While the page is open the battle goes on: flags change hands, men move.
func survey(new_points: Array, new_land: Dictionary) -> void:
	if not map: return
	points = new_points; land = new_land
	if _valid(): ready_to_go = false # the place he had chosen is lost: he has to choose anew
	map.show_land(points, land); _tell()


## The chosen place must be ours. True if another had to be taken.
func _valid() -> bool:
	if point < points.size() and points[point].owner == 0: return false
	point = 0
	while point < points.size() - 1 and points[point].owner != 0: point += 1
	return true


func _tell() -> void:
	map.point = point
	for b in map.get_children(): b.queue_redraw()
	where.text = "Enter the battle at: " + points[point].name if point < points.size() else ""


func _build() -> void:
	_clear()
	var sheet := _board(Rect2(80, 24, 1760, 920))
	var head: Label = sheet.write("You have fallen", Vector2(0, 26), 46, Kit.title)
	head.size.x = 1760
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var group := ButtonGroup.new()
	# Three rows of pictures, under the headings of their groups; the map beside them.
	var places := UnitGroups.lay(UnitGroups.of(units.keys()), 970., 20., 170., 3, 8., 4.)
	for h: Array in places.heads: _panel(Rect2(60. + h[1], 112. + h[2] * 258., h[3], 246.), h[0], 28, sheet)
	for i in places.kinds.size():
		var u: Dictionary = units[places.kinds[i]]
		var at: Vector2 = places.at[i]
		var b := _button("portrait", u.name + (", 8 men" if u.id == "U11" else ""), Rect2(60. + at.x, 133. + at.y * 258., places.wide, 218.), func() -> void: unit = u.id, 22, sheet, Kit.pic(race, "unit_" + u.id))
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = u.id == unit
		if u.id == "U11": b.tooltip_text = "You ride and steer a beast of your own. It costs eight men of the reserve."
		if u.id == unit: _focus(b)
	where = sheet.write("", Vector2(1060, 92), 28, Kit.bold)
	where.size.x = MAP; where.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	map = preload("landing.gd").new(); map.race = race; map.size = Vector2(MAP, MAP)
	_put(map, Vector2(1060, 134), sheet)
	map.picked.connect(func(i: int) -> void: point = i; _tell())
	map.show_land(points, land); _tell()
	go = _button("sign", "", Rect2(1230, 790, 440, 140), func() -> void: ready_to_go = not ready_to_go, 38)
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
		chosen.emit(unit, point)
