extends Node
## Writes down how a battle went, for looking at it later: scripts/footprints.py reads it, docs/FOOTPRINTS.md tells what is in it.
## Nothing leaves this computer. Off, unless it is switched on in the settings or a folder `analytics.local` lies in or above the game's folder.
## A file is a row of gzip parts, each with lines of JSON, so what was written before a crash can still be read.

const PLAYER_EVERY := .25 # seconds
const STATE_EVERY := 5.
const UNITS_EVERY := 10.
const WRITE_EVERY := 20.
const FALLEN_EVERY := 1.
const SUMS_EVERY := 30.
const TOLD := {11: "hit", 12: "hurt", 13: "died", 14: "flag", 16: "gate", 17: "wave", 18: "blast", 20: "head", 22: "sweep", 23: "wall", 26: "crash", 27: "skill", 29: "order", 30: "place", 31: "champion", 32: "parry"} # events of battle.gd
const ABOUT_ME := [11, 12, 13, 20, 32]

var battle: Battle
var file := ""
var _lines := PackedStringArray()
var _task := -1
var _wait := {"p": 0., "s": 0., "u": 0., "w": 5., "f": FALLEN_EVERY, "h": SUMS_EVERY}
var _frames := 0
var _worst := 0.
var _clock := 0.
var _closed := false
var _asked := 0. # seconds until the followers are counted
var _ends := 0   # deaths of the player written down


## Where records go; "" if none are wanted. Tests record only when NK_RECORD names a folder.
static func folder() -> String:
	if OS.has_environment("NK_RECORD"): return OS.get_environment("NK_RECORD")
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] != "play": return ""
	var own := home()
	if own: return own.path_join("battles")
	return ProjectSettings.globalize_path("user://battles") if Settings.record else ""


## The folder `analytics.local` in or above the folder of the project or of the program, "" if there is none.
static func home() -> String:
	for start: String in [ProjectSettings.globalize_path("res://"), OS.get_executable_path().get_base_dir()]:
		var at := start.trim_suffix("/")
		for i in 6:
			if at.length() < 2: break
			if DirAccess.dir_exists_absolute(at.path_join("analytics.local")): return at.path_join("analytics.local")
			at = at.get_base_dir()
	return ""


## Begins a record of a battle that is about to start, or returns null.
static func of(b: Battle) -> Node:
	var to := folder()
	if not to: return null
	if DirAccess.make_dir_recursive_absolute(to) != OK:
		push_warning("Battles cannot be recorded in " + to); return null
	var me: Node = load("res://battle/footprint.gd").new()
	me.battle = b
	me.file = to.path_join("%s_%s_%s_%s.nkb" % [Time.get_datetime_string_from_system().replace(":", "-"), b.options.map, b.options.race, b.options.enemy_race])
	return me


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	battle.sim.watch(true)
	var o := battle.options.duplicate(true); o.erase("saved")
	for key: String in o.keys():
		if o[key] is PackedInt32Array: o[key] = Array(o[key])
		elif o[key] is Array: o[key] = (o[key] as Array).map(func(v: Variant) -> Variant: return Array(v) if v is PackedInt32Array else v)
	var settings := {}
	for key in Settings.KEYS: settings[key] = Settings.read(key)
	var land := battle.sim.places()
	_put({"k": "head", "format": 2, "game": ProjectSettings.get_setting("application/config/version"), "begun": Time.get_datetime_string_from_system(), "options": o, "settings": settings,
		"size": battle.sim.map_size(), "bases": str(land.get("bases", "")), "flags": battle.sim.match_state().flags.map(func(f: Dictionary) -> Array: return [f.name, _r(f.pos.x), _r(f.pos.y)]),
		"system": OS.get_name(), "processor": OS.get_processor_name(), "graphics": RenderingServer.get_video_adapter_name(), "screen": [get_viewport().size.x, get_viewport().size.y]})


## Something the player has done or chosen.
func note(what: String, more: Dictionary = {}) -> void:
	_put({"k": "do", "t": _now(), "what": what}.merged(more))


## An order, and ten seconds later how many men still follow it.
func ordered(which: int, men: int) -> void:
	note("order", {"order": which, "men": men}); _asked = 10. if men > 0 else 0.


## A spell that did not come about. `why`: numbers of native/src/sim/deeds.rs.
func refuse(skill: int, why: int) -> void: note("refused", {"skill": skill, "why": why})


## How the player liked the battle, asked on the page after it: marks from 1 to 10 by the names in results.gd, only those he gave.
static func verdict(to: String, marks: Dictionary) -> void: _add(to, {"k": "verdict", "marks": marks})


## What the page after the battle told, as numbers, and the page itself as a picture beside the record: same name, .jpg.
static func page(to: String, told: Dictionary) -> void: _add(to, {"k": "page"}.merged(told))
static func picture(to: String, img: Image) -> void:
	WorkerThreadPool.add_task(func() -> void:
		var bad := img.save_jpg(to.get_basename() + ".jpg", .9)
		if bad: push_warning("Page not saved: " + error_string(bad)))


## One more line after the record is closed.
static func _add(to: String, line: Dictionary) -> void:
	var f := FileAccess.open(to, FileAccess.READ_WRITE)
	if not f: push_warning("Not written down: " + error_string(FileAccess.get_open_error())); return
	f.seek_end(); f.store_buffer((JSON.stringify(line) + "\n").to_utf8_buffer().compress(FileAccess.COMPRESSION_GZIP))


## Once a picture, with the events of this picture.
func frame(dt: float, heard: PackedFloat32Array) -> void:
	if _closed: return
	_clock += dt; _frames += 1; _worst = maxf(_worst, dt)
	for i in range(0, heard.size(), 6):
		var what := int(heard[i])
		if TOLD.has(what): _put({"k": "ev", "t": _now(), "what": TOLD[what], "x": _r(heard[i + 1]), "y": _r(heard[i + 2]), "z": _r(heard[i + 3]), "a": _r(heard[i + 4]), "b": _r(heard[i + 5])})
	var no := battle.sim.take_refused()
	for i in range(0, no.size(), 2): refuse(no[i], no[i + 1])
	if _asked > 0.:
		_asked -= dt
		if _asked <= 0.: note("followed", {"men": battle.sim.followers()})
	for key: String in _wait: _wait[key] -= dt
	if _wait.p <= 0.: _wait.p = PLAYER_EVERY; _player()
	if _wait.s <= 0.: _wait.s = STATE_EVERY; _state()
	if _wait.u <= 0.: _wait.u = UNITS_EVERY; _put({"k": "units", "t": _now(), "men": Marshalls.raw_to_base64(battle.sim.footprint())})
	if _wait.f <= 0.: _wait.f = FALLEN_EVERY; _fallen()
	if _wait.h <= 0.: _wait.h = SUMS_EVERY; _sums()
	if _wait.w <= 0.: _wait.w = WRITE_EVERY; _write()


func _player() -> void:
	var s: Dictionary = battle.player.state
	if not s.get("alive", false):
		_put({"k": "me", "t": _now(), "dead": true}); return
	var d := {"k": "me", "t": _now(), "at": [_r(s.pos.x), _r(s.pos.y), _r(s.pos.z)], "go": [_r(s.vel.x), _r(s.vel.y)], "look": [_r(battle.player.yaw, .01), _r(battle.player.pitch, .01)], "hp": _r(s.hp), "of": _r(s.hp_max), "kind": s.kind, "item": s.item,
		"kills": s.kills, "deaths": s.deaths, "blows": s.blows, "near": [battle._near.x, battle._near.y], "around": [battle._near_far.x, battle._near_far.y]}
	for key: String in ["air", "horse", "reins", "frozen", "slowed", "haste", "engine", "healing"]: # only what is so
		if s.get(key): d[key] = s[key]
	if s.get("perch", 0.) > 0.: d.perch = true
	if s.kind in [Player.HERO, Player.FLYER] and battle.sim.magic_state()[4] > 0.: d.wings = true
	_put(d)


## Everyone who fell in the last second, wherever it was.
func _fallen() -> void:
	var men := battle.sim.take_fallen()
	var w := battle.sim.ends()
	while _ends * 6 < w.size():
		var i := _ends * 6; _ends += 1
		_put({"k": "died", "t": _r(w[i], .01), "killer": int(w[i + 1]), "by": int(w[i + 2]), "far": _r(w[i + 3]), "at": [_r(w[i + 4]), _r(w[i + 5])], "near": [battle._near.x, battle._near.y]})
	if men.size(): _put({"k": "fallen", "t": _now(), "men": Marshalls.raw_to_base64(men)})


## What the player did by weapon and spell, and both sides by kind of soldier, since the battle began or was loaded.
func _sums() -> void:
	var mine := []; var d := battle.sim.deeds()
	for i in range(0, d.size(), 7): mine.append([int(d[i]), int(d[i + 1]), int(d[i + 2]), _r(d[i + 3]), int(d[i + 4]), _r(d[i + 5]), _r(d[i + 6])])
	_put({"k": "sums", "t": _now(), "mine": mine, "sides": [0, 1].map(func(t: int) -> Array: return Array(battle.sim.harm_by_kind(t)).map(func(v: float) -> int: return roundi(v)))})


func _state() -> void:
	var m := battle.sim.match_state()
	_put({"k": "state", "t": _now(), "score": [_r(m.score.x), _r(m.score.y)], "alive": [m.alive.x, m.alive.y], "pool": [m.pool.x, m.pool.y], "kills": [battle.sim.kills().x, battle.sim.kills().y],
		"flags": m.flags.map(func(f: Dictionary) -> Array: return [f.owner, _r(f.progress, .01), int(f.contested)]), "plans": Array(battle.sim.plans()), "led": battle.sim.followers(),
		"fps": _r(_frames / maxf(_clock, .01)), "worst": _r(_worst * 1000.)})
	_frames = 0; _clock = 0.; _worst = 0.


## The battle is over (`how`: won, lost, draw), or was left.
func close(how: String, more: Dictionary = {}) -> void:
	if _closed: return
	_fallen(); _sums(); _state(); _put({"k": "end", "t": _now(), "how": how}.merged(more)); _closed = true
	_write(); _rest()


func _exit_tree() -> void:
	if battle and battle.sim: close("left")
	_rest()


func _now() -> float: return _r(battle._match.get("time", 0.0), .01)
static func _r(v: float, step := .1) -> float: return snappedf(v, step)
func _put(d: Dictionary) -> void: if not _closed: _lines.append(JSON.stringify(d))


## Packs and writes beside the game, one part after the other.
func _write() -> void:
	if _lines.is_empty(): return
	_rest()
	var text := "\n".join(_lines) + "\n"; var to := file; _lines = PackedStringArray()
	_task = WorkerThreadPool.add_task(func() -> void:
		var f := FileAccess.open(to, FileAccess.READ_WRITE if FileAccess.file_exists(to) else FileAccess.WRITE)
		if not f: push_warning("Battle not recorded: " + error_string(FileAccess.get_open_error())); return
		f.seek_end(); f.store_buffer(text.to_utf8_buffer().compress(FileAccess.COMPRESSION_GZIP)))


func _rest() -> void:
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task); _task = -1
