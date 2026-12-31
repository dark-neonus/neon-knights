class_name Sounds extends Node3D
## Battle sound: nearest events first, voices by character and mood, music by what happens around the player.
const EFFECT := {"swing": "Blade swing", "steel": "Steel hit", "flesh": "Body hit", "block": "Shield hit", "bow": "Bow shot", "arrow": "Arrow hit", "step": "Step grass",
	"plate": "Step armour", "armour": "Armour hit", "fall": "Body fall", "draw": "Sword draw", "horn": "Battle horn", "flag": "Flag captured",
	"hoof": "Hoof", "neigh": "Ghost horse", "wave": "Shockwave", "blast": "Fire burst", "cast": "Fire throw", "bone": "Bone hit", "bark": "Bark hit", "horn_elf": "Elven horn", "horn_necropolis": "Horn of the dead"}
const UNIT := ["H-U01", "H-U02", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U01", "H-U01", "H-U05", "H-U05", "H-U09", "H-U01", "H-U01"]
const FADE := 4.0 # between moods and pieces
const HOLD := 20.0 # a mood lasts at least this long
const CALM := 6.0 # and a new one must have been wanted this long, except a fight
const RANK := {"day": 0, "night": 0, "sneak": 0, "march": 1, "battle": 2, "siege": 2, "triumph": 3, "danger": 3, "hero": 4} # what is hotter may come in sooner
const LIFT := {"battle": 1.0, "siege": 1.0, "danger": 1.5, "hero": 2.0, "triumph": 1.0} # decibels
const LEVEL := -14.0 # loudness the music is held near, before the player's setting
const DUCK := {"battle": -2.5, "siege": -2.5, "danger": -3.5, "hero": -3.5, "triumph": -3.0, "march": -1.5} # the other sounds under strong music
const OPEN := {"battle": -4, "siege": -2, "danger": 0, "hero": 0, "triumph": 0, "march": -2} # bars before the first strong one where a mood enters its piece; the others start at the beginning
const AGAIN := 120.0 # a mood that comes back within this time goes on where it was
var ear: Camera3D
var races := ["human", "human"] # own and enemy
const FOLDER := {"human": "H", "elf": "E", "necropolis": "N"}
var _sets := {}   # effect -> streams
var _voices := {} # "unit/sex/mood" -> streams
var _forts: Array = []
var _heard := {} # state -> piece heard last; "" for all together
var _music := {}  # state -> stream names
var _cache := {}
static var _plain := {} # effects and voices unpacked: an ogg takes 2 ms or more to start, this a few millionths of a second
var _unpacker := Thread.new()
var _quit := false
var _free: Array[AudioStreamPlayer3D] = []
var _flat: Array[AudioStreamPlayer] = []
var _tracks: Array[AudioStreamPlayer] = [AudioStreamPlayer.new(), AudioStreamPlayer.new()]
var _on := 0
var _part := [0.0, 0.0] # share of each of the two players in the fade
var _state := ""
var _held := HOLD
var hush := 0.0 # 0 to 1: his eyes are on a few enemies near, the noise further off is a little quieter
var stand := false # a last stand is on: the tensest music
var _wish := "" # the mood wanted now, and since when
var _since := 0.0
var night := false # the calm music of the night; a cycle of day and night may change it
var _next_word := 3.0
var _cues := {}  # piece -> [beat, first strong second, loudness, loudness every 2 s], see assets_src/audio/cues.py
var _left := {}  # mood -> [piece, position, when it was left]
var _clock := 0.0
var _hero := 0.0 # seconds the hero of the enemy still has his music
var _piece := ["", ""] # what each player holds
var _even := [0.0, 0.0] # decibels each of them is lifted
var _duck: Array[AudioEffectAmplify] = []
var _bus: Array = [] # [bus, effect] added for the battle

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
	_music = {"battle": [r + "-T11", r + "-T01"] + (["H-T08"] if r == "H" else []), "siege": [r + "-T12"], "sneak": [r + "-T16"], "march": [r + "-T13"], "day": [r + "-T14", r + "-T10"], "night": [r + "-T15"],
		"danger": [r + "-T12", r + "-T11"], "triumph": [r + "-T13", r + "-T10"], "hero": [FOLDER[races[1]] + "-T12", FOLDER[races[1]] + "-T11"]}
	var cues: JSON = load("res://assets/shared/cues.json"); if cues: _cues = cues.data
	_mix()
	night = get_parent().get("options") is Dictionary and WeatherPresets.night_at(get_parent().options.get("hour", 12.0) if get_parent().options.get("hour", -1.0) >= 0.0 else WeatherPresets.default_hour(get_parent().options.get("weather", "W01"))) > .5 # dusk and night
	for list: Array in _music.values(): list.assign(list.filter(func(id: String) -> bool: return ResourceLoader.exists(Assets.sound(id))))
	var sim: BattleSim = get_parent().get("sim")
	if sim: _forts = sim.castles()
	for d: Dictionary in [_sets, _voices, _music]: # reading a file during the fight would hold up a frame
		for list: Array in d.values():
			for id: String in list: _stream(id)
	var todo: Array = []
	for d: Dictionary in [_sets, _voices]:
		for list: Array in d.values():
			for id: String in list:
				if _cache[id] is AudioStreamOggVorbis: todo.append([id, _cache[id]])
	_unpacker.start(_unpack.bind(todo, int(AudioServer.get_mix_rate())), Thread.PRIORITY_LOW) # until then the ogg is played
	for i in 44:
		var p := AudioStreamPlayer3D.new(); p.max_distance = 130; p.unit_size = 7; p.max_db = 2
		p.attenuation_filter_cutoff_hz = 9000; p.attenuation_filter_db = -14
		add_child(p); _free.append(p)
	for i in 6:
		var p := AudioStreamPlayer.new(); add_child(p); _flat.append(p)
	for t in _tracks: t.bus = "Music"; t.volume_db = -60; add_child(t)

## Crowds of blows are held down and make room for the music.
func _mix() -> void:
	var crowd := AudioEffectCompressor.new(); crowd.threshold = -6; crowd.ratio = 2; crowd.attack_us = 3000; crowd.release_ms = 180
	for i in 2: _duck.append(AudioEffectAmplify.new())
	_bus = [["Effects", crowd], ["Effects", _duck[0]], ["Voices", _duck[1]]]
	for b: Array in _bus: AudioServer.add_bus_effect(AudioServer.get_bus_index(b[0]), b[1])

## On its own thread: some seconds of work for all of them.
func _unpack(todo: Array, rate: int) -> void:
	for e: Array in todo:
		if _quit: return
		var from: AudioStream = e[1]; var playback := from.instantiate_playback(); playback.start()
		var to := AudioStreamWAV.new(); to.format = AudioStreamWAV.FORMAT_16_BITS; to.mix_rate = rate
		var frames := playback.mix_audio(1.0, int(from.get_length() * rate))
		var bytes := PackedByteArray(); bytes.resize(frames.size() * 2)
		for i in frames.size(): bytes.encode_s16(i * 2, int(clampf(frames[i].x + frames[i].y, -2.0, 2.0) * 16383.0))
		to.data = bytes
		_take.call_deferred(e[0], to)

func _take(id: String, stream: AudioStream) -> void:
	_plain[id] = stream; _cache[id] = stream

func _exit_tree() -> void:
	_quit = true
	if _unpacker.is_started(): _unpacker.wait_to_finish()
	for b: Array in _bus:
		var n := AudioServer.get_bus_index(b[0])
		for i in range(AudioServer.get_bus_effect_count(n) - 1, -1, -1): if AudioServer.get_bus_effect(n, i) == b[1]: AudioServer.remove_bus_effect(n, i)
	_bus.clear()

func _put(d: Dictionary, k: String, id: String) -> void:
	if not d.has(k): d[k] = []
	d[k].append(id)

func _stream(id: String) -> AudioStream:
	if not _cache.has(id): _cache[id] = _plain[id] if _plain.has(id) else load(Assets.sound(id))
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
	var u: String = FOLDER[races[kind / 100]] + UNIT[clampi(kind % 100, 0, 20)].substr(1)
	# One soldier in four is a woman; everyone keeps his own pitch.
	var list: Array = _voices.get("%s/%s/%s" % [u, "woman" if who % 4 == 0 else "man", mood], _voices.get("%s/man/%s" % [u, mood], []))
	if list.is_empty() and not u.begins_with("H"): list = _voices.get("H%s/man/%s" % [u.substr(1), mood], []) # not recorded yet
	if not list.is_empty(): _play(pos + Vector3(0, 1.6, 0), list.pick_random(), db, .94 + (who % 13) * .01, "Voices")

func _play(pos: Vector3, id: String, db: float, pitch: float, bus: String) -> void:
	if ear and pos.distance_to(ear.global_position) > 110: return
	if ear and pos.distance_to(ear.global_position) > 14.0: db -= 3.0 * hush
	for p in _free:
		if not p.playing:
			p.stream = _stream(id); p.position = pos; p.volume_db = db; p.pitch_scale = pitch; p.bus = bus; p.play(); return

## The hero of the enemy comes: his people's heavy music for a while.
func hero(seconds := 45.0) -> void: _hero = seconds

## Friends and enemies are counts near the player. `health`: his share of health. `won`: how near the victory is, 0 to 1.
func update(dt: float, friends: int, enemies: int, far_enemies: int, moving: bool, health := 1.0, won := 0.0) -> void:
	_held += dt; _since += dt; _clock += dt; _hero -= dt
	var want := ("siege" if _by_castle() else "battle") if enemies > 0 else "march" if friends >= 6 and (moving or _state == "march") else "sneak" if far_enemies > 0 else "night" if night else "day"
	if enemies > 0 and (health < .35 or enemies > friends * 3 + 5): want = "danger"
	elif won > .88 and RANK[want] < 3: want = "triumph"
	if stand: want = "danger"
	if _hero > 0.0: want = "hero"
	if want != _wish: _wish = want; _since = 0.0
	var fight: bool = RANK[want] >= 2; var fought: bool = RANK.get(_state, 0) >= 2; var hotter: bool = RANK[want] > RANK.get(_state, -1)
	var t := _tracks[_on]
	if _state == "": music(want)
	elif want != _state and (hotter and (fight and _held > (4.0 if not fought else 15.0) and _since > .6 or _held > HOLD and _since > 3.0) or _held > (30.0 if fought else HOLD) and _since > CALM):
		if _on_beat(dt, 1 if fight else 4): music(want)
	elif not t.playing or t.stream and not t.stream.loop and t.get_playback_position() > t.stream.get_length() - FADE: _left.erase(_state); music(_state) # another one of the same mood
	var fade := dt / (FADE * .4 if fight else FADE) # a fight comes in faster
	for i in 2: _even[i] = move_toward(_even[i], _lack(i), dt * 3.0); _part[i] = move_toward(_part[i], 1.0 if i == _on else 0.0, fade); _tracks[i].volume_db = linear_to_db(maxf(sin(_part[i] * PI / 2), .0005)) + _even[i] # equal power, no hole between two pieces
	var low: float = DUCK.get(_state, 0.0) * clampf(Settings.music * 2.0, 0.0, 1.0)
	for d in _duck: d.volume_db = move_toward(d.volume_db, low, dt * 2.0)

## Decibels a player needs now. The pieces open 5 to 7 dB under their mean and were lost in the noise of battle; their quiet places are lifted most of the way.
func _lack(i: int) -> float:
	var cue: Array = _cues.get(_piece[i], []); var lift: float = LIFT.get(_state, 0.0) if i == _on else 0.0
	return lift + clampf((LEVEL - float(cue[3][clampi(int(_tracks[i].get_playback_position() / 2.0 + .5), 0, cue[3].size() - 1)])) * .8, -1.0, 7.0) if cue else lift

## The piece that plays reaches the end of a beat or bar in this picture.
func _on_beat(dt: float, beats: int) -> bool:
	var beat: float = _cues.get(_heard.get("", ""), [0.0])[0] * beats; var t := _tracks[_on]
	return beat <= 0.0 or not t.playing or fmod(t.get_playback_position() + dt, beat) < fmod(t.get_playback_position(), beat)

func _by_castle() -> bool:
	if not ear: return false
	for f: Dictionary in _forts:
		if Vector2(ear.global_position.x - f.centre.x, ear.global_position.z - f.centre.z).length() < f.half + 45.0: return true
	return false

func music(state: String) -> void:
	if _state: _left[_state] = [_heard[_state], _tracks[_on].get_playback_position(), _clock]
	_state = state; _held = 0.0; _on = 1 - _on
	var from := 0.0; var back: Array = _left.get(state, [])
	if back and _clock - back[2] < AGAIN and _stream(back[0]).get_length() - back[1] > 25.0: # goes on where it was, from the start of a bar
		_heard[state] = back[0]; var bar: float = _cues.get(back[0], [0.0])[0] * 4.0; from = floorf(back[1] / bar) * bar if bar > 0.0 else back[1]
	else:
		# Any of the mood's pieces, but never the one heard last.
		var list: Array = _music[state].filter(func(id: String) -> bool: return id != _heard.get(state, "") and id != _heard.get("", ""))
		_heard[state] = (list if list else _music[state]).pick_random()
		var cue: Array = _cues.get(_heard[state], [0.0, 0.0])
		if OPEN.has(state): from = maxf(cue[1] + OPEN[state] * cue[0] * 4.0, 0.0)
	_heard[""] = _heard[state]
	var s: AudioStreamOggVorbis = _stream(_heard[state]); s.loop = _music[state].size() == 1 # the pieces are seamless loops
	_tracks[_on].stream = s; _tracks[_on].play(from); _piece[_on] = _heard[state]; _even[_on] = _lack(_on)

func words(dt: float, pos: Vector3, friends: int, enemies: int) -> void:
	_next_word -= dt
	if _next_word <= 0.0 and friends > 1:
		_next_word = randf_range(7, 14)
		var a := randf() * TAU
		say(pos + Vector3(cos(a), 0, sin(a)) * 3.0, [0, 1, 2, 4].pick_random(), randi() % 1000, "Greeting" if enemies == 0 else ["Order", "Rage", "Fear"].pick_random())
