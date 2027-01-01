extends "veil.gd"
## Title page, battle setup and settings. The whole page takes the skin of the player's race.

signal start(options: Dictionary)
signal load_file(file: String)

const Preview := preload("res://ui/pages/preview.gd")
const Muster := preload("res://ui/pages/setup/muster.gd")
const Tick := preload("res://ui/pages/setup/tick.gd")
const Armies := preload("res://ui/pages/setup/armies.gd")
const Command := preload("res://ui/pages/setup/command.gd")
const Commanders := preload("res://ui/pages/setup/commanders.gd")
const Gallery := preload("res://ui/pages/gallery.gd")
const UpdateSheet := preload("res://ui/pages/update.gd")
const Link := preload("res://ui/kit/link.gd")
const AUTHOR_URL := "https://github.com/dark-neonus"
const GAME_URL := "https://github.com/dark-neonus/neon-knights"
# Everything that is built; all else is shown locked.
const AVAILABLE := ["U19", "human", "elf", "necropolis", "L01", "L02", "L03", "L03D", "L04", "L05", "L05D", "L06", "L06D", "L07", "L08", "L09", "L10", "W01", "W02", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13", "W14", "W15", "W16", "W17", "W18", "W19", "W20", "W21", "M01", "M02", "M03", "M04", "M05", "M06", "U01", "U02", "U03", "U04", "U05", "U06", "U07", "U08", "U09", "U10", "U11", "U12", "U14", "U15", "U16", "U17"]
const RACES := [["human", "Human"], ["elf", "Elf"], ["necropolis", "Necropolis"]]
const MAPS := [["L01", "Green Valley"], ["L02", "Twin Hills Island"], ["L07", "The Narrows"], ["L08", "Drowned Marsh"], ["L09", "Great Steppe"], ["L10", "Old Forest"],
	["L03", "Canyon Castle"], ["L05", "Mountain Fortress"], ["L06", "Lake Castle"], ["L03D", "Canyon Castle"], ["L05D", "Mountain Fortress"], ["L06D", "Lake Castle"], ["L04", "Two Kingdoms"]]
## Who does well on each land.
const LAND_ABOUT := {"L01": "A fair valley: every kind of soldier finds work here.", "L02": "Who holds the hill tops with archers wins the island.",
	"L03": "Engines and ladders decide before the long walls.", "L04": "Two great castles: every arm of an army is needed.", "L05": "Archers, climbers and flyers do well; riders have no room.",
	"L06": "Archers and flyers do well; wading men are easy targets.", "L07": "Shield walls and mages decide; riders cannot get around.", "L08": "Light foot, archers and flyers do well; the heavy are slow.",
	"L09": "Riders and giants rule; archers have no cover.",
	"L10": "Thick woods: bows fail and sight is short. Lie in wait, or meet in the clearings."}
const WEATHERS := WeatherPresets.LIST
const MODES := [["M01", "Conquest"], ["M02", "Annihilation"], ["M03", "Blitz"], ["M04", "Castle Defence"], ["M05", "Castle Assault"], ["M06", "Grand War"]]
const PLACE := {"M04": ["L03D", "L05D", "L06D"], "M05": ["L03", "L05", "L06"], "M06": ["L04", "L09"]} # the lands of these kinds of battle, the others are fought on the open ones
const CASTLES := ["L03", "L03D", "L04", "L05", "L05D", "L06", "L06D"]
const KIND := {"M01": "Take the flags and hold them: the first side to the winning score wins.", "M02": "No points: the last army standing wins.", "M03": "Five minutes. Most fallen enemies wins.", "M04": "Hold your keep until the attackers have no lives left.",
	"M05": "Take the enemy's keep, or their last life.", "M06": "Two castles. Take theirs before they take yours."}
const UNITS := {
	"human": ["Swordsman", "Legionary", "Archer", "Crossbowman", "Knight", "Heavy Knight", "Paladin", "Horseman", "Fire Mage", "Ice Mage", "War Elephant", "King", "Captain", "Angel Knight", "Peasant", "Peasant Woman", "", "Pikeman", "Priest"],
	"elf": ["Blade Dancer", "Thorn Guard", "Elven Archer", "Ranger", "Bark Knight", "Dendroid", "Great Bear", "Unicorn Knight", "Sun Druid", "Dryad", "Gigantic Bear", "Elf Queen", "Warden", "Eagle Rider", "Elf", "Elf Woman", "", "Glaive Guard", "Beast Druid"],
	"necropolis": ["Skeleton", "Bone Spearman", "Skeleton Archer", "Bone Crossbowman", "Grave Knight", "Dread Guard", "Abomination", "Black Knight", "Lich", "Ghost", "Black Widow", "Dracula", "Captain of the Dead", "Vampire", "Poor Skeleton", "Ghost of the Town", "", "Bone Pikeman", "Necromancer"],
}
const ABOUT := UnitData.ABOUT
const MIST := {"human": Color(.86, .66, .46), "elf": Color(.6, .74, .55), "necropolis": Color(.16, .3, .24)}
const EMBER := {"human": Color(1, .55, .2), "elf": Color(.95, .9, .4), "necropolis": Color(.25, 1, .55)}

var options := {"map": "L01", "weather": "W01", "mode": "M01", "limit": 500, "lives": 1000, "might": 100, "race": "human", "enemy_race": "necropolis", "unit": "U01", "seed": 1, "commander": Commanders.FIRST, "enemy_commander": Commanders.FIRST}
var page := "title"
var preview: Preview
var tune := preload("res://ui/pages/tune.gd").new()
var keep := ""        # what was chosen last gets the focus again after a rebuild
var muster: Muster


func _start() -> void:
	options.seed = randi_range(1, 9999)
	Skills.load()
	muster = Muster.new()
	muster.load(options, {"race": RACES.map(_first), "enemy_race": RACES.map(_first), "map": MAPS.map(_first), "weather": WEATHERS.map(_first),
		"mode": MODES.map(_first), "limit": range(100, 1001, 50), "lives": range(100, 5001, 100), "might": range(50, 301, 10), "unit": UnitData.PLAYABLE.keys(), "commander": Commanders.ALL.keys(), "enemy_commander": Commanders.ALL.keys()})
	_fit_map()
	add_child(tune)
	_open("title")


## The lands on which this kind of battle can be fought.
static func maps_of(mode: String) -> Array:
	return MAPS.filter(func(m: Array) -> bool: return m[0] in PLACE[mode] if PLACE.has(mode) else not m[0] in CASTLES)


## The kind of battle is chosen first: a land that does not fit it gives way to the first that does.
func _fit_map() -> void:
	var fitting := maps_of(options.mode).map(_first)
	if not options.map in fitting: options.map = fitting[0]


static func _first(entry: Array) -> String: return entry[0]


func _to_battle() -> void:
	_remember()
	muster.put_into(options)
	start.emit(options.duplicate(true))


func _remember() -> void:
	var choice := {}
	for key: String in ["race", "enemy_race", "map", "weather", "mode", "limit", "lives", "might", "unit", "commander", "enemy_commander"]: choice[key] = options[key]
	muster.save(choice)


func _open(new_page: String) -> void:
	if page in ["setup", "armies", "command"]: _remember()
	page = new_page
	_set_race(options.race)
	tune.theme(race, "T10") # the town of the chosen people
	if preview and preview.get_parent(): preview.get_parent().remove_child(preview) # outlives the page around it
	_clear(false)
	var back := TextureRect.new()
	back.texture = Kit.pic(race, "key")
	back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	back.material = Kit.shader("key", {"mist": MIST[race], "ember": EMBER[race], "shade": .0 if page == "title" else .5})
	add_child(back)
	move_child(back, 0)
	back.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	match page:
		"title": _title_page()
		"setup": _setup_page()
		"armies": _armies_page()
		"command": _command_page()
		"gallery": _gallery_page()
		"saves": _saves(_open.bind("title"), func(file: String) -> void: load_file.emit(file))
		"skills": _skills(_open.bind("title"))
		"controls": _controls(_open.bind("title"))
		"guide": _guide(_open.bind("title"))
		"settings": _settings(Vector2(510, 50), _open.bind("title"))


func _picture(piece: String, r: Rect2) -> void:
	var t := TextureRect.new()
	t.texture = Kit.pic(race, piece)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = MOUSE_FILTER_IGNORE
	_put(t, r.position)
	t.size = r.size


## The gate behind the name of the game burns in the colour of the chosen people.
func _gate(r: Rect2) -> void:
	var view := SubViewport.new(); view.own_world_3d = true; view.transparent_bg = true; view.size = Vector2i(r.size * 2.0); view.msaa_3d = Viewport.MSAA_4X
	var gate := StoneGate.new(); view.add_child(gate); gate.raise(Callable(), 14.0, StoneGate.EMBER[race]); gate.want = .85; gate.rotation.y = -.42
	var cam := Camera3D.new(); cam.fov = 30; view.add_child(cam); cam.position = Vector3(0, 3.0, 34); cam.rotation.x = .07
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-.7, .9, 0); sun.light_energy = .8; sun.light_color = MIST[race].lightened(.3); view.add_child(sun)
	var air := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0, 0, 0, 0); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = MIST[race]; e.ambient_light_energy = .5; air.environment = e; view.add_child(air)
	var t := TextureRect.new(); t.mouse_filter = MOUSE_FILTER_IGNORE; t.add_child(view); t.texture = view.get_texture()
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	var fade := ShaderMaterial.new(); fade.shader = Shader.new() # it stands in the grass, in the mist of the distance
	fade.shader.code = "shader_type canvas_item; void fragment() { COLOR.a *= .9 * (1.0 - smoothstep(.74, .83, UV.y)); }"; t.material = fade
	_put(t, r.position); t.size = r.size


func _title_page() -> void:
	_gate(Rect2(722, 482, 322, 294))
	_picture("title", Rect2(60, 60, 860, 251))
	var y := 330.
	var first: Button
	var last := Saves.newest()
	var list: Array = [["Battle", _open.bind("setup")], ["How to play", _open.bind("guide")], ["Hero's skills", _open.bind("skills")], ["Gallery", _open.bind("gallery")], ["Settings", _open.bind("settings")], ["Controls", _open.bind("controls")], ["Quit", func() -> void: get_tree().quit()]]
	if last: # goes on where the player stopped
		list.insert(1, ["Load a battle", _open.bind("saves")])
		list.push_front(["Continue", func() -> void: load_file.emit(last)])
	var high := minf(104., 620. / list.size() - 4.) # the last one keeps clear of the lower edge
	for e: Array in list:
		var b := _button("sign", e[0], Rect2(260, y, 460, high), e[1], mini(34, int(high * .36)))
		if not first: first = b
		y += high + 4.
	_focus(first)
	_links()
	var version := Kit.label("Version %s" % ProjectSettings.get_setting("application/config/version"), 22, Kit.skin(race).light, Kit.bold)
	version.add_theme_constant_override("outline_size", 6)
	version.add_theme_color_override("font_outline_color", Kit.INK)
	version.size = Vector2(400, 30)
	version.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_put(version, Vector2(1490, 1034))
	var offer := func() -> void:
		if page != "title" or Updater.state == "quiet" or stage.has_node("Offer"): return
		_button("sign", "Version %s is ready" % Updater.version, Rect2(1390, 800, 500, 120), UpdateSheet.open.bind(self), 30).name = "Offer"
	if _offer and Updater.changed.is_connected(_offer): Updater.changed.disconnect(_offer) # one for each page
	_offer = offer
	Updater.changed.connect(offer)
	offer.call()


## The author's logo and the game's page, in the lower right corner above the version.
func _links() -> void:
	_put(Link.make(race, AUTHOR_URL, true, Vector2(68, 68), "The author"), Vector2(1810, 924)).name = "Author"
	var name_of := Kit.label("dark-neonus", 19, Kit.skin(race).light, Kit.bold)
	name_of.add_theme_constant_override("outline_size", 6)
	name_of.add_theme_color_override("font_outline_color", Kit.INK)
	name_of.size = Vector2(120, 26)
	name_of.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_put(name_of, Vector2(1784, 998))
	_put(Link.make(race, GAME_URL, false, Vector2(134, 56), "The game on GitHub"), Vector2(1654, 930)).name = "Source"


## A row of choices of which one is taken.
func _choice(key: String, list: Array, place: Callable, style: String, font_size: int, on: Control, pic: Callable, rebuild := false) -> void:
	var group := ButtonGroup.new()
	for i in list.size():
		var id: String = list[i][0]
		var b := _button(style, list[i][1], place.call(i), func() -> void:
			options[key] = id
			keep = key
			if key == "mode": _fit_map()
			_show_preview()
			if rebuild: _open.call_deferred("setup"), font_size, on, pic.call(id) if pic.is_valid() else null)
		b.toggle_mode = true
		b.button_group = group
		b.locked = not (id in AVAILABLE or UnitData.PLAYABLE.has(id))
		b.button_pressed = options[key] == id
		if keep == key and options[key] == id: _focus(b)


func _slider(key: String, caption: String, y: float, low: float, high: float, step: float, on: Control, show_value: Callable) -> void:
	on.write(caption, Vector2(70, y + 4), 26, Kit.bold)
	var s := _rail(Rect2(290, y, 440, 44), low, high, step, options[key], on)
	var l: Label = on.write(show_value.call(options[key]), Vector2(750, y + 4), 26, Kit.bold)
	s.value_changed.connect(func(v: float) -> void:
		options[key] = int(v)
		for c: Callable in refresh: c.call())
	refresh.push_back(func() -> void: l.text = show_value.call(options[key]))


var refresh: Array[Callable] = []
var _offer: Callable # shows the newer version on the title page


## The hour the battle begins, in half hours, and whether it goes on; beside the word "Weather".
func _time_row(sheet: Control) -> void:
	if muster.hour < 0.0: muster.hour = WeatherPresets.default_hour(options.weather)
	var s := _rail(Rect2(206, 636, 330, 40), 0.0, 23.5, .5, muster.hour, sheet)
	var l: Label = sheet.write(WeatherPresets.clock(muster.hour), Vector2(554, 642), 24, Kit.bold)
	s.value_changed.connect(func(v: float) -> void: muster.hour = v; l.text = WeatherPresets.clock(v); _show_preview())
	var passes: Button = Tick.make(race, "Time passes", muster.day_cycle, 230)
	_put(passes, Vector2(760, 634), sheet)
	passes.toggled.connect(func(on: bool) -> void: muster.day_cycle = on)


## Special nights, one at a time; in the free places after the weathers.
func _sky_ticks(sheet: Control) -> void:
	var ticks: Array[Button] = []
	for n: Array in [["blood", "Blood moon", 66], ["aurora", "Northern lights", 326]]:
		var t: Button = Tick.make(race, n[1], muster.sky == n[0], 250)
		t.tooltip_text = "Shows at night"
		_put(t, Vector2(n[2], 759), sheet)
		ticks.push_back(t)
		t.toggled.connect(func(on: bool) -> void:
			if on:
				muster.sky = n[0]
				for other: Button in ticks:
					if other != t: other.button_pressed = false
			elif muster.sky == n[0]: muster.sky = ""
			_show_preview())


func _show_preview() -> void:
	options.hour = muster.hour
	options.sky = muster.sky
	preview.display(options)


func _setup_page() -> void:
	refresh.clear()
	var sheet := _board(Rect2(30, 30, 1020, 1020)) # read from the top: kind of battle, land, weather, armies
	sheet.write("Kind of battle", Vector2(70, 34), 27, Kit.title)
	_choice("mode", MODES, func(i: int) -> Rect2: return Rect2(66 + (i % 3) * 296, 70 + (i / 3) * 52, 290, 48), "token", 22, sheet, Callable(), true)
	sheet.write(KIND[options.mode], Vector2(70, 176), 22, Kit.bold)
	sheet.write("Battlefield", Vector2(70, 208), 27, Kit.title)
	var maps := maps_of(options.mode)
	_choice("map", maps, func(i: int) -> Rect2: return Rect2(66 + i * 178, 244, 172, 48), "token", 18, sheet, Callable(), true)
	if not preview: preview = Preview.new(Vector2(884, 336))
	_put(preview, Vector2(66, 298), sheet)
	if muster.hour < 0.0: muster.hour = WeatherPresets.default_hour(options.weather)
	_show_preview()
	var told: Label = sheet.write(LAND_ABOUT[options.map.trim_suffix("D")], Vector2(88, 314), 20, Kit.bold) # over the picture, dark at night
	told.add_theme_color_override("font_outline_color", Color(.93, .88, .76))
	told.add_theme_constant_override("outline_size", 7)
	var land := _button("token", "Land %d" % options.seed, Rect2(758, 308, 180, 44), Callable(), 21, sheet)
	land.tooltip_text = "Every number is another valley. Press for a new one."
	land.pressed.connect(func() -> void:
		options.seed = randi_range(1, 9999)
		land.caption = "Land %d" % options.seed
		land.queue_redraw())
	sheet.write("Weather", Vector2(70, 642), 27, Kit.title)
	_choice("weather", WEATHERS, func(i: int) -> Rect2: return Rect2(66 + (i % 7) * 128, 682 + (i / 7) * 38, 124, 35), "token", 15, sheet, Callable())
	_time_row(sheet)
	_sky_ticks(sheet)
	sheet.write("Armies", Vector2(70, 808), 27, Kit.title)
	_button("token", ("Mix of soldiers" if options.mode in ["M04", "M05"] else "%d against %d" % [muster.total(0), muster.total(1)]), Rect2(290, 804, 330, 46), _open.bind("armies"), 24, sheet).tooltip_text = "Choose the soldiers of both sides"
	_button("token", "%s against %s" % [Commanders.ALL[options.commander].short, Commanders.ALL[options.enemy_commander].short], Rect2(630, 804, 330, 46), _open.bind("command"), 24, sheet).tooltip_text = "Choose who leads both sides"
	if muster.heroes[1]: _slider("might", "Enemy hero", 854, 50, 300, 10, sheet, func(v: float) -> String: return "%d%% strong" % v)
	if options.mode == "M01": _slider("limit", "Score to win", 904, 100, 1000, 50, sheet, func(v: float) -> String: return "%d points" % v)
	elif options.mode in ["M04", "M05"]:
		_slider("lives", "Lives", 900, 100, 5000, 100, sheet, func(v: float) -> String: return "%d" % v)
		var l: Label = sheet.write("", Vector2(70, 950), 24, Kit.body)
		refresh.push_back(func() -> void:
			var ours: int = options.lives if options.mode == "M04" else options.lives * 2
			l.text = "Up to %d men a side fight at once. The fallen return: we have %d lives, they %d." % [options.lives / 2, ours, options.lives * 3 - ours])
		refresh[-1].call()

	var crest := func(id: String) -> Texture2D: return Kit.pic(id, "crest")
	_head("Our people", Vector2(1080, 62))
	_choice("race", RACES, func(i: int) -> Rect2: return Rect2(1092 + i * 126, 80, 96, 137), "cloth", 19, null, crest, true)
	_head("The enemy", Vector2(1500, 62))
	_choice("enemy_race", RACES, func(i: int) -> Rect2: return Rect2(1512 + i * 126, 80, 96, 137), "cloth", 19, null, crest)
	_head("You fight as", Vector2(1080, 272))
	if options.unit == "U12" and not muster.heroes[0]: options.unit = "U01"
	var places := UnitGroups.lay(UnitGroups.of(range(19).filter(func(k: int) -> bool: return k != 12 and k != 16)), 836., 14., 116., 3) # the captain is not for the player
	for h: Array in places.heads:
		_panel(Rect2(1070 + h[1], 298 + h[2] * 160, h[3], 150), h[0], 22)
	var units: Array = places.kinds.map(func(k: int) -> Array: return [UnitGroups.id(k), UNITS[race][k]])
	_choice("unit", units, func(i: int) -> Rect2: return Rect2(1070 + places.at[i].x, 312 + places.at[i].y * 160, places.wide - 4, 134), "portrait", 17, null, func(id: String) -> Texture2D: return Kit.pic(race, "unit_" + id) if id in AVAILABLE or UnitData.PLAYABLE.has(id) else null, true)
	if not muster.heroes[0]:
		for b: Node in stage.get_children():
			if b is Plaque and b.style == "portrait" and b.caption == UNITS[race][11]:
				b.locked = true
				b.tooltip_text = "Our hero is switched off, see the armies"
	var about := Control.new()
	about.draw.connect(func() -> void:
		about.draw_texture_rect(Kit.BRUSH, Rect2(-20, 0, 880, 116), false, Color(.03, .022, .02, .9))
		Kit.carved(about, Kit.title, Vector2(24, 44), UNITS[race][UnitGroups.kind_of(options.unit)], 32, Kit.skin(race).light)
		about.draw_multiline_string(Kit.body, Vector2(24, 76), ABOUT[options.unit], Kit.LEFT, 790, 23, 2, Kit.skin(race).light))
	_put(about, Vector2(1080, 778))
	_button("sign", "Back", Rect2(1080, 912, 320, 107), _open.bind("title"), 32)
	var go := _button("sign", "To battle", Rect2(1420, 872, 470, 157), _to_battle, 44)
	go.disabled = muster.total(0) == 0 or muster.total(1) == 0
	if keep == "": _focus(go)


func _armies_page() -> void:
	var a := Armies.new()
	a.muster = muster
	a.race = race
	a.races = [options.race, options.enemy_race]
	a.back.connect(func() -> void: _open.call_deferred("setup"))
	a.go.connect(_to_battle)
	_put(a, Vector2.ZERO)
	_focus(a.go_button)


func _command_page() -> void:
	var c := Command.new()
	c.race = race
	c.races = [options.race, options.enemy_race]
	c.chosen = [options.commander, options.enemy_commander] as Array[String]
	c.ready_to_go = muster.total(0) > 0 and muster.total(1) > 0
	var take := func() -> void: options.commander = c.chosen[0]; options.enemy_commander = c.chosen[1]
	c.back.connect(func() -> void: take.call(); _open.call_deferred("setup"))
	c.go.connect(func() -> void: take.call(); _to_battle())
	c.tree_exiting.connect(take)
	_put(c, Vector2.ZERO)
	_focus(c.go_button)


func _gallery_page() -> void:
	var g := Gallery.new()
	g.race = race
	g.back.connect(func() -> void: _open.call_deferred("title"))
	g.sounding.connect(func(on: bool) -> void: tune.stream_paused = on)
	g.tree_exiting.connect(func() -> void: tune.stream_paused = false)
	_put(g, Vector2.ZERO)


func _head(s: String, at: Vector2, font_size := 32, centred := false) -> void:
	var c := Control.new()
	c.draw.connect(func() -> void: Kit.text(c, Kit.title, Vector2.ZERO, s, font_size, Kit.skin(race).light, Kit.CENTER if centred else Kit.LEFT, 8))
	_put(c, at)


func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and page != "title" and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_open("setup" if page in ["armies", "command"] else "title")


func demo(mode: String, new_race: String) -> void:
	options.race = new_race
	_open(mode if mode else "title")


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and muster and page in ["setup", "armies", "command"]: _remember()
	if what == NOTIFICATION_PREDELETE and preview and not preview.get_parent(): preview.free()
