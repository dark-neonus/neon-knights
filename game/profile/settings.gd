class_name Settings
## Player settings, shared by every scene. Read the static values directly; call apply() after changing them.

const BUSES := {"Master": "master", "Music": "music", "Effects": "effects", "Voices": "voices"}
const KEYS := ["sensitivity", "fov", "master", "music", "effects", "voices", "quality", "fullscreen", "old_weather", "difficulty", "map", "marks", "cheats", "blood", "fps", "frames", "shake", "run_toggle", "updates", "focus", "map_foes", "map_own", "map_hero", "map_fog", "map_small", "metres", "record", "autosave"]
const LIMITS := {"sensitivity": [.1, 3.], "fov": [60., 110.], "master": [0., 1.], "music": [0., 1.],
	"effects": [0., 1.], "voices": [0., 1.], "quality": [0, 2], "difficulty": [1, 5], "map": [1, 2], "frames": [0, 2], "shake": [0., 1.], "autosave": [0, 600]}

static var path := "user://settings.cfg"
static var sensitivity := 1.   # multiplier
static var fov := 80.          # degrees
static var shake := .7         # "Impact": shake, push and stop at blows, 0..1
static var focus := true       # the picture leans towards the enemies looked at
static var run_toggle := true  # Shift switches running on and off; false: held
static var master := .8        # volumes: 0..1
static var music := .6
static var effects := .8
static var voices := .8
static var quality := 1        # 0 low, 1 medium, 2 high
static var difficulty := 3     # 1 to 5, how good the enemy is
static var fullscreen := false
static var marks := true       # signs above the soldiers
static var cheats := false     # free skills, no harm, no waiting
static var blood := true
static var frames := 0         # most pictures a second in battle: 0 as many as the screen shows, 1 sixty, 2 no limit
static var fps := false        # frames per second in the corner, F3
static var map := 1            # 1 small, 2 large; M changes between them
static var updates := true    # look for a newer version at the start
static var old_weather := false # the weather look before the redesign
static var map_foes := true     # enemy soldiers on the map (flags, sites and the player always show)
static var map_own := true      # our soldiers and the outlines of their groups on the map
static var map_fog := true      # the map shows enemies only where our side sees
static var metres := true      # the speed dial in m/s, else km/h
static var map_small := true    # the small map in the corner; without it M shows the large one or none
static var map_hero := true     # the enemy's hero on the map
static var record := false      # keep a record of every battle on this computer, see battle/footprint.gd
static var autosave := 180     # seconds between two battles saved by themselves, 30 to 600; 0 never


static func load() -> void:
	var file := ConfigFile.new()
	if file.load(path) == OK:
		for key: String in KEYS:
			if not file.has_section_key("settings", key): continue
			var value: Variant = file.get_value("settings", key)
			if key in ["fullscreen", "old_weather", "marks", "cheats", "blood", "fps", "run_toggle", "updates", "focus", "map_foes", "map_own", "map_hero", "map_fog", "map_small", "metres", "record"]: write(key, value == true)
			elif value is float or value is int: write(key, value)
		if not file.has_section_key("settings", "map_hero"): map_hero = map_foes # he went with the other enemies before
	apply()


static func save() -> void:
	var file := ConfigFile.new()
	for key: String in KEYS: file.set_value("settings", key, read(key))
	var err := file.save(path)
	if err != OK: push_warning("Settings not saved: " + error_string(err))


static func apply() -> void:
	for bus: String in BUSES:
		var i := AudioServer.get_bus_index(bus)
		if i < 0:
			i = AudioServer.bus_count
			AudioServer.add_bus(i)
			AudioServer.set_bus_name(i, bus)
			AudioServer.set_bus_send(i, "Master")
		var volume: float = read(BUSES[bus])
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(volume, .0001)))
		AudioServer.set_bus_mute(i, volume <= 0.)
	var full := DisplayServer.window_get_mode() in [DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN]
	if full != fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)


static func read(key: String) -> Variant:
	match key:
		"sensitivity": return sensitivity
		"fov": return fov
		"shake": return shake
		"focus": return focus
		"run_toggle": return run_toggle
		"master": return master
		"music": return music
		"effects": return effects
		"voices": return voices
		"quality": return quality
		"difficulty": return difficulty
		"fullscreen": return fullscreen
		"old_weather": return old_weather
		"map": return map
		"marks": return marks
		"cheats": return cheats
		"blood": return blood
		"fps": return fps
		"frames": return frames
		"updates": return updates
		"map_foes": return map_foes
		"map_own": return map_own
		"map_hero": return map_hero
		"map_fog": return map_fog
		"map_small": return map_small
		"metres": return metres
		"record": return record
		"autosave": return autosave
	return null


static func write(key: String, value: Variant) -> void:
	if LIMITS.has(key): value = clampf(value, LIMITS[key][0], LIMITS[key][1])
	match key:
		"sensitivity": sensitivity = value
		"fov": fov = value
		"shake": shake = value
		"focus": focus = value
		"run_toggle": run_toggle = value
		"master": master = value
		"music": music = value
		"effects": effects = value
		"voices": voices = value
		"quality": quality = int(value)
		"difficulty": difficulty = int(value)
		"fullscreen": fullscreen = value
		"old_weather": old_weather = value
		"map": map = int(value)
		"marks": marks = value
		"cheats": cheats = value
		"blood": blood = value
		"fps": fps = value
		"frames": frames = int(value)
		"updates": updates = value
		"map_foes": map_foes = value
		"map_own": map_own = value
		"map_hero": map_hero = value
		"map_fog": map_fog = value
		"map_small": map_small = value
		"metres": metres = value
		"record": record = value
		"autosave": autosave = int(snappedf(value, 30.))
