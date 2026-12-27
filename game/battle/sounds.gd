class_name Sounds extends Node3D
## Battle sound: nearest events first, voices by character and mood, music by what happens around the player.
const EFFECT := {"swing": "Blade swing", "steel": "Steel hit", "flesh": "Body hit", "block": "Shield hit", "bow": "Bow shot", "arrow": "Arrow hit", "step": "Step grass",
	"plate": "Step armour", "armour": "Armour hit", "fall": "Body fall", "draw": "Sword draw", "horn": "Battle horn", "flag": "Flag captured",
	"hoof": "Hoof", "neigh": "Ghost horse", "wave": "Shockwave", "blast": "Fire burst", "cast": "Fire throw", "bone": "Bone hit", "bark": "Bark hit", "horn_elf": "Elven horn", "horn_necropolis": "Horn of the dead"}
const UNIT := ["H-U01", "H-U02", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U01", "H-U01"]
const FADE := 4.0 # between moods and pieces
const HOLD := 20.0 # a mood lasts at least this long
const CALM := 8.0 # and a new one must have been wanted this long, except a fight
var ear: Camera3D
var races := ["human", "human"] # own and enemy
const FOLDER := {"human": "H", "elf": "E", "necropolis": "N"}
var _sets := {}   # effect -> streams
var _voices := {} # "unit/sex/mood" -> streams
var _forts: Array = []
var _heard := {} # state -> piece heard last; "" for all together
var _music := {}  # state -> stream names
var _cache := {}
var _free: Array[AudioStreamPlayer3D] = []
var _flat: Array[AudioStreamPlayer] = []
var _tracks: Array[AudioStreamPlayer] = [AudioStreamPlayer.new(), AudioStreamPlayer.new()]
var _on := 0
var _part := [0.0, 0.0] # share of each of the two players in the fade
var _state := ""
var _held := HOLD
var _wish := "" # the mood wanted now, and since when
var _since := 0.0
var night := false # the calm music of the night; a cycle of day and night may change it
var _next_word := 3.0

func _ready() -> void:
	for b in ["Music", "Effects", "Voices"]:
		if AudioServer.get_bus_index(b) < 0: AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	var meta: Dictionary = Assets.list("audio")
	for id: String in meta:
		var m: Dictionary = meta[id]
		if m.kind == "Effects":
			for k in EFFECT: if m.name.begins_with(EFFECT[k]): _put(_sets, k, id)
		elif m.kind == "Voices" and m.has("mood"):
			for u in m.units: _put(_voices, "%s/%s/%s" % [u, "woman" if m.voice.contains("woman") else "man", m.mood], id)
	# The player hears the music of his own people.
	var r: String = FOLDER[races[0]]
	_music = {"battle": [r + "-T11", r + "-T01"] + (["H-T08"] if r == "H" else []), "siege": [r + "-T12"], "sneak": [r + "-T16"], "march": [r + "-T13"], "day": [r + "-T14", r + "-T10"], "night": [r + "-T15"]}
	night = get_parent().get("options") is Dictionary and get_parent().options.get("weather", "") in WeatherPresets.DARK # dusk and night
	for list: Array in _music.values(): list.assign(list.filter(func(id: String) -> bool: return ResourceLoader.exists(Assets.sound(id))))
	var sim: BattleSim = get_parent().get("sim")
	if sim: _forts = sim.castles()
	for d: Dictionary in [_sets, _voices, _music]: # reading a file during the fight would hold up a frame
		for list: Array in d.values():
			for id: String in list: _stream(id)
	for i in 44:
		var p := AudioStreamPlayer3D.new(); p.max_distance = 130; p.unit_size = 7; p.max_db = 2
		p.attenuation_filter_cutoff_hz = 9000; p.attenuation_filter_db = -14
		add_child(p); _free.append(p)
	for i in 6:
		var p := AudioStreamPlayer.new(); add_child(p); _flat.append(p)
	for t in _tracks: t.bus = "Music"; t.volume_db = -60; add_child(t)

func _put(d: Dictionary, k: String, id: String) -> void:
	if not d.has(k): d[k] = []
	d[k].append(id)

func _stream(id: String) -> AudioStream:
	if not _cache.has(id): _cache[id] = load(Assets.sound(id))
	return _cache[id]

## In the world, for example an enemy being hit.
func at(pos: Vector3, set_name: String, db := 0.0, pitch := 1.0) -> void:
	if _sets.has(set_name): _play(pos, _sets[set_name].pick_random(), db, pitch * randf_range(.93, 1.07), "Effects")

## At the player's own ears.
func own(set_name: String, db := 0.0, pitch := 1.0) -> void:
	if set_name == "horn" and _sets.has("horn_" + races[0]): set_name = "horn_" + races[0]
	if not _sets.has(set_name): return
	for p in _flat:
		if not p.playing:
			p.stream = _stream(_sets[set_name].pick_random()); p.volume_db = db; p.pitch_scale = pitch * randf_range(.95, 1.05); p.bus = "Effects"; p.play(); return

## `kind` is the unit kind, plus 100 for the enemy.
func say(pos: Vector3, kind: int, who: int, mood: String, db := 0.0) -> void:
	var u: String = FOLDER[races[kind / 100]] + UNIT[clampi(kind % 100, 0, 15)].substr(1)
	# One soldier in four is a woman; everyone keeps his own pitch.
	var list: Array = _voices.get("%s/%s/%s" % [u, "woman" if who % 4 == 0 else "man", mood], _voices.get("%s/man/%s" % [u, mood], []))
	if list.is_empty() and not u.begins_with("H"): list = _voices.get("H%s/man/%s" % [u.substr(1), mood], []) # not recorded yet
	if not list.is_empty(): _play(pos + Vector3(0, 1.6, 0), list.pick_random(), db, .94 + (who % 13) * .01, "Voices")

func _play(pos: Vector3, id: String, db: float, pitch: float, bus: String) -> void:
	if ear and pos.distance_to(ear.global_position) > 110: return
	for p in _free:
		if not p.playing:
			p.stream = _stream(id); p.position = pos; p.volume_db = db; p.pitch_scale = pitch; p.bus = bus; p.play(); return

## Friends and enemies are counts near the player.
func update(dt: float, friends: int, enemies: int, far_enemies: int, moving: bool) -> void:
	_held += dt; _since += dt
	var want := ("siege" if _by_castle() else "battle") if enemies > 0 else "march" if friends >= 6 and (moving or _state == "march") else "sneak" if far_enemies > 0 else "night" if night else "day"
	if want != _wish: _wish = want; _since = 0.0
	var fight := want in ["battle", "siege"]; var fought := _state in ["battle", "siege"]
	if _state == "" or want != _state and _held > (40.0 if fight and fought else HOLD) and (fight and not fought and _since > 1.0 or _since > CALM): music(want)
	elif _tracks[_on].stream and not _tracks[_on].stream.loop and _tracks[_on].get_playback_position() > _tracks[_on].stream.get_length() - FADE: music(_state) # another one of the same mood
	var fade := dt / (FADE * .5 if fought else FADE) # a fight comes in faster
	for i in 2: _part[i] = move_toward(_part[i], 1.0 if i == _on else 0.0, fade); _tracks[i].volume_db = linear_to_db(maxf(.7 * sin(_part[i] * PI / 2), .0005)) # equal power, no hole between two pieces

func _by_castle() -> bool:
	if not ear: return false
	for f: Dictionary in _forts:
		if Vector2(ear.global_position.x - f.centre.x, ear.global_position.z - f.centre.z).length() < f.half + 45.0: return true
	return false

func music(state: String) -> void:
	_state = state; _held = 0.0; _on = 1 - _on
	# Any of the mood's pieces, but never the one heard last.
	var list: Array = _music[state].filter(func(id: String) -> bool: return id != _heard.get(state, "") and id != _heard.get("", ""))
	_heard[state] = (list if list else _music[state]).pick_random(); _heard[""] = _heard[state]
	var s: AudioStreamOggVorbis = _stream(_heard[state]); s.loop = _music[state].size() == 1 # the pieces are seamless loops
	_tracks[_on].stream = s; _tracks[_on].play()

func words(dt: float, pos: Vector3, friends: int, enemies: int) -> void:
	_next_word -= dt
	if _next_word <= 0.0 and friends > 1:
		_next_word = randf_range(7, 14)
		var a := randf() * TAU
		say(pos + Vector3(cos(a), 0, sin(a)) * 3.0, [0, 1, 2, 4].pick_random(), randi() % 1000, "Greeting" if enemies == 0 else ["Order", "Rage", "Fear"].pick_random())
