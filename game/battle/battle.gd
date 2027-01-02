class_name Battle extends Node3D
## One match: world, armies, player, interface and sound around a BattleSim.
signal over(result: Dictionary)
signal left
signal load_file(file: String)
const TICK := 1.0 / 30.0
const KINDS := UnitData.PLAYABLE # what the player can be, U13 is only for the captains; as U11 he rides a beast of his own
const BEAST := 10
const MIX := UnitData.MIX # shares of the kinds if the setup page gives no numbers
const MOST := 10000 # soldiers in all
const HERO := 11
const RESPAWN := 5.0
enum { SWING, STEEL, FLESH, BLOCK, SHOOT, ARROW_HIT, ARROW_MISS, DEATH, FALL, HURT, CRY, PLAYER_HIT, PLAYER_HURT, PLAYER_DIED, FLAG, KILL, GATE, WAVE, BLAST, CAST, HEAD, CHILL, SWEEP, WALL, LADDER, ENGINE, CRASH, SKILL, BOLT, ORDER, PLACE, CHAMPION, PARRY, SUMMON } # order of `What` in sim/mod.rs
var _horn := 0 # no other horn of a battle line before this time
var options := {"map": "L01", "weather": "W01", "army": 400, "balance": .5, "limit": 500, "unit": "U01", "seed": 7, "race": "human", "enemy_race": "human", "heroes": [true, false], "day_cycle": false, "hour": -1.0}
var sim := BattleSim.new()
var magic := MagicView.new()
var libs: Array[UnitLibrary] = [] # own and enemy race
var army := Army.new()
var world: Node3D
var player := Player.new()
var sounds := Sounds.new()
var effects := Effects.new()
var flames := Flames.new() # on men who burn
var blaze := preload("res://battle/view/blaze.gd").new()
var engines := EnginesView.new()
var lamps := Lamps.new() # light of the glowing kinds by night
var sites := SitesView.new()
var torches := preload("res://battle/view/torches.gd").new() # torches by night, banners of last stands
var gates := preload("res://battle/view/gates_view.gd").new()
var _ember := 0.0 # seconds the Ember still burns in his arms
var _sites: Array = [] # places.rs, ten times a second
var bot: Object # plays by itself in tests
var hud: Node
var respawn: Node
var pause: Node
var trace: RefCounted # the last seconds, for a report of a bug
var _acc := 0.0
var _hour0 := 9.0 # the hour at which the battle began
var _slow := 0.0
var _near := Vector2i.ZERO
var _near_far := Vector2i.ZERO
var _keep_told := false
var story: Chronicle # what the player did, for the page after the battle
var _both_told := false
var focus := FocusView.new()
var _match := {}
var autosave: Autosave
var _down := -1.0 # seconds since the player died
const Commanders := preload("res://ui/pages/setup/commanders.gd")
var _ended := false
var record: Node # writes the battle down, see footprint.gd; null if nobody wants it
var _foes := 0.0 # most enemies there were
var _view: Image # what the player saw before the pause, for the list of saves
var _size := 512.0
var _spikes: RefCounted # spikes.gd, off unless asked for
var spent := PackedInt32Array([0, 0, 0, 0, 0]) # microseconds of the last frame: player, simulation, events, drawing, sound and interface

func _ready() -> void:
	WeatherPresets.modern(options) # ids of older options and saves
	var peoples := UnitLibrary.RACES.keys(); sim.setup_map(options.map, options.seed, peoples.find(options.race), peoples.find(options.enemy_race)); _size = sim.map_size()
	var view := "res://world/world_view.gd"
	WorldProps.crests = [Commanders.crest(options.race, str(options.get("commander", ""))), Commanders.crest(options.enemy_race, str(options.get("enemy_commander", "")))]
	world = load(view if ResourceLoader.exists(view) and not options.has("plain") else "res://world/plain_world.gd").new(); add_child(world)
	world.build(sim, {"map": options.map, "weather": options.weather, "seed": options.seed, "quality": Settings.quality, "races": [options.race, options.enemy_race], "day_cycle": options.day_cycle, "hour": options.get("hour", -1.0), "sky": options.get("sky", "")})
	if world is WorldView: _hour0 = world.hour
	if world.has_method("warm"): world.warm()
	var counts := armies(options); var sides := Vector2i(_sum(counts[0]), _sum(counts[1]))
	libs = [UnitLibrary.new(options.race), UnitLibrary.new(options.enemy_race)]
	for t in 2: libs[t].crest = WorldProps.crests[t]
	sim.set_rain(WeatherPresets.WEATHER.get(options.weather, {}).get("splash", 0.0) > 0.0)
	var sky: Dictionary = WeatherPresets.WEATHER.get(options.weather, {})
	sim.set_wet(float(sky.get("snow", 0.0)) > 0.0 or float(sky.get("splash", 0.0)) > 0.0 or bool(sky.get("storm", false)))
	sim.set_damp(options.weather in ["W04", "W05"]) # snow: nothing catches
	var races := UnitLibrary.RACES.keys(); sim.set_sides(races.find(options.race), races.find(options.enemy_race), options.get("might", 100) / 100.0)
	var pools := sides * 3 + Vector2i(20, 0)
	var forts: Array = sim.castles()
	if forts.size() == 1: pools[1 - forts[0].team] = int(pools[1 - forts[0].team] * 1.6) # storming a castle costs men
	var mode := int(str(options.get("mode", "M01")).right(1)); sim.set_rules(Settings.difficulty, mode)
	sim.set_commanders(str(options.get("commander", Commanders.FIRST)), str(options.get("enemy_commander", Commanders.FIRST)))
	if mode == 2: pools = Vector2i.ZERO
	if mode in [4, 5]: # lives instead of a clock: half of the defender's fight at the start, as many of the attacker, who has twice the lives
		var lives := maxi(int(options.get("lives", 2 * maxi(sides.x, sides.y))), 20); var keeper := 0 if mode == 4 else 1
		for t in 2:
			counts[t] = shrink(counts[t], lives / 2)
			pools[t] = lives * (1 if t == keeper else 2) - _sum(counts[t])
		sides = Vector2i(_sum(counts[0]), _sum(counts[1]))
	var saved: Dictionary = options.get("saved", {}); options.erase("saved")
	if saved and not sim.load_battle(saved.sim): push_warning("save does not fit"); saved = {}
	if not saved: sim.start_counts(counts[0], counts[1], pools, options.limit if mode < 2 else maxi(sides.x + pools.x, sides.y + pools.y))
	for team in 2: # men ride on beasts once those have a model with a place for them
		var deck: Array = libs[team].meta.units.get("%s-U11" % libs[team].letter, {}).get("deck", [])
		if deck.size() == 4: sim.set_deck(team, Vector4(deck[0], deck[1], deck[2], deck[3]))
		sim.set_tower(team, PackedFloat32Array(libs[team].meta.units.get("%s-U11" % libs[team].letter, {}).get("tower", [])))
		sim.set_basket(team, PackedFloat32Array(libs[team].meta.units.get("%s-U11" % libs[team].letter, {}).get("basket", [])))
	army.races = [options.race, options.enemy_race]; army.build(sim, libs); add_child(army)
	player.sim = sim; player.hands.race = options.race; add_child(player)
	sounds.races = [options.race, options.enemy_race]; add_child(sounds); add_child(effects); add_child(flames); add_child(blaze); blaze.build(sim); engines.sim = sim; engines.races = [options.race, options.enemy_race]; add_child(engines); torches.races = engines.races; add_child(lamps); add_child(torches); sites.races = [options.race, options.enemy_race]; sites.towers = world.wild.towers; sites.build(sim); add_child(sites); add_child(gates); gates.build(sim, [options.race, options.enemy_race]); sounds.ear = player.cam
	if world is WorldView:
		add_child(WeatherSound.new(world))
		for n: Node3D in sites.tents: world.strikable(n)
	player.stepped.connect(func(): sounds.own("hoof" if player.state.horse else "plate" if player.state.kind in [1, 4, 5, 6, 11, 17] else "step", -15.0))
	player.taken.connect(func(): sounds.own("draw", -12.0))
	player.mounted.connect(func(): sounds.own("neigh", -5.0))
	player.ordered.connect(func(order: int, heard: int):
		if heard == 0: hud.order("No captain hears you", 0); return
		hud.announce("All bows at the enemy's %s!" % libs[1].name_of(HERO) if order == 4 and sim.hunted() else ["Follow me!", "Hold the line here!", "Charge!", "Volley!"][order - 1], 0); sounds.own("horn", -9.0))
	player.charged.connect(func(): hud.glint(); sounds.own("draw", -19.0, 1.8))
	hud = _ui("hud"); respawn = _ui("respawn"); pause = _ui("pause")
	respawn.visible = false; pause.visible = false; pause.process_mode = Node.PROCESS_MODE_ALWAYS
	if respawn.has_signal("chosen"): respawn.connect("chosen", _enter)
	_build_page()
	if pause.has_signal("resume"): pause.connect("resume", _resume); pause.connect("menu", func(): save(_view, true); _resume(); left.emit())
	pause.save.connect(func(): pause.done(save(_view) != "")); pause.load_file.connect(func(file: String): _resume(); load_file.emit(file))
	Settings.load(); Skills.load(); _apply()
	magic.battle = self; add_child(magic)
	_match = sim.match_state(); record = preload("res://battle/footprint.gd").of(self)
	if bot == null: autosave = Autosave.new(self); add_child(autosave)
	if not record: sim.watch(false)
	story = Chronicle.new(self); trace = preload("res://battle/trace.gd").new(self); add_to_group("battle")
	if record:
		add_child(record)
		player.ordered.connect(func(order: int, men: int) -> void: record.ordered(order, men))
		hud.book.refused.connect(func(i: int, why: int) -> void: record.refuse(i, why))
		hud.book.used.connect(func(i: int, at: Variant) -> void: record.note("spell", {"spell": Skills.order(i), "at": [snappedf(at.x, .1), snappedf(at.z, .1)] if at is Vector3 else null}))
	player.book = hud.book; hud.book.sight = func() -> Vector3: return sim.looked_at(player.yaw, player.pitch)
	hud.book.denied.connect(func() -> void: sounds.own("block", -16.0, .6))
	hud.book.used.connect(func(i: int, at: Variant) -> void:
		if at == null: sim.cast(Skills.order(i) + 1)
		else: sim.cast_at(Skills.order(i) + 1, at))
	if saved:
		_look()
		if sim.player_state(1.0).alive: player.spawned(); player.yaw = saved.look.x; player.pitch = saved.look.y; _capture(true)
		else: _down = 0.0; player.state = sim.player_state(1.0); _capture(false)
		return
	for i in int(options.get("skip", 0)) * 30: sim.step() # tests: start in the middle of the fight
	sim.take_events()
	if preload("res://battle/spikes.gd").wanted(): _spikes = preload("res://battle/spikes.gd").new(self)
	if options.unit == "U12" and not options.heroes[0]: options.unit = "U01"
	if not sim.enter(KINDS[options.unit], int(options.get("point", 0))): sim.enter(KINDS[options.unit], 0)
	player.spawned(); _capture(true)
	sounds.own("horn", -6.0)
	hud.announce(["Hold the flags: %d points win" % int(options.limit), "Leave no enemy standing", "Five minutes: slay more than they do", "Hold our keep until their last life", "Take their keep", "Take their castle before they take ours"][clampi(mode, 1, 6) - 1], 0)

## Soldiers of every kind for each team, as the setup page gave them or in the usual mix. An enemy hero counts as one more.
static func armies(o: Dictionary) -> Array[PackedInt32Array]:
	var all: Array[PackedInt32Array] = []; var total := 0
	for team in 2:
		var n := PackedInt32Array(); n.resize(UnitData.COUNT)
		if o.has("counts"):
			for k in mini(o.counts[team].size(), n.size()): n[k] = maxi(o.counts[team][k], 0)
		else:
			var side: float = o.army * (o.balance if team == 0 else 1.0 - o.balance)
			for k in MIX.size(): n[k] = roundi(side * MIX[k])
			if o.army >= 200: n[BEAST] = maxi(n[BEAST], 1)
		n[HERO] = 0; total += _sum(n); all.append(n)
	if total > MOST:
		for n in 2:
			for k in all[n].size(): all[n][k] = int(all[n][k] * float(MOST) / total)
	if o.heroes[1]: all[1][HERO] = 1
	return all

## The same mix of soldiers with `n` men in all; of every kind that takes part at least one stays.
static func shrink(all: PackedInt32Array, n: int) -> PackedInt32Array:
	var out := all.duplicate(); var hero := all[HERO]; var men := _sum(all) - hero
	if men <= 0: return out
	for k in out.size():
		if k != HERO and all[k] > 0: out[k] = maxi(int(all[k] * float(n - hero) / men), 1)
	var most := 0
	for k in out.size(): if k != HERO and out[k] > out[most]: most = k
	out[most] = maxi(out[most] + n - _sum(out), 1)
	return out

static func _sum(a: PackedInt32Array) -> int:
	var n := 0
	for v in a: n += v
	return n

func _ui(id: String) -> Node:
	var layer := CanvasLayer.new(); add_child(layer)
	var n: Node = (load("res://ui/%s/%s.tscn" % ["hud" if id == "hud" else "pages", id]) as PackedScene).instantiate(); layer.add_child(n)
	return n

func _apply() -> void:
	if world.has_method("set_quality") and world.quality != Settings.quality: world.set_quality(Settings.quality)
	if world.has_method("set_classic"): world.set_classic(Settings.old_weather)
	sim.set_rules(Settings.difficulty, int(str(options.get("mode", "M01")).right(1)))
	sim.learn(Skills.ranks); sim.cheat(Settings.cheats)
	player.sense = .0022 * Settings.sensitivity; player.fov = Settings.fov

func _capture(on: bool) -> void:
	player.active = on
	if not on and hud: hud.book.close() # the spell wheel does not outlive a pause, a death or the battle
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on and bot == null else Input.MOUSE_MODE_VISIBLE

## Writes the battle as it is now. `auto`: the one file that is kept on leaving.
func save(view: Image = null, auto := false) -> String:
	if _ended or _match.is_empty(): return ""
	return Saves.write(about(), view if view else get_viewport().get_texture().get_image(), options, sim.save_battle(), Vector2(player.yaw, player.pitch), Saves.AUTO if auto else "")

## What the list of saves tells of this battle.
func about() -> Dictionary:
	var pages: GDScript = load("res://ui/pages/menu.gd")
	var name_in := func(all: Array, id: String) -> String:
		for e: Array in all:
			if e[0] == id: return e[1]
		return id
	var s := sim.player_state(1.0); var m := sim.match_state()
	return {"title": name_in.call(pages.MAPS, options.map), "sides": "%s against %s, %s" % [name_in.call(pages.RACES, options.race), name_in.call(pages.RACES, options.enemy_race), name_in.call(pages.WEATHERS, options.weather).to_lower()],
		"state": "Score %d : %d,  %d and %d soldiers stand,  %d min fought%s" % [m.score.x, m.score.y, m.alive.x, m.alive.y, int(m.time / 60), ",  as " + libs[0].name_of(s.kind) if s.alive else ""]}

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and bot == null and is_node_ready(): save(_view if pause.visible else null, true)

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and not _ended and not pause.visible:
		if e.physical_keycode == KEY_F5:
			if save(): hud.announce("Battle saved", 0)
			else: hud.announce("The battle could not be saved", 1)
			return
		if e.physical_keycode == KEY_F9:
			var file := Saves.newest(true)
			if file: load_file.emit(file)
			else: hud.announce("No saved battle yet", 1)
			return
	if e.is_action_pressed("ui_cancel") and not _ended and not pause.visible:
		_view = get_viewport().get_texture().get_image()
		pause.open(options.race); _capture(false); get_tree().paused = true; get_viewport().set_input_as_handled()

func _resume() -> void:
	get_tree().paused = false; pause.visible = false; _apply(); _capture(player.state.get("alive", false))

func _enter(unit: String, point: int) -> void:
	if not sim.enter(KINDS.get(unit, 0), point) and not sim.enter(KINDS.get(unit, 0), 0): return # no reinforcements left
	if record: record.note("enter", {"unit": unit, "point": point, "waited": snappedf(_down, .1)})
	options.unit = unit; respawn.visible = false; _down = -1.0; player.spawned(); _capture(true); sounds.own("draw", -10.0)

func _process(dt: float) -> void:
	_acc = minf(_acc + dt, TICK * 2) # after a hitch at most two ticks are made up, more would be the next hitch
	if _spikes: _spikes.frame(Time.get_ticks_msec() / 1000.0)
	var t := [Time.get_ticks_usec()]
	if bot: bot.play(self, dt)
	else: player.update(dt, _acc / TICK)
	t.append(Time.get_ticks_usec())
	# A tick that comes late is made up only while ticks are quick: slow ones on top of each other would stop the picture for good.
	if _acc >= TICK and sim.last_tick() > 18.0: _acc = TICK * .99 if _aside else _acc
	while _acc >= TICK: _acc -= TICK; sim.step()
	_aside = false
	t.append(Time.get_ticks_usec())
	var heard := sim.take_events_near(player.cam.global_position)
	if _spikes: _spikes.events(heard)
	if record: record.frame(dt, heard)
	trace.frame(dt, heard)
	story.look(dt)
	_events(heard)
	t.append(Time.get_ticks_usec())
	var ember: float = player.state.get("ember", 0.0) if player.state.get("alive", false) else 0.0
	if ember > _ember + 1.0: hud.announce({"human": "The Ember burns in your blade", "elf": "The Ember mends you", "necropolis": "The Ember feeds on the slain"}[options.race], 0); sounds.own("cast", -9.0)
	_ember = ember; player.hands.ember(gates.colour(0), clampf(ember / 5.0, 0, 1))
	_slow -= dt
	if _slow <= 0.0: _slow = .1; _look(); _stands()
	army.draw(player.cam, _acc / TICK); flames.draw(sim, player.cam.position, _acc / TICK); blaze.draw(sim, effects, player.cam.position, _acc / TICK, dt); engines.draw(_acc / TICK); magic.draw(dt, _acc / TICK); lamps.draw(sim, world, player.cam.position, army.races, _acc / TICK)
	t.append(Time.get_ticks_usec())
	var p := player.cam.position
	var v: Vector2 = player.state.get("vel", Vector2.ZERO)
	if world is WorldView and world.day_cycle:
		world.hour = WeatherPresets.hour_of(_match.get("time", 0.0), _hour0)
	sounds.update(dt, _near.x, _near.y, _near_far.y, v.length() > 1.0, player.state.get("hp", 100.0) / player.state.get("hp_max", 100.0) if player.state.get("alive", false) else 1.0, _won()); sounds.words(dt, p, _near.x, _near.y)
	if world is WorldView: focus.draw(dt, player.cam, world._pass); sounds.hush = maxf(focus.strength, 0.0)
	_hud()
	t.append(Time.get_ticks_usec())
	for i in 5: spent[i] = t[i + 1] - t[i]
	if _down >= 0.0 and not _ended:
		_down += dt
		if _down > 1.6 and not respawn.visible: _ask()
	if _acc + dt * 1.25 >= TICK: _ahead.call_deferred() # probably due in the next picture

## The next tick runs while this picture is drawn. If it comes a little early, `_acc` is below 0 for a moment.
var _aside := false # this picture has a tick of its own already
func _ahead() -> void:
	if get_tree().paused: return
	_acc -= TICK; _aside = true; sim.step_beside()

## A side gathers about its banner for a last stand: said aloud, a horn, and the tensest music.
func _stands() -> void:
	for team: int in torches.stands(sim):
		hud.announce("Last stand! To the banner!" if team == 0 else "The enemy makes a last stand", team); sounds.own("horn", -5.0)
	sounds.stand = not sim.banners().is_empty()

## How near the victory is, 0 to 1, for the music.
func _won() -> float:
	if _match.is_empty(): return 0.0
	var foes: float = _match.alive.y + maxi(_match.pool.y, 0); _foes = maxf(_foes, foes)
	return maxf(1.0 - foes / maxf(_foes, 1.0), float(_match.score.x) / _match.limit if _match.limit > 0 and _match.mode < 2 else 0.0)

## The rules failed and the battle has gone back a few seconds. Written down, so that it can be put right.
func _faults(all: PackedStringArray) -> void:
	var file := "user://faults.log"
	var f := FileAccess.open(file, FileAccess.READ_WRITE if FileAccess.file_exists(file) else FileAccess.WRITE)
	if f:
		f.seek_end()
		for s in all: f.store_line("%s  %s  %s %s seed %s, %s against %s: %s" % [Time.get_datetime_string_from_system(), ProjectSettings.get_setting("application/config/version"), options.map, options.mode, options.seed, options.race, options.enemy_race, s])
	hud.announce("A fault in the game: a few seconds are lost", 1)
	if sim.is_stuck() and bot == null: # the last save by itself is offered in the menu
		_ended = true; _capture(false); left.emit.call_deferred()

## Ten times a second is enough for what the interface and the music need to know.
func _look() -> void:
	var faults := sim.take_faults()
	if faults: _faults(faults)
	_match = sim.match_state()
	army.show_flags(_match.flags); gates.update(_match)
	if _match.taken >= 0 and not _keep_told: # the keep is taken, the battle is not over: see sim/mop.rs
		_keep_told = true; hud.announce("The keep is ours! Kill the last defenders" if _match.taken == 0 else "Our keep is lost! Take theirs, or fall" if _match.mode == 6 else "Our keep is lost! Fight to the last", _match.taken)
	if _match.both and not _both_told:
		_both_told = true; hud.announce("Both keeps have fallen! No more reserves: the last army wins", 1 - _match.taken)
	if not hud.known: hud.learn({"race": options.race, "heights": sim.heights(), "size": sim.map_size(), "bases": sim.places().bases, "castles": sim.castles(), "pieces": sim.castle_pieces(), "painted": world._maps.get("path_map") if world is WorldView else null})
	var fog := Settings.map_fog
	hud.survey(sim.soldiers(0), sim.spotted(1) if fog and not hud.few else sim.soldiers(1)) # the last ones are told of also through the fog
	hud.last = sim.last_groups(1) if hud.few else PackedVector4Array()
	if hud.chart.visible: hud.chart.mist.take(sim if fog else null)
	_banded -= 1
	if _banded <= 0 and hud.chart.visible and Settings.map_own: _banded = 3; hud.chart.bands.take(sim.bands(0))
	if respawn.visible and _down > 1.6: respawn.survey(_places(_match.flags), _land())
	_sites = sim.sites(); sites.update(_sites); _look_for_hero(); _weather_sight()
	hud.chart.sites = _sites
	var lives: bool = player.state.get("alive", false)
	focus.look(sim, player.cam, lives)
	if lives: player.impact.giants(.1, sim.beasts(1.0), player.cam)
	var p := player.cam.position
	_near = sim.around(p.x, p.z, 22.0); _near_far = sim.around(p.x, p.z, 60.0)
	if _match.winner >= 0 and not _ended:
		_ended = true; _capture(false); respawn.visible = false
		if bot == null: Saves.finished()
		if record: record.close(["won", "lost", "draw"][_match.winner], {"by_score": _match.by_score, "mode": _match.mode, "deaths": sim.player_state(1.0).deaths, "kills": sim.player_state(1.0).kills})
		sounds.own("flag", -3.0); hud.announce(["Victory", "Defeat", "A draw"][_match.winner], _match.winner)
		var s := player.state
		await get_tree().create_timer(3.0).timeout
		var why: String = ["Score reached", "", "Time is up", "The keep is lost", "The keep is taken", "The enemy's castle is taken" if _match.winner == 0 else "Our castle is lost"][_match.mode - 1] if _match.by_score else "No soldiers left"
		if _match.by_score and _match.mode == 6 and (_match.both or _match.taken < 0): why = "Time is up"
		var won: int = 0 if bot else Skills.gain(_match.winner == 0, s.get("kills", 0))
		over.emit({"xp": won, "won": _match.winner == 0, "draw": _match.winner == 2, "reason": why, "score": _match.score, "kills": s.get("kills", 0), "deaths": s.get("deaths", 0), "time": _match.time, "race": options.race, "story": story.story()})

var _banded := 0 # looks until the groups on the map are found anew

## The hero of the enemy has a mark of his own on the map.
func _look_for_hero() -> void:
	var h := sim.hero_at(1); var lives := h.w > 0.0 and (not Settings.map_fog or sim.sees(0, h.x, h.z))
	hud.chart.hero = Vector2(h.x, h.z) if lives else Vector2.INF; hud.chart.hero_race = options.enemy_race

## How far soldiers see: the air of the weather, and apart from it how dark it is and where lamps burn.
func _weather_sight() -> void:
	var id: String = options.weather
	var share: float = WeatherPresets.WEATHER.get(id, {}).get("sight", 1.0)
	if world is WorldView:
		# Only the air counts here; how dark it is goes by `dark`.
		share = WeatherPresets.WEATHER[WeatherPresets.BY_DAY.get(id, id)].get("sight", 1.0)
		if WeatherPresets.WEATHER[id].get("lift", 0.0) > 0.0: share = lerpf(share, .9, WeatherPresets.lifted_at(world.hour) * WeatherPresets.WEATHER[id].lift)
		sounds.night = world.is_night(); hud.hour = world.hour
	sim.set_sight(share); sim.set_dark(world.dark() if world.has_method("dark") else 0.0)
	if not _lamped:
		_lamped = true
		var lamps := PackedVector4Array()
		for l: OmniLight3D in world.find_children("*", "OmniLight3D", true, false):
			var p := l.global_position
			lamps.append(Vector4(p.x, p.y, p.z, l.omni_range * LAMP_REACH))
		sim.set_lamps(lamps)
	if world is WorldView: world.set_mud(sim.mud())

## Share of a lamp's drawn range at which a man is still the easier to see for it.
const LAMP_REACH := .85
var _lamped := false

const PLACES := ["camp", "shrine", "watchtower", "relic"]
const WORTH := ["fresh men will join us", "our blades strike harder", "we see all around it", ""]
const LOSS := ["fresh men will join them", "their blades strike harder", "they see all around it", ""]
const BOONS := ["A relic! More health for the rest of the battle", "A relic! Mana flows faster for the rest of the battle", "A relic! You run faster for the rest of the battle", "A relic! You strike harder for the rest of the battle", "A relic! Your arrows pierce men and armour from now on"]
func _taken(i: int, team: int) -> void:
	var p: Dictionary = sim.sites()[i]
	if p.kind == 3: hud.announce(BOONS[p.boon], 0); sounds.own("flag", -4.0); return
	if p.gone: hud.order("A watchtower has fallen", 2); return
	hud.order(("The %s is ours: %s" if team == 0 else "The enemy holds a %s: %s") % [PLACES[p.kind], (WORTH if team == 0 else LOSS)[p.kind]], team)
	sounds.own("flag" if team == 0 else "horn", -10.0)

## The page of the fallen is built and drawn once, unseen: its first opening in the fight held up a frame for a third of a second.
func _build_page() -> void:
	respawn.modulate.a = .001; _points([])
	for i in 2: await get_tree().process_frame
	if _down <= 1.6: respawn.hide()
	respawn.modulate.a = 1.0

func _ask() -> void:
	respawn.visible = true; _capture(false)
	_points(_match.flags)

func _places(flags: Array) -> Array:
	var base: Vector3 = sim.places().bases[0]; var points := [{"name": "Base", "owner": 0, "at": Vector2(base.x, base.z)}]
	for f in flags: points.append({"name": "Flag " + f.name, "owner": f.owner, "at": f.pos})
	return points

## What the map of that page shows; enemies only where our side sees them, as on the other map.
func _land() -> Dictionary:
	var fell: Vector3 = player.state.get("pos", Vector3.INF)
	return {"ground": hud.chart.picture(), "world": _size, "own": hud.chart.own, "foes": hud.chart.foes, "fell": Vector2(fell.x, fell.z) if fell.is_finite() else Vector2.INF}

func _points(flags: Array) -> void:
	var units := {}
	for id: String in KINDS: if id != "U12" or options.heroes[0]: units[KINDS[id]] = {"id": id, "name": libs[0].name_of(KINDS[id])}
	respawn.unit = options.unit
	if respawn.has_method("open"): respawn.open(units, _places(flags), 0.0 if Settings.cheats else maxf(RESPAWN - _down, 0.0), options.race, _land())

var _items: Array = []
var _lived := false
var _held: Variant = 0
## What the player has at hand; every fourth picture is enough for the clocks on it.
func _things(s: Dictionary, alive: bool) -> Array:
	var item: Array = [] if not alive else [{"name": "Lance" if options.race == "elf" and UnitData.LIKE[s.kind] == 13 else Chronicle.WEAPONS[UnitData.LIKE[s.kind]], "ammo": -1, "active": true, "key": ""}]
	if alive: item[0].wait = s.wait
	if alive and s.kind == Player.HERO:
		item.clear()
		for k: int in 4: item.append({"wait": s.waits[k], "name": ["Sword", "Bow", "Hammer", "Fireball"][k], "ammo": -1, "active": k == s.item, "key": ["1", "2", "4", "5"][k]})
	if alive and s.kind in Player.FOLK:
		item.clear()
		for k: int in 2: item.append({"wait": s.waits[k], "name": ["Fists", "Hoe"][k], "ammo": -1, "active": k == s.item, "key": str(k + 1)})
	if alive and s.kind == Player.FLYER:
		var m := sim.magic_state(); var up := m[4] > 0
		if up: item[0].name = "Dash"; item[0].wait = m[6]
		item.push_front({"name": "Fly", "ammo": -1, "active": false, "on": up, "key": Skills.WING_KEY[0] if up else "Space"})
	elif alive and s.kind != Player.RIDER: item.push_front({"name": ["Ghost Horse", "Climb", "Push over", "Climb down", "Mount", "Step off", "Let go", "Operate", "Leave", "Basket", "Lookout", "Take reins", "Climb", "Climb down"][s.at_hand if not s.horse else 0], "ammo": -1, "active": s.at_hand > 0 and not s.horse, "on": s.horse, "key": "E"})
	if alive and s.kind == Player.HERO: item.insert(1, {"name": "Wings", "pic": Skills.pic(Skills.WINGS), "ammo": -1, "active": false, "on": sim.magic_state()[4] > 0, "wait": sim.skill_waits()[Skills.order(Skills.WINGS)], "key": Skills.WING_KEY[0]})
	if alive and s.summon >= 0.0: item.push_front({"name": "Summon %d/20" % s.summons, "ammo": -1, "active": s.summon <= 0.0, "wait": s.summon, "key": ""})
	if alive and s.engine > 0: item[0].wait = s.loading
	if alive and s.ladder: item.push_front({"name": "Raise ladder", "ammo": -1, "active": true, "key": "F"})
	if alive and (s.at_hand in [5, 9, 11] or s.reins): item.push_front({"name": "Reins", "ammo": -1, "active": false, "on": s.reins, "key": "C"})
	if alive and s.reins: item.push_front({"name": "Stomp", "ammo": -1, "active": s.stomp <= 0.0, "wait": s.stomp, "key": "F"})
	if alive and world.has_method("dark") and world.dark() > .5: item.push_front({"name": "Torch", "ammo": -1, "active": false, "wait": sim.torch_wait(), "key": "Tab"})
	return item

func _hud() -> void:
	if _match.is_empty(): return
	var s := player.state; var alive: bool = s.get("alive", false)
	var flags: Array = _match.flags
	if Engine.get_process_frames() % 4 == 0 or alive != _lived or s.get("item", 0) != _held: _items = _things(s, alive); _lived = alive; _held = s.get("item", 0)
	var item := _items
	hud.crowd(sim, _acc / TICK, TICK)
	if hud.help: # F1
		hud.help = false; _view = get_viewport().get_texture().get_image()
		pause.open(options.race); pause.open_controls(); _capture(false); get_tree().paused = true
	var pos := player.cam.position
	var left: float = maxf(_match.length - _match.time, 0.0) if _match.length > 0 and _match.taken < 0 else _match.last # the clock stops with the keep, and runs once more when both have fallen
	var now := {"left": left, "mode": _match.mode, "race": options.race, "hp": s.get("hp", 0.0), "hp_max": s.get("hp_max", 100.0), "charge": player.hands.charge, "unit": libs[0].name_of(s.kind) if alive else "",
		"items": item, "score": _match.score, "limit": _match.limit, "pool": _match.pool, "alive": _match.alive, "time": _match.time if _match.taken < 0 else _match.taken_at, "few": _match.few, "taken": _match.taken, "both": _match.both, "flags": flags, "yaw": player.yaw, "pos": Vector2(pos.x, pos.z),
		"beast": s.get("beast", 0.0) if alive else 0.0, "blocking": alive and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and not s.ranged}
	if alive: now.merge({"at": s.pos, "air": s.air > 0.05})
	if alive and s.kind == Player.HERO: var m := sim.magic_state(); now.merge({"mana": m[0], "mana_most": m[1], "flying": m[4] > 0, "waits": sim.skill_waits(), "haste": s.haste and s.vel.length() > 1.0, "cannot": s.frozen or s.engine > 0})
	hud.update(now)

## What the commanders decide, see mind.rs. Of the enemy one learns only what one can see.
const ORDERS := ["", "All to flag %s!", "Take flag %s from three sides!", "Feint! The others to flag %s!", "Hold flag %s!", "Riders behind their lines, all others to flag %s!", "Form up at the engines, they break the wall!", "Storm the castle!", "Back to the engines, wait for fresh men!", "Riders out, burn their engines!", "Back to the keep!", "Stand together at flag %s!", "They are beaten, hunt them down at flag %s!", "Fall back, we try flag %s!", "They give way, push on to flag %s!", "Small bands, secure the ground toward flag %s!"]
const NEWS := {4: "The enemy digs in", 6: "The enemy brings up his engines", 7: "The enemy storms our castle!", 8: "The enemy falls back to his engines", 9: "The enemy rides out against our engines!", 10: "The enemy falls back to his keep", 11: "The last enemies stand together", 12: "The enemy hunts our last men"}
## The same to certain groups, by the names they have on the map.
const CALLS := {2: "%s from the left; %s from the right; all others straight to flag %%s!", 3: "%s: feint! The others to flag %%s!", 5: "%s: behind their lines! All others to flag %%s!", 9: "%s: out, burn their engines!", 15: "%s: secure the ground toward flag %%s!"}
const CALLED := 4 # names at most, then "and 3 more"
func _order(kind: int, flag: int, team: int) -> void:
	var text: String = ORDERS[kind] if team == 0 else NEWS.get(kind, "")
	if team == 0 and CALLS.has(kind):
		var lots := Array(sim.called(0, kind)).slice(0, 2 if kind == 2 else 1)
		if lots.all(func(l: PackedStringArray) -> bool: return not l.is_empty()): text = CALLS[kind] % lots.map(_names)
	if text.contains("%s"): text = text % (_match.flags[flag].name if _match else "ABCDEFG"[flag])
	if text and hud.has_method("order"): hud.order(text, team)
	if team == 0 or text: sounds.own("horn", -13.0 if team == 0 else -17.0)

static func _names(l: PackedStringArray) -> String:
	return ", ".join(l) if l.size() <= CALLED + 1 else "%s and %d more" % [", ".join(l.slice(0, CALLED)), l.size() - CALLED]

## What the player's hit looks, sounds and feels like. grade: 0 weak, 1 good, 2 perfect or third, 3 stopped, 4 head.
const HITS := [["flesh", -14.0, 1.25], ["flesh", -9.0, 1.0], ["flesh", -5.0, .8], ["block", -8.0, 1.15], ["flesh", -6.0, 1.35]]
func _struck(grade: int, kill: bool, pos: Vector3) -> void:
	var near := pos.distance_to(player.cam.position) < 6.0
	hud.hit(kill, grade)
	sounds.own(HITS[grade][0], HITS[grade][1], HITS[grade][2])
	if kill or grade == 2: sounds.own("steel", -9.0 if kill else -13.0, 1.0 if kill else .8)
	if player.struck(kill, near): _deep(HITS[grade], pos + Vector3(0, .9, 0))

## Under a strong blow: the same sound far lower, a thump, and some dust.
func _deep(hit: Array, at: Vector3) -> void:
	sounds.own(hit[0], hit[1] - 4.0, hit[2] * .55); sounds.own("fall", -11.0, .65)
	effects.burst("dust", at)

var _pieces: Array[Dictionary] = []
func _strike_camps(at: Vector3, radius: float) -> void:
	if world is WorldView and world.camps: world.camps.blow(at, radius)
func _fallen(piece: int) -> void:
	if _pieces.is_empty(): _pieces = sim.castle_pieces()
	if piece < 0:
		hud.announce("A bridge is falling", 0); return
	var what: String = {"B01": "A wall has fallen", "B02": "A wall has fallen", "B03": "A wall has fallen", "B05": "A gatehouse has fallen", "B07": "A tower has fallen", "B08": "A tower has fallen", "B09": "A tower has fallen", "B20": "A bridge has fallen", "B21": "A bridge has fallen", "B33": "A bridge has fallen"}.get(_pieces[piece].id, "")
	if what: hud.announce(what, 0 if _pieces[piece].team == 1 else 1)

func _events(e: PackedFloat32Array) -> void:
	var ear := player.cam.position; var heard := 0
	for i in range(0, e.size(), 6):
		var pos := Vector3(e[i + 1], e[i + 2], e[i + 3]); var a := e[i + 4]; var b := e[i + 5]
		var far := pos.distance_to(ear); var what := int(e[i])
		match what:
			PLAYER_HIT: _struck(int(b), a > 0, pos); player.bloodied(effects, pos); continue
			PARRY:
				hud.parry(); sounds.own("block", -4.0, 1.5); sounds.own("steel", -8.0, 1.35); effects.burst("spark", pos + Vector3(0, 1.3, 0))
				if player.struck(false, true, true): _deep(HITS[3], pos + Vector3(0, .9, 0))
				continue
			HEAD: hud.head(); continue
			PLAYER_HURT: hud.hurt(a); player.hurt(a, b); continue
			PLAYER_DIED: _down = 0.0; sounds.own("fall", -4.0); continue
			KILL:
				var victim := int(b); var side := victim / 100
				hud.feed(libs[1 - side].name_of(int(a)) if a >= 0 else "", libs[side].name_of(victim % 100), 1 - side)
				continue
			GATE:
				if b <= 0:
					var ours: bool = sim.gates()[int(a) * 3 + 2] == 0
					hud.announce("Our gate is broken" if ours else "The gate is broken", 1 if ours else 0); sounds.at(pos, "fall", 4.0)
				elif far < 60: sounds.at(pos + Vector3(0, 1.4, 0), "block", 0.0); if far < 50: effects.burst("wood", pos + Vector3(0, 1.4, 0))
				continue
			WAVE: _strike_camps(pos, a); sounds.at(pos, "wave", 3.0); effects.wave(pos, a); player.impact.near(pos, player.cam, .6, 30)
			BLAST: _strike_camps(pos, a); sounds.at(pos, "blast", 3.0); effects.blast(pos, a, sounds.races[int(b)]); player.impact.near(pos, player.cam, .7, 32)
			CAST: sounds.at(pos, "cast", 0.0)
			SUMMON:
				var c: Color = Fireball.HUES[sounds.races[int(b)]][3]
				effects.puffs(pos + Vector3(0, .5, 0), 5, .5, c, .6, .9); effects.sparks(pos + Vector3(0, .6, 0), 10, 2.5, c)
				if int(a) == 0: sounds.at(pos, "cast", -2.0)
			CHILL:
				if far < 90: effects.chill(pos, a, sounds.races[int(b)])
				sounds.at(pos, "cast", 0.0, .6 if sounds.races[int(b)] == "necropolis" else 1.5)
			SWEEP: _strike_camps(pos, 6.0); sounds.at(pos + Vector3(0, 6, 0), "wave", 5.0, .55)
			WALL:
				if b <= 0.0: sounds.at(pos, "blast", 6.0, .6); sounds.at(pos, "fall", 4.0, .5); _fallen(int(a)); player.impact.near(pos, player.cam, .8, 60)
				else: sounds.at(pos + Vector3(0, 3, 0), "block", 2.0, .6); if far < 80: effects.burst("dust", pos + Vector3(0, 3, 0))
				continue
			ENGINE:
				if b > 0: sounds.at(pos + Vector3(0, 2, 0), "block" if a == 2 else "swing", 5.0, .5); if far < 60: effects.burst("dust", pos)
				else: sounds.at(pos, "fall", 5.0, .7); effects.burst("wood", pos + Vector3(0, 1.5, 0))
				continue
			SKILL: magic.show_skill(int(a), pos, b); continue
			BOLT: magic.bolt(pos, a == 0, b > 0); continue
			PLACE: _taken(int(a), int(b)); continue
			CHAMPION:
				var whose := "The enemy's" if b > 0 else "Our"
				hud.announce("%s %s %s" % [whose, libs[int(b)].name_of(HERO), ["has joined the battle", "has fallen", "is back"][int(a)]], int(b) if a != 1 else 1 - int(b)); sounds.own("horn", -8.0)
				if b > 0 and int(a) != 1: sounds.hero()
				continue
			ORDER: _order(int(a) % 100, int(a) / 100, int(b)); continue
			CRASH:
				_strike_camps(pos, a)
				sounds.at(pos, "blast", 6.0, .7); effects.crash(pos, a); player.impact.near(pos, player.cam, .7, 45)
				for k in 5: effects.burst("dust", pos + Vector3(randf_range(-2, 2), randf_range(.2, 1.5), randf_range(-2, 2)))
				continue
			LADDER: sounds.at(pos, "block" if a > 0 else "fall", 0.0, .8); continue
			FLAG:
				var f: String = _match.flags[int(a)].name if _match else ""
				if b >= 0: hud.announce("Flag %s captured" % f if b == 0 else "Flag %s lost" % f, int(b)); sounds.own("flag" if b == 0 else "horn", -7.0)
				if b == 0: sounds.say(pos, randi() % 3, randi() % 100, "Victory")
				continue
		if what >= WAVE or far > 90 or heard > 14: continue
		heard += 1
		var mid := pos + Vector3(0, 1.2, 0)
		match what:
			SWING: if far < 25: sounds.at(mid, "swing", -9.0)
			STEEL: sounds.at(mid, "bark" if sounds.races[int(b)] == "elf" else "armour" if randf() < .5 else "steel", -3.0); if far < 50: effects.burst("spark", mid); effects.wound(mid, sounds.races[int(b)], int(a), fmod(a, 1.) * 80., fmod(b, 1.) * TAU)
			FLESH: sounds.at(mid, "bone" if sounds.races[int(b)] == "necropolis" else "flesh", -4.0); effects.wound(mid, sounds.races[int(b)], int(a), fmod(a, 1.) * 200., fmod(b, 1.) * TAU)
			BLOCK: sounds.at(mid, "block" if a < 4 else "steel", -3.0); if far < 50: effects.burst("wood" if a < 4 else "spark", mid)
			SHOOT: sounds.at(mid, "bow", -6.0)
			ARROW_HIT: sounds.at(mid, "arrow", -5.0); effects.wound(mid, sounds.races[int(b)], int(a), fmod(a, 1.) * 200., fmod(b, 1.) * TAU)
			DEATH: sounds.say(pos, int(a), int(b), "Death", -2.0); effects.pool(pos, sounds.races[int(a) / 100], int(a) % 100); blaze.fallen(sim, pos, int(a) % 100)
			FALL: sounds.at(pos, "fall", -5.0); if far < 50: effects.burst("dust", pos + Vector3(0, .2, 0))
			HURT: sounds.say(pos, int(a), int(b), "Pain" if randf() < .12 else "Hurt", -4.0)
			CRY when a < -1.5: # a battle line forms
				if Time.get_ticks_msec() > _horn: _horn = Time.get_ticks_msec() + 9000; var r: String = sounds.races[int(b)]; sounds.at(mid, "horn" if r == "human" else "horn_" + r, 2.0)
			CRY: sounds.say(pos, [0, 1, 4].pick_random() + 100 * int(b), randi() % 100, "Charge" if randf() < .6 else "Order", 1.0)
