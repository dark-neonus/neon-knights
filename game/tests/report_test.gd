extends SceneTree
## The crowded map, the page of the fallen with its map, a report of a bug by F2, and the marks after the battle:
##   scripts/turn.sh tools/godot/godot --path game --resolution 1920x1080 -s tests/report_test.gd -- <folder> [map=L04 mode=M06 race=necropolis army=3000]
## With `state=FILE` (and `slow`: where long pictures come from) only a picture from the eyes of the player in that file of a report: <folder>/state.png
var b: Node
var bad := 0


func _initialize() -> void: _run.call_deferred()


func _check(what: String, ok: bool) -> void:
	print("REPORT ", "ok  " if ok else "BAD ", what); bad += int(not ok)


func _start(o: Dictionary) -> void:
	b = load("res://battle/battle.gd").new()
	b.bot = load("res://tests/siege_test.gd").get_script_constant_map().Quiet.new()
	b.options.merge(o, true); root.add_child(b)


func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args(); var out := args[0]; var bugs: Node = root.get_node("Bugs")
	for a in args: if a.begins_with("state="): await _state(a.trim_prefix("state="), out); return
	var o: Dictionary = load("res://tests/bot.gd").new(9999., "").options(args.slice(1))
	_start({"map": "L04", "mode": "M06", "weather": "W02", "army": 3000, "race": "necropolis", "enemy_race": "human", "unit": "U12", "heroes": [true, true]}.merged(o, true))
	await create_timer(3.).timeout
	# 1. names on the map, all in one place
	await _press(KEY_M); await create_timer(.6).timeout; await _shot(out + "/crowd_start"); _names("at the start")
	await create_timer(25.).timeout; await _shot(out + "/crowd_later"); _names("later")
	await _press(KEY_M); await create_timer(.4).timeout; _names("on the small map")
	# 2. a report
	var t: float = b.sim.match_state().time; var root_: String = bugs.folder(); var before: int = _count(root_)
	await _press(KEY_F2); await create_timer(.5).timeout
	_check("F2 stops the game and shows the page", paused and bugs._page != null)
	await _shot(out + "/bug_page"); await _click(bugs._page.find_child("Drop", true, false)); await create_timer(.2).timeout
	_check("the cross throws it away", not paused and not bugs._page and _count(root_) == before)
	await create_timer(.5).timeout; await _press(KEY_F2); await create_timer(.3).timeout
	for c in "The tower eats me, M F2 R": var e := InputEventKey.new(); e.unicode = c.unicode_at(0); e.pressed = true; Input.parse_input_event(e)
	await create_timer(.2).timeout
	_check("words go into the field", bugs._page.field.text == "The tower eats me, M F2 R")
	await _shot(out + "/bug_words"); t = b.sim.match_state().time; var at: Vector3 = b.player.state.pos
	await _click(bugs._page.find_child("Keep", true, false)); await create_timer(.1).timeout
	_check("the game goes on", not paused and not bugs._page)
	await _shot(out + "/bug_told")
	while bugs.busy: await process_frame
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(bugs.last + "/report.json"))
	_check("words, number and battle are written: %s" % d.id, d.text == "The tower eats me, M F2 R" and bugs.last.ends_with(d.id) and d.battle.options.map == b.options.map and absf(d.battle.second - t) < .2)
	var files := Array(DirAccess.get_files_at(bugs.last)); files.sort(); print("REPORT ", files)
	var states := files.filter(func(f: String) -> bool: return f.ends_with(".sav")); var sizes := 0
	for f: String in files: sizes += FileAccess.open(bugs.last + "/" + f, FileAccess.READ).get_length()
	print("REPORT %.1f MB" % (sizes / 1e6))
	_check("the picture and the trace are there", "screenshot.png" in files and "trace.jsonl.gz" in files)
	_check("the battle from ten seconds before is there", states.size() >= 4 and states[-1].trim_prefix("state_").to_int() >= 10)
	# 3. the page of the fallen
	b.sim.give_up(); await create_timer(2.6).timeout
	_check("the page of the fallen opens", b.respawn.visible and b.respawn.map != null); await _shot(out + "/respawn")
	var ours: Array = b.respawn.points.filter(func(p: Dictionary) -> bool: return p.owner == 0); var i: int = b.respawn.points.find(ours[-1])
	await _click(b.respawn.map.get_node("Point%d" % i)); await create_timer(.3).timeout
	_check("a click on the map chooses %s" % ours[-1].name, b.respawn.point == i); await _shot(out + "/respawn_chosen")
	await _click(b.respawn.go); await create_timer(4.).timeout
	var back: Vector3 = b.player.state.pos
	_check("he comes back there, %.0f m from the mark" % Vector2(back.x, back.z).distance_to(ours[-1].at), b.player.state.alive and (i == 0 or Vector2(back.x, back.z).distance_to(ours[-1].at) < 90.))
	# 4. marks after the battle
	var rec := out + "/rated.nkb"; FileAccess.open(rec, FileAccess.WRITE).close()
	var r: Node = (load("res://ui/pages/results.tscn") as PackedScene).instantiate(); var story: Dictionary = b.story.story(); story.record = rec
	b.queue_free(); await process_frame; root.add_child(r); await process_frame
	r.open({"won": true, "reason": "The enemy's castle is taken", "score": Vector2(5906, 3387), "kills": 1238, "deaths": 4, "time": 1456., "race": b.options.race if is_instance_valid(b) else "necropolis", "story": story})
	await create_timer(1.).timeout; await _shot(out + "/results"); await _click(r.stage.get_node("Rate")); await create_timer(.4).timeout
	for m: Array in r.MARKS: if m[0] != "length": r.stage.find_child("Mark_" + m[0], true, false).value = 8
	await create_timer(.2).timeout; await _shot(out + "/rate"); await _click(r.stage.get_node("RateSave")); await create_timer(.5).timeout
	await _shot(out + "/rated")
	var told := false
	var f := FileAccess.get_file_as_bytes(rec); print("REPORT record of the marks: ", f.size(), " bytes"); told = f.size() > 40
	_check("the marks are written", told)
	# 5. and the report goes on as a battle
	var o2 := Saves.fetch(bugs.last + "/" + states[-1]); r.queue_free(); await process_frame
	_start(o2); await create_timer(2.).timeout
	_check("the battle before the report can be played", b.sim.match_state().time < t - 7. and b.sim.match_state().time > t - 18.)
	print("REPORT ", "ok" if bad == 0 else "%d BAD" % bad); b.queue_free(); await create_timer(.3).timeout; quit(bad)


## Which part of the game holds up the long pictures of forty seconds: `state=FILE slow`.
func _slow() -> void:
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var was := Time.get_ticks_usec(); var end := was + 40000000; var n := 0; var long := 0
	while was < end:
		await process_frame
		var now := Time.get_ticks_usec(); var ms := (now - was) / 1000.; was = now; n += 1
		if ms > 45.: long += 1; print("REPORT %6.1f s  %4.0f ms  parts %s  tick %.0f ms  render %.0f ms  card %.0f ms" % [b.sim.match_state().time, ms, Array(b.spent).map(func(v: int) -> int: return v / 1000), b.sim.last_tick(), RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid()), RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())])
	print("REPORT %d pictures, %d longer than 45 ms" % [n, long])


## No name stands on another.
func _names(when: String) -> void:
	var w: Array = b.hud.chart.bands.written; var over := 0
	for i in w.size(): for j in i: over += int(w[i].intersects(w[j]))
	_check("%s %d names, none over another" % [when, w.size()], over == 0 and w.size() > 0)


func _state(file: String, out: String) -> void:
	var o := Saves.fetch(file)
	if not o: print("REPORT cannot be read: ", file); quit(1); return
	_start(o); b.process_mode = Node.PROCESS_MODE_ALWAYS
	if "slow" in OS.get_cmdline_user_args(): await create_timer(3.).timeout; await _slow(); quit(); return
	await create_timer(1.5).timeout; await _shot(out + "/state"); b.hud.chart.place(2, b.hud.size); await create_timer(.4).timeout; await _shot(out + "/state_map")
	quit()


func _count(at: String) -> int: return DirAccess.get_directories_at(at).size() if DirAccess.dir_exists_absolute(at) else 0


func _press(k: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = down; Input.parse_input_event(e)
		await create_timer(.05, true).timeout


func _click(node: Control) -> void:
	if not node: _check("a button is missing", false); return
	var at: Vector2 = root.get_final_transform() * (node.get_global_transform_with_canvas() * (node.size * .5))
	for down in [true, false]:
		var m := InputEventMouseMotion.new(); m.position = at; m.global_position = at; Input.parse_input_event(m)
		var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.position = at; e.global_position = at; Input.parse_input_event(e)
		await create_timer(.08, true).timeout


func _shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(file + ".png")
