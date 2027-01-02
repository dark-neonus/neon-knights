extends CanvasLayer
## F2 anywhere: takes a picture at once, stops the game and asks what is wrong. A report is a folder on this computer, with a number of its own;
## nothing is sent. What is in it, and how the reports are worked through: docs/BUGS.md, scripts/bugs.py.

const Kit := preload("res://ui/kit/kit.gd")
const Footprint := preload("res://battle/footprint.gd")
const KEY := KEY_F2

var last := ""          # folder of the last report written
var busy := false       # its battle is still being written
var _page: Control
var _shot: Image
var _was := {}          # how the game stood before the page
var _label := Label.new()
var _task := -1


func _ready() -> void:
	layer = 125; process_mode = PROCESS_MODE_ALWAYS
	_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP, Control.PRESET_MODE_MINSIZE, 24); _label.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE; _label.hide()
	_label.add_theme_font_override("font", Kit.bold); _label.add_theme_font_size_override("font_size", 30); _label.add_theme_color_override("font_color", Kit.PAPER)
	_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, .85)); _label.add_theme_constant_override("outline_size", 8)
	add_child(_label)


## Where reports go: beside the records of battles if there is a folder for them, else in the player's own. Tests have another one.
static func folder() -> String:
	if OS.has_environment("NK_BUGS"): return OS.get_environment("NK_BUGS")
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] != "play": return ProjectSettings.globalize_path("user://bugs_test")
	var own := Footprint.home()
	return own.path_join("bugs") if own else ProjectSettings.globalize_path("user://bugs")


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY and not _page:
		get_viewport().set_input_as_handled(); open()


func open() -> void:
	if _page or busy: return
	_shot = get_viewport().get_texture().get_image()
	if not _shot: return
	_shot.convert(Image.FORMAT_RGB8)
	var b := _battle(); var scene: Node = b if b else _scene()
	_was = {"paused": get_tree().paused, "mouse": Input.mouse_mode, "focus": get_viewport().gui_get_focus_owner(), "battle": b}
	get_tree().paused = true; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if b: b.hud.book.close(); b.sim.begin_recall(); _was.rows = b.trace.rows(); _was.about = b.about()
	_page = preload("res://ui/pages/bug.gd").new(); add_child(_page)
	_page.kept.connect(_keep); _page.dropped.connect(_close)
	var people: Variant = b.options.race if b else scene.get("race") if scene else null
	_page.open(_shot, people if people is String else "human")


func _close() -> void:
	_page.queue_free(); _page = null; _shot = null
	get_tree().paused = _was.paused; Input.mouse_mode = _was.mouse
	if is_instance_valid(_was.focus) and _was.focus.is_visible_in_tree(): _was.focus.grab_focus()
	_was = {}


func _battle() -> Battle:
	var b := get_tree().get_first_node_in_group("battle") as Battle
	return b if b and b.trace and not b.is_queued_for_deletion() else null

func _scene() -> Node:
	var main := get_tree().current_scene
	return main.get("_scene") if main and main.get("_scene") else main


## The words and the picture are on the disk before the game goes on; the battle follows beside it.
func _keep(text: String) -> void:
	var root := folder(); var n := _next(root); var id := "BUG-%04d" % n; var to := root.path_join(id)
	if n == 0 or DirAccess.make_dir_recursive_absolute(to) != OK: _tell("The report could not be written"); return
	var b: Battle = _was.battle if is_instance_valid(_was.battle) else null
	var d := {"id": id, "status": "open", "text": text, "made": Time.get_datetime_string_from_system(), "game": ProjectSettings.get_setting("application/config/version"), "code": _commit(),
		"page": _where(b), "screen": [_shot.get_width(), _shot.get_height()], "fps": Engine.get_frames_per_second(), "system": OS.get_name(), "processor": OS.get_processor_name(), "graphics": RenderingServer.get_video_adapter_name(), "settings": {}}
	for key: String in Settings.KEYS: d.settings[key] = Settings.read(key)
	if b:
		var s := b.player.state; var o := b.options.duplicate(true); o.erase("saved")
		d.battle = {"second": snappedf(b._match.get("time", 0.), .01), "options": o, "alive": s.get("alive", false), "unit": b.libs[0].name_of(s.kind) if s.has("kind") else "", "place": str(s.get("pos", "")), "yaw": b.player.yaw, "pitch": b.player.pitch,
			"men": str(b._match.get("alive", "")), "near": str(b._near), "record": b.record.file.get_file() if b.record else ""}
	if not _write(to.path_join("report.json"), JSON.stringify(d, "\t", false)) or _shot.save_png(to.path_join("screenshot.png")) != OK:
		_tell("The report could not be written"); return
	_write(to.path_join("log.txt"), _log())
	if b and b.record: b.record.note("bug", {"id": id})
	var rows: Array = _was.get("rows", []); var about: Dictionary = _was.get("about", {}); var shot := _shot
	last = to; _close(); _tell(id + " is written down")
	if b: _states(b, to, rows, about, shot)


## The battle as it was every three seconds before, each file a save that can be loaded, and the trace.
func _states(b: Battle, to: String, rows: Array, about: Dictionary, shot: Image) -> void:
	busy = true
	var all: Array = []
	for i in 1200: # the copies are being turned into text
		if not is_instance_valid(b) or b.is_queued_for_deletion(): break
		all = b.sim.take_recall()
		if all: break
		await get_tree().process_frame
	var options := b.options.duplicate(true) if all else {}; options.erase("saved")
	var looks := all.map(func(c: Dictionary) -> Vector2: return b.trace.look_at(c.t))
	_task = WorkerThreadPool.add_task(func() -> void:
		var f := FileAccess.open(to.path_join("trace.jsonl.gz"), FileAccess.WRITE)
		if f: f.store_buffer(preload("res://battle/trace.gd").text(rows).to_utf8_buffer().compress(FileAccess.COMPRESSION_GZIP)); f.close()
		for i in all.size():
			Saves.store(to.path_join("state_%02d.sav" % roundi(all[-1].t - all[i].t)), about, shot if i == all.size() - 1 else null, options, all[i].sim, looks[i]), false, "bug report")
	while not WorkerThreadPool.is_task_completed(_task): await get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(_task); _task = -1; busy = false


func _exit_tree() -> void:
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task); _task = -1


## The next number. One that was given is never given again, also if its folder is gone. 0: the folder cannot be used.
static func _next(root: String) -> int:
	if DirAccess.make_dir_recursive_absolute(root) != OK: return 0
	var file := root.path_join("last.txt"); var n := FileAccess.get_file_as_string(file).to_int() if FileAccess.file_exists(file) else 0
	for d in DirAccess.get_directories_at(root): if d.begins_with("BUG-"): n = maxi(n, d.trim_prefix("BUG-").to_int())
	return n + 1 if _write(file, str(n + 1)) else 0


static func _write(path: String, text: String) -> bool:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if not f: push_warning("Report: " + error_string(FileAccess.get_open_error())); return false
	f.store_string(text)
	return f.get_error() == OK


func _where(b: Battle) -> String:
	if b: return "pause" if b.pause.visible else "respawn" if b.respawn.visible and b._down > 1.6 else "battle"
	var s := _scene()
	return str(s.name) + (", " + str(s.get("page")) if s and s.get("page") else "") if s else ""


## The commit the game runs from, if it runs from the project.
static func _commit() -> String:
	var git := ProjectSettings.globalize_path("res://").path_join("../.git")
	if not FileAccess.file_exists(git.path_join("HEAD")): return ""
	var head := FileAccess.get_file_as_string(git.path_join("HEAD")).strip_edges()
	if not head.begins_with("ref: "): return head
	var file := git.path_join(head.trim_prefix("ref: "))
	return FileAccess.get_file_as_string(file).strip_edges().left(12) if FileAccess.file_exists(file) else ""


## The end of the game's own log, with its warnings and errors.
static func _log() -> String:
	var f := FileAccess.open(str(ProjectSettings.get_setting("debug/file_logging/log_path", "user://logs/godot.log")), FileAccess.READ)
	if not f: return ""
	f.seek(maxi(f.get_length() - 30000, 0))
	return f.get_buffer(30000).get_string_from_utf8()


func _tell(text: String) -> void:
	_label.text = text; _label.show()
	await get_tree().create_timer(3., true).timeout
	if _label.text == text: _label.hide()
