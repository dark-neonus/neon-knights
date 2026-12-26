extends AudioStreamPlayer
## One theme behind a page: the town of a people, a victory, a defeat. Fades from one to the next.
const Cfg := preload("settings.gd")
const LETTER := {"human": "H", "elf": "E", "necropolis": "N"}
var _id := ""
var _fade: Tween

func _init() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if AudioServer.get_bus_index("Music") < 0: Cfg.apply()
	bus = "Music"

func theme(race: String, number: String, again := true) -> void:
	var id: String = LETTER.get(race, "H") + "-" + number
	if id == _id or not ResourceLoader.exists("res://assets/audio/%s.ogg" % id): return
	_id = id
	var s: AudioStreamOggVorbis = load("res://assets/audio/%s.ogg" % id); s.loop = again
	if _fade: _fade.kill()
	_fade = create_tween()
	if playing: _fade.tween_property(self, "volume_db", -40.0, .5)
	_fade.tween_callback(func() -> void: stream = s; volume_db = -3.0; play())
