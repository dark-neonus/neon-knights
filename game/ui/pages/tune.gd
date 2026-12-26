extends AudioStreamPlayer
## One theme behind a page: the town of a people, a victory, a defeat. Fades from one to the next.
const Cfg := preload("res://profile/settings.gd")
const LETTER := {"human": "H", "elf": "E", "necropolis": "N"}
var _id := ""
var _fade: Tween
static var _greeted := false # the title theme opens the game once, then the town of the people follows

func _init() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if AudioServer.get_bus_index("Music") < 0: Cfg.apply()
	bus = "Music"

func theme(race: String, number: String, again := true) -> void:
	var id: String = LETTER.get(race, "H") + "-" + number
	if id == _id or not ResourceLoader.exists(Assets.sound(id)): return
	if number == "T10" and not _greeted and ResourceLoader.exists(Assets.sound("X-T10")):
		_greeted = true; _id = id; _start("X-T10", false)
		finished.connect(func() -> void: _start(_id, true), CONNECT_ONE_SHOT); return
	_id = id; _start(id, again)

func _start(id: String, again: bool) -> void:
	var s: AudioStreamOggVorbis = load(Assets.sound(id)); s.loop = again
	if _fade: _fade.kill()
	_fade = create_tween()
	if playing: _fade.tween_property(self, "volume_db", -40.0, .9).set_ease(Tween.EASE_IN)
	_fade.tween_callback(func() -> void: stream = s; volume_db = -14.0; play())
	_fade.tween_property(self, "volume_db", -3.0, .8 if again else .1)
