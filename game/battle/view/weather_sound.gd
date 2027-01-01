class_name WeatherSound
extends Node
## The weather as it is heard: wind, sand and rain as loops that follow the look of the hour, and thunder after the lightning.
## The sounds are made in assets_src/audio/build_audio.py.
const LOOPS := {"wind": "X-F110", "sand": "X-F111", "rain": "X-F112"}
const THUNDER := ["X-F113", "X-F114"]
const QUIET := .002
var _loops := {} # name -> player
var _loud := {} # name -> how loud now, 0 to 1
var _world: WorldView
var _thunder := AudioStreamPlayer.new()
var _wait: Array[float] = [] # seconds until each thunder on its way is heard

func _init(world: WorldView) -> void:
	_world = world

func _ready() -> void:
	for k: String in LOOPS:
		var path := Assets.sound(LOOPS[k])
		if not ResourceLoader.exists(path): continue
		var s: AudioStreamOggVorbis = (load(path) as AudioStreamOggVorbis).duplicate(); s.loop = true
		var p := AudioStreamPlayer.new(); p.stream = s; p.bus = "Effects"; p.volume_db = -80; add_child(p); _loops[k] = p; _loud[k] = 0.0
	_thunder.bus = "Effects"; _thunder.max_polyphony = 2; add_child(_thunder)
	_world.struck.connect(func() -> void: _wait.append(randf_range(.4, 3.2)))

## How loud each of them should be in this weather.
static func wanted(w: Dictionary) -> Dictionary:
	var wind: float = clampf((w.get("wind", 5.0) - 2.0) / 22.0, 0.0, 1.0)
	var sand: float = clampf(w.get("drift", 0.0) * 1.6, 0.0, 1.0) if (w.get("drift_tint", Color.WHITE) as Color).b < .5 else 0.0
	return {"wind": .05 + .50 * pow(wind, .8), "sand": sand * .8, "rain": clampf(w.get("splash", 0.0), 0.0, 1.0) * .55}

func _process(dt: float) -> void:
	var w: Dictionary = _world.look()
	if not w.is_empty():
		var goal := wanted(w)
		for k: String in _loops:
			_loud[k] = move_toward(_loud[k], goal[k], dt * .35)
			var p: AudioStreamPlayer = _loops[k]
			if _loud[k] < QUIET:
				if p.playing: p.stop()
			else:
				p.volume_db = linear_to_db(_loud[k])
				if not p.playing: p.play(randf() * 8.0)
	for i in range(_wait.size() - 1, -1, -1):
		_wait[i] -= dt
		if _wait[i] > 0.0: continue
		_wait.remove_at(i); _thunder.stream = load(Assets.sound(THUNDER.pick_random())); _thunder.volume_db = randf_range(-9.0, -2.0); _thunder.play()
