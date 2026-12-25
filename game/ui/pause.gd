extends "veil.gd"
## Pause page. Show it, or call open(race) to set the skin as well.

signal resume
signal menu


func _start() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	visibility_changed.connect(func() -> void: if is_visible_in_tree(): _main())
	_main()


func open(new_race := "human") -> void:
	_set_race(new_race)
	if visible: _main()
	else: show()


func _main() -> void:
	_clear()
	var y := 250.
	var first: Button
	for e: Array in [["Return to battle", func() -> void: resume.emit()], ["Settings", _open_settings], ["Leave the battle", func() -> void: menu.emit()]]:
		var b := _button("sign", e[0], Rect2(700, y, 520, 172), e[1], 34)
		if not first: first = b
		y += 176.
	if is_visible_in_tree(): _focus(first)


func _open_settings() -> void:
	_clear()
	_settings(Vector2(510, 90), _main)


func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		resume.emit()
