extends "veil.gd"
## Pause page. Show it, or call open(race) to set the skin as well.

signal resume
signal menu
signal save
signal load_file(file: String)

var page := "main"
var saved := false # since the pause began


func _start() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	visibility_changed.connect(func() -> void:
		saved = false
		if is_visible_in_tree(): _main())
	_main()


func open(new_race := "human") -> void:
	_set_race(new_race)
	if visible: _main()
	else: show()


## Called when the battle has been written.
func done(ok: bool) -> void:
	saved = ok
	_main()


func _main() -> void:
	page = "main"
	_clear()
	var y := 60.
	var first: Button
	for e: Array in [["Return to battle", func() -> void: resume.emit()], ["Battle saved" if saved else "Save the battle", func() -> void: if not saved: save.emit()], ["Load a battle", _open_saves], ["Hero's skills", _open_skills], ["Settings", _open_settings], ["How to play", _open_guide], ["Controls", open_controls], ["Leave the battle", func() -> void: menu.emit()]]:
		var b := _button("sign", e[0], Rect2(700, y, 520, 120), e[1], 32)
		if not first: first = b
		y += 114.
	var hint := Control.new()
	hint.draw.connect(func() -> void: Kit.text(hint, Kit.body, Vector2.ZERO, "In battle: F5 saves, F9 loads the newest save", 26, Kit.skin(race).light, Kit.CENTER, 8))
	_put(hint, Vector2(960, 1012))
	if is_visible_in_tree(): _focus(first)


func _open_saves() -> void:
	page = "saves"
	_clear()
	_saves(_main, func(file: String) -> void: load_file.emit(file))


func _open_skills() -> void:
	page = "skills"
	_clear()
	_skills(_main)


func _open_guide() -> void:
	page = "guide"
	_clear()
	_guide(_main)


func open_controls() -> void:
	page = "controls"
	_clear()
	_controls(_main)


func _open_settings() -> void:
	page = "settings"
	_clear()
	_settings(Vector2(510, 50), _main)


func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if page == "main": resume.emit()
		else: _main()
