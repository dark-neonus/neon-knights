extends Node
## Clicks through the whole game with a real mouse: menu, battle, pause, settings, death, respawn, results, again. `-- flow <folder>`
const Muster := preload("res://ui/pages/setup/muster.gd")
var _main: Node
var _folder: String
var _n := 0
var _bad := 0

func run(main: Node, folder: String) -> void:
	_main = main; _folder = folder; main.add_child(self)
	Muster.path = "user://setup_test.cfg"
	Saves.dir = "user://saves_test/" # never the player's own
	for s in Saves.list(): Saves.remove(s.file)
	DirAccess.remove_absolute(Muster.path)
	_main._menu() # the menu has read the player's choice already
	await _wait(1.5)
	await _shot("title"); await _click("Battle"); await _wait(.6)
	await _click("Castle Defence"); await _wait(.4); _check("castle defence goes to our castle", _main._scene.options.map == "L03D"); await _click("Elf"); await _click("Stormy dusk"); await _wait(.8); await _shot("setup_defence")
	await _click("Two Kingdoms"); await _wait(.4); _check("two kingdoms bring the grand war", _main._scene.options.mode == "M06"); await _click("Snow"); await _wait(.8); await _shot("setup_grand")
	await _click("Conquest"); await _wait(.4); await _click("Twin Hills Island"); await _click("Winter night"); await _wait(.3)
	await _shot("setup")
	await _armies()
	await _click("To battle"); await _wait(4.0)
	var b: Battle = _main._scene as Battle
	_check("battle runs", b != null)
	if not b: return _end()
	_check("counts, heroes and day reach the battle", b.options.counts[0].size() == 16 and b.options.heroes == [true, false] and b.options.day_cycle == false)
	_check("chosen race, map and weather reach the battle", b.options.race == "elf" and b.options.map == "L02" and b.options.weather == "W08")
	_check("player lives", b.player.state.get("alive", false))
	var from: Vector3 = b.player.state.pos
	_key(KEY_W, true); await _wait(2.0); _key(KEY_W, false)
	_check("W walks", b.player.state.pos.distance_to(from) > 3.0)
	await _shot("battle")
	await _press(KEY_ESCAPE); await _wait(.5); _check("Escape pauses", get_tree().paused and b.pause.visible); await _shot("pause")
	await _click("Settings"); await _wait(.4); await _shot("settings")
	await _press(KEY_ESCAPE); await _wait(.4); await _press(KEY_ESCAPE); await _wait(.4); _check("Escape resumes", not get_tree().paused and not b.pause.visible)
	# Saving: by key, from the pause, any number of times; then loading from the list.
	var at := b.sim.match_state(); var here: Vector3 = b.player.state.pos
	await _press(KEY_F5); await _wait(.2); await _press(KEY_F5); await _wait(.2)
	await _press(KEY_ESCAPE); await _wait(.4); await _click("Save the battle"); await _wait(.5)
	_check("three saves", Saves.list().size() == 3); await _shot("saved")
	await _press(KEY_ESCAPE); await _wait(6.0); await _press(KEY_ESCAPE); await _wait(.4); await _click("Load a battle"); await _wait(.6); await _shot("saves")
	await _click("", get_viewport().gui_get_focus_owner()); await _wait(3.0)
	_check("a loaded battle runs", _main._scene is Battle and _main._scene != b and not get_tree().paused)
	b = _main._scene as Battle
	_check("place and time are back", b.player.state.pos.distance_to(here) < 3.0 and absf(b.sim.match_state().time - at.time) < 6.0 and b.options.race == "elf" and b.options.map == "L02")
	await _shot("loaded")
	await _press(KEY_R); await _wait(2.5); _check("R kills and the respawn page opens", b.respawn.visible); await _shot("respawn")
	await _click("Elven Archer"); await _click(b.respawn.go.caption, b.respawn.go); await _wait(5.0)
	_check("back as an archer", b.player.state.get("alive", false) and b.player.state.get("kind", -1) == 2); await _shot("again")
	b.sim.end_match(0); await _wait(4.5)
	_check("results open", not _main._scene is Battle); await _shot("results")
	await _click("Fight again"); await _wait(4.0); _check("fight again starts a battle", _main._scene is Battle)
	await _press(KEY_ESCAPE); await _wait(.5); await _click("Leave the battle"); await _wait(1.0)
	_check("back in the menu", not _main._scene is Battle and not get_tree().paused)
	_check("leaving saves by itself", Saves.list().size() == 4 and Saves.list()[0].auto); await _shot("continue")
	await _click("Continue"); await _wait(4.0); _check("Continue goes on", _main._scene is Battle and _main._scene.sim.match_state().time > 3.0)
	await _press(KEY_ESCAPE); await _wait(.5); await _click("Leave the battle"); await _wait(1.0)
	await _click("Load a battle"); await _wait(.5); await _click("Delete"); await _wait(.2); await _click("Sure?"); await _wait(.3)
	_check("a save can be deleted", Saves.list().size() == 3)
	for s in Saves.list(): Saves.remove(s.file)
	_end()

## The page of the armies: numbers, equal armies, a kind switched off; then a small battle.
func _armies() -> void:
	await _click("200 against 200"); await _wait(.6)
	var page: Control = _main._scene.stage.find_children("*", "Control", false, false).filter(func(c: Control) -> bool: return c.get_script() == _main._scene.Armies)[0]
	var m: Muster = _main._scene.muster
	await _click("1000"); _check("a quick size keeps equal halves", m.in_all() == 1000 and m.total(0) == 500)
	await _click("", page.rows[0][0].plus)
	_check("equal armies change together", m.count(0, 0) == m.count(1, 0))
	await _click("", page.rows[0][1].use)
	_check("a kind is switched off and remembered", m.count(0, 1) == 0 and m.count(1, 1) == 0 and m.counts[0][1] > 0)
	await _click("Equal armies"); await _type(page.rows[1][2].field, "33")
	_check("typing changes one side only", m.count(1, 2) == 33 and m.count(0, 2) != 33)
	await _type(page.rows[1][2].field, "99999"); _check("the limit holds", m.in_all() == Muster.LIMIT)
	await _click("400"); _check("back to four hundred", m.in_all() == 400)
	await _click("Enemy hero"); await _shot("armies")
	await _click("Back"); await _wait(.5)
	await _click("%d against %d" % [m.total(0), m.total(1)]); await _wait(.3)
	_check("the choice is kept on disk", FileAccess.file_exists(Muster.path))
	var again := Muster.new(); again.load({}, {})
	_check("and read again", again.counts == m.counts and again.on == m.on and again.heroes == m.heroes and not again.equal)
	await _click("Default mix"); await _click("Back"); await _wait(.5)

func _type(field: LineEdit, text: String) -> void:
	field.grab_focus(); field.text = text; field.text_submitted.emit(text); field.release_focus(); await _wait(.1)

func _end() -> void:
	print("flow: %s" % ("all steps passed" if _bad == 0 else "%d steps FAILED" % _bad)); get_tree().paused = false; get_tree().quit(_bad)

func _init() -> void: process_mode = Node.PROCESS_MODE_ALWAYS
func _wait(s: float) -> void: await get_tree().create_timer(s, true).timeout
func _check(what: String, ok: bool) -> void:
	print("flow: %s %s" % ["ok    " if ok else "FAILED", what]); _bad += int(not ok)

func _key(k: Key, down: bool) -> void:
	var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = down; Input.parse_input_event(e)

func _press(k: Key) -> void: _key(k, true); await _wait(.05); _key(k, false)

func _click(text: String, node: Control = null) -> void:
	if not node:
		for c: Control in get_tree().root.find_children("*", "BaseButton", true, false):
			if c.is_visible_in_tree() and c.get("caption") == text: node = c; break
	if not node: _check("button \"%s\" exists" % text, false); return
	var at := node.get_global_transform_with_canvas() * (node.size * .5)
	at = get_tree().root.get_final_transform() * at
	for down in [true, false]:
		var m := InputEventMouseMotion.new(); m.position = at; m.global_position = at; Input.parse_input_event(m)
		var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.position = at; e.global_position = at; Input.parse_input_event(e)
		await _wait(.08)

func _shot(id: String) -> void:
	await RenderingServer.frame_post_draw
	_n += 1; get_viewport().get_texture().get_image().save_png("%s/flow%d_%s.png" % [_folder, _n, id])
