extends Node
## Clicks through the whole game with a real mouse: menu, battle, pause, settings, death, respawn, results, again. `-- flow <folder>`
const Muster := preload("res://ui/pages/setup/muster.gd")
const Who := preload("res://ui/pages/setup/commanders.gd")
const OTHER := "ozymar" # chosen for the enemy by the test
var LEADERS: String = "%s against %s" % [Who.ALL[Who.FIRST].short, Who.ALL[Who.FIRST].short]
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
	var args := OS.get_cmdline_user_args()
	if args.size() > 3 and args[2] == "tour":
		# `-- flow <folder> tour <people>`: the longer look at the new pages
		await _tour(args[3])
		return
	await _shot("title")
	await _gallery(false)
	await _click("Battle"); await _wait(.6)
	await _click("Castle Defence"); await _wait(.4); _check("only our castle is offered", _main._scene.maps_of("M04").size() == 3); _check("castle defence goes to our castle", _main._scene.options.map == "L03D"); await _click("Elf"); await _click("Thunderstorm"); await _wait(.8); await _shot("setup_defence")
	await _click("Grand War"); await _wait(.4); _check("the grand war is fought between two kingdoms", _main._scene.options.map in ["L04", "L09"]); await _click("Snow"); await _wait(.8); await _shot("setup_grand")
	await _click("Conquest"); await _wait(.4); await _click("Twin Hills Island"); await _click("Snow"); await _night(23.0); await _wait(.3)
	await _shot("setup")
	await _armies()
	await _click("Time passes"); await _wait(.2)
	await _click("To battle"); await _wait(4.0)
	var b: Battle = _main._scene as Battle
	_check("battle runs", b != null)
	if not b: return _end()
	_check("counts, heroes and day reach the battle", b.options.counts[0].size() == 21 and b.options.heroes == [true, false] and b.options.day_cycle == true)
	_check("the hour of the chosen night goes on in the battle", b.world.day_cycle and b.world.hour > 23.05 and b.sounds.night)
	_check("chosen race, map and weather reach the battle", b.options.race == "elf" and b.options.map == "L02" and b.options.weather == "W04" and is_equal_approx(b.options.hour, 23.0))
	_check("player lives", b.player.state.get("alive", false))
	var from: Vector3 = b.player.state.pos
	_key(KEY_W, true); await _wait(2.0); _key(KEY_W, false)
	_check("W walks", b.player.state.pos.distance_to(from) > 3.0)
	await _press(KEY_F3); await _wait(1.5); _check("F3 shows the frames per second", FpsMeter.visible and FpsMeter._label.text.contains("FPS"))
	await _shot("battle")
	await _press(KEY_F3); await _wait(.2); _check("F3 hides them", not FpsMeter.visible)
	_check("frames are limited to the screen", Engine.max_fps == roundi(DisplayServer.screen_get_refresh_rate()))
	await _press(KEY_ESCAPE); await _wait(.5); _check("Escape pauses", get_tree().paused and b.pause.visible); _check("the pause needs few frames", Engine.max_fps == 60); await _shot("pause")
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
	_check("the hour is back", absf(b.world.hour - WeatherPresets.hour_of(b.sim.match_state().time, 23.0)) < .2)
	_check("place and time are back", b.player.state.pos.distance_to(here) < 3.0 and absf(b.sim.match_state().time - at.time) < 6.0 and b.options.race == "elf" and b.options.map == "L02")
	await _shot("loaded")
	await _press(KEY_R); await _wait(2.5); _check("R kills and the respawn page opens", b.respawn.visible); await _shot("respawn")
	await _click("Elven Archer"); await _click(b.respawn.go.caption, b.respawn.go); await _wait(5.0)
	_check("back as an archer", b.player.state.get("alive", false) and b.player.state.get("kind", -1) == 2); await _shot("again")
	await _autosaves(b)
	var clock: float = b.sim.match_state().time; b.sim.spoil(); await _wait(2.5)
	_check("a fault in the rules does not end the battle", _main._scene == b and not b.sim.is_stuck() and FileAccess.file_exists("user://faults.log") and b.sim.match_state().time < clock + 2.4); await _shot("fault")
	b.sim.end_match(0); await _wait(4.5)
	_check("no way back into a battle that is over", not Saves.newest().begins_with("slot_")); for s in Saves.list(): if s.slot: Saves.remove(s.file)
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

## Twelve battles saved by themselves leave ten files, the newest of them can be gone on with, and F5's own save is not touched.
func _autosaves(b: Battle) -> void:
	var before := Saves.list().size(); var own := Saves.newest(true); var slow := 0
	_check("a battle is saved by itself every three minutes", Settings.autosave == 180 and b.autosave != null)
	Settings.autosave = 1; await _wait(1.5); Settings.autosave = 180 # the clock starts the first
	for i in 12:
		while b.autosave._busy: await get_tree().process_frame
		var t := Time.get_ticks_usec(); b.autosave.start(); slow = maxi(slow, Time.get_ticks_usec() - t)
	while b.autosave._busy: await get_tree().process_frame
	var all := Saves.list(); var slots := all.filter(func(s: Dictionary) -> bool: return s.slot)
	_check("the last ten are kept", slots.size() == Saves.SLOTS and all.size() == before + Saves.SLOTS)
	_check("with a picture each", slots.all(func(s: Dictionary) -> bool: return s.has("picture")))
	_check("the newest save is one of them, the newest own one is the same", Saves.newest().begins_with("slot_") and Saves.newest(true) == own)
	_check("it can be read", Saves.read(Saves.newest()).saved.sim.size() > 1000)
	print("flow: the game waits at most %.1f ms for a battle saved by itself" % (slow / 1000.0))

## The gallery: one unit with a movement, one building, one sound, and back. With `all` also the other kinds of model.
func _gallery(all: bool) -> void:
	await _click("Gallery"); await _wait(.6)
	var page: Control = _main._scene.stage.find_children("*", "Control", false, false).filter(func(c: Control) -> bool: return c.get_script() == _main._scene.Gallery)[0]
	var letter: String = _main._scene.options.race.left(1).to_upper()
	await _pick(page, "Units", letter + "-U05"); await _click("attack chop" if letter == "H" else "attack bash"); await _wait(1.0)
	_check("a unit moves in the gallery", "attack_" in page.stage.clip and page.stage.triangles() > 500)
	if all:
		await _click("Red"); await _click("LOD2"); await _wait(.2); _check("a lighter level of detail", page.stage.triangles() < 1000)
		await _click("LOD0"); await _wait(.6); await _shot("gallery_unit")
		await _pick(page, "Units", letter + "-U11"); await _click("walk"); await _wait(1.2)
		_check("a beast walks on its own bones", page.stage.is_beast() and page.stage.clip == "walk"); await _shot("gallery_beast")
	await _pick(page, "Buildings", letter + "-B01"); await _click("Damaged"); await _wait(.3)
	_check("a building is damaged", page.stage.state == "damaged")
	await _click("Break"); await _wait(.6); await _shot("gallery_building")
	if all:
		await _pick(page, "Machines", letter + "-S01"); await _wait(.8); await _shot("gallery_machine")
		await _pick(page, "Weapons", letter + "-W05"); await _pick(page, "Arms", letter + "-U01-arms"); await _wait(.8); await _shot("gallery_arms")
		await _pick(page, "Maps", "L01_W01_day"); await _wait(.3); await _shot("gallery_map")
		await _pick(page, "Props", "X-P01"); await _wait(.8); await _shot("gallery_prop")
	await _pick(page, "Music", letter + "-T01"); await _wait(1.0)
	_check("a sound plays and the theme rests", page.bar.player.playing and page.bar.player.get_playback_position() > 0.2 and _main._scene.tune.stream_paused)
	await _shot("gallery_sound")
	await _click("Stop"); await _wait(.3); _check("and stops", not page.bar.player.playing and not _main._scene.tune.stream_paused)
	await _click("Back"); await _wait(.5); _check("back to the title page", _main._scene.page == "title" and not is_instance_valid(page))

## The page that tells how a battle works, and back.
func _guide() -> void:
	await _click("How to play"); await _wait(.8); _check("the explanation opens", _main._scene.page == "guide"); await _shot("guide")
	await _click("Back"); await _wait(.5)

## The new pages in the skin of one people, for looking at them.
func _tour(people: String) -> void:
	_main._scene.demo("", people); await _wait(.8); await _shot("title")
	await _guide()
	await _gallery(true)
	await _click("Battle"); await _wait(.8); await _shot("setup")
	await _click("200 against 200"); await _wait(.8); await _shot("armies")
	await _click("Back"); await _wait(.5); await _click(LEADERS); await _wait(.8); await _shot("commanders")
	_end()

## Chooses a kind, searches for the ID and clicks its row.
func _pick(page: Control, kind: String, id: String) -> void:
	await _click(kind)
	if page.kind != kind: await _click(kind) # a click can be lost while a heavy frame is drawn
	page.search.text = id; page.search.text_changed.emit(id); await _wait(.2)
	var found: Array = page.shown.filter(func(it: Dictionary) -> bool: return it.id == id)
	_check("%s is listed" % id, not found.is_empty())
	if found.is_empty(): return
	var list: ItemList = page.list
	list.ensure_current_is_visible(); await _wait(.05)
	var i: int = page.shown.find(found[0])
	list.select(i); list.item_selected.emit(i)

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
	await _click(LEADERS); await _wait(.5)
	var led: Control = _main._scene.stage.find_children("*", "Control", false, false).filter(func(c: Control) -> bool: return c.get_script() == _main._scene.Command)[0]
	await _click("", led._sheets[1].get_node(OTHER + "1")); await _wait(.3)
	_check("the enemy gets another commander, we do not", led.chosen[1] == OTHER and led.chosen[0] == Who.FIRST)
	await _shot("commanders"); await _click("Back"); await _wait(.5)
	_check("and he is kept", _main._scene.options.enemy_commander == OTHER and _main._scene.options.commander == Who.FIRST)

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
	var up := node.get_parent()
	while up and not up is ScrollContainer: up = up.get_parent()
	if up: up.ensure_control_visible(node); await _wait(.05) # a click beside the list would hit something else
	var at := node.get_global_transform_with_canvas() * (node.size * .5)
	at = get_tree().root.get_final_transform() * at
	for down in [true, false]:
		var m := InputEventMouseMotion.new(); m.position = at; m.global_position = at; Input.parse_input_event(m)
		var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.position = at; e.global_position = at; Input.parse_input_event(e)
		await _wait(.08)

func _shot(id: String) -> void:
	await RenderingServer.frame_post_draw
	print("flow: at %d s, %s" % [Time.get_ticks_msec() / 1000, id])
	_n += 1; get_viewport().get_texture().get_image().save_png("%s/flow%d_%s.png" % [_folder, _n, id])

## Sets the hour slider of the setup page.
func _night(hour: float) -> void:
	for r: Node in _main._scene.find_children("*", "", true, false):
		if r is Range and r.max_value == 23.5: r.value = hour
	await _wait(.2)
