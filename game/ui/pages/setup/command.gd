extends Control
## Who leads each side: faces to choose from, and what is known about the chosen one. Lies on the menu's stage.

signal back
signal go

const Kit := preload("res://ui/kit/kit.gd")
const Board := preload("res://ui/kit/board.gd")
const Plaque := preload("res://ui/kit/plaque.gd")
const Who := preload("res://ui/pages/setup/commanders.gd")

var race := "human"
var races := ["human", "necropolis"] # own and enemy
var chosen: Array[String] = [Who.FIRST, Who.FIRST]
var ready_to_go := true
var go_button: Button
var _sheets: Array[Control] = [null, null]


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	for side in 2: _side(side)
	_plaque("sign", "Back", Rect2(40, 962, 320, 100), self, 32).pressed.connect(func() -> void: back.emit())
	go_button = _plaque("sign", "To battle", Rect2(1440, 954, 440, 112), self, 42)
	go_button.disabled = not ready_to_go
	go_button.pressed.connect(func() -> void: go.emit())
	var note := Kit.label(Who.SIEGE, 24, Kit.skin(race).light, Kit.bold)
	note.add_theme_constant_override("outline_size", 8); note.add_theme_color_override("font_outline_color", Kit.INK)
	note.size = Vector2(1040, 40); note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_add(note, Vector2(380, 994), self)


func _add(c: Control, at: Vector2, on: Control) -> Control:
	on.add_child(c); c.position = at
	return c


func _plaque(style: String, caption: String, r: Rect2, on: Control, font_size := 26, pic: Texture2D = null) -> Button:
	var b: Button = Plaque.make(style, race, caption, r.size, pic)
	b.font_size = font_size
	return _add(b, r.position, on)


func _side(side: int) -> void:
	var focus := _sheets[side] != null
	if focus: _sheets[side].queue_free()
	var sheet: Control = Board.new(); sheet.race = race; sheet.size = Vector2(925, 926)
	_add(sheet, Vector2(30 + side * 935, 14), self); _sheets[side] = sheet
	sheet.write("Who leads us" if side == 0 else "Who leads the enemy", Vector2(66, 40), 38, Kit.title)
	var group := ButtonGroup.new()
	for i in Who.ALL.size():
		var key: String = Who.ALL.keys()[i]
		var b := _plaque("portrait", Who.ALL[key].short, Rect2(60 + i * 162, 98, 156, 178), sheet, 20, _picture(side, key))
		b.name = "%s%d" % [key, side]
		b.toggle_mode = true; b.button_group = group; b.set_pressed_no_signal(chosen[side] == key)
		b.pressed.connect(func() -> void:
			chosen[side] = key
			_side.call_deferred(side))
		if focus and chosen[side] == key: b.grab_focus.call_deferred()
	_tell(side, sheet)


func _picture(side: int, key: String) -> Texture2D:
	var t := Who.face(races[side], key)
	return t if t else Kit.pic(races[side], "crest")


func _tell(side: int, sheet: Control) -> void:
	var key := chosen[side]; var who: Dictionary = Who.ALL[key]; var ink: Color = Kit.skin(race).ink
	var big := Control.new(); big.size = Vector2(256, 320); big.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var pic := _picture(side, key)
	big.draw.connect(func() -> void:
		var r := Rect2(Vector2.ZERO, big.size)
		big.draw_rect(r, Color(.035, .03, .032)); big.draw_texture_rect_region(pic, r.grow(-3), Plaque.cover(pic, r.grow(-3).size)); big.draw_rect(r, Color(ink, .85), false, 3))
	_add(big, Vector2(64, 296), sheet)
	sheet.write(who.name, Vector2(342, 292), 34, Kit.title)
	_words(who.about, Rect2(342, 342, 520, 128), 23, sheet)
	_words("Strong: " + who.good, Rect2(342, 478, 520, 62), 22, sheet)
	_words("Weak: " + who.bad, Rect2(342, 546, 520, 62), 22, sheet)
	# what he can do
	sheet.write("Mind  %d of %d" % [who.skills.size(), Who.SKILLS.size()], Vector2(66, 632), 26, Kit.title)
	for i in Who.SKILLS.size():
		var has: bool = i in who.skills
		var l: Label = sheet.write(("•  " if has else "–  ") + Who.SKILLS[i], Vector2(66, 668 + i * 26), 21, Kit.bold if has else Kit.body)
		l.modulate.a = 1. if has else .45
	# how he did
	var all := Who.total(key)
	sheet.write("Strength  %s" % ("%d%% won, place %d of %d" % [roundi(Who.share(key) * 100.), Who.place(key), Who.ALL.size()] if all else "not measured yet"), Vector2(400, 632), 26, Kit.title)
	var row := 0
	for other: String in Who.ALL:
		if other == key: continue
		var n := Who.duels(key, other); var y := 674 + row * 38; row += 1
		sheet.write("against " + Who.ALL[other].short, Vector2(400, y), 21, Kit.bold)
		if n == Vector2i.ZERO: continue
		sheet.write("%d : %d" % [n.x, n.y], Vector2(600, y), 21, Kit.bold)
		var bar := Control.new(); bar.size = Vector2(170, 14); var part := float(n.x) / (n.x + n.y)
		bar.draw.connect(func() -> void:
			bar.draw_rect(Rect2(0, 0, 170, 14), Color(ink, .22)); bar.draw_rect(Rect2(0, 0, 170 * part, 14), Color(ink, .8)))
		_add(bar, Vector2(690, y + 8), sheet)
	if all: sheet.write("Equal armies, %d battles on five lands" % (all.x + all.y), Vector2(400, 674 + row * 38 + 4), 19, Kit.body)


func _words(s: String, r: Rect2, font_size: int, on: Control) -> void:
	var l := Kit.label(s, font_size, Kit.skin(race).ink, Kit.body)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.size = r.size; l.add_theme_constant_override("line_spacing", -3) # before it is added, or it keeps the width of one line
	_add(l, r.position, on)
