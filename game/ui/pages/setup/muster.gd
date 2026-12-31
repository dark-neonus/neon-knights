extends RefCounted
## The two armies of the battle to come and the rest of the last choice on the setup page, kept in user://setup.cfg.

const KINDS := [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 17, 18] # unit numbers; 11 is the hero, chosen apart, 19 and 20 are only summoned
const LIMIT := 10000 # soldiers in all
const SIZES := [200, 400, 1000, 3000, 10000]
const MIX := [.222, .095, .14, .07, .09, .045, .03, .06, .025, .02, .002, 0., .028, .01, .035, .035, 0., .065, .015, 0., 0.]
const SLOTS := 21 # entries of the arrays by kind
const NAMES := { # for kinds whose models may still be missing
	"human": {12: "Captain", 13: "Angel knight", 14: "Man", 15: "Woman"},
	"elf": {12: "Warden", 13: "Elf on an eagle", 14: "Elf man", 15: "Elf woman"},
	"necropolis": {12: "Death knight captain", 13: "Vampire among bats", 14: "Skeleton", 15: "Ghost"},
}

static var path := "user://setup.cfg"
static var _libs := {}

var counts: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array()] # own and enemy; kept while a kind is off
var on: Array[PackedByteArray] = [PackedByteArray(), PackedByteArray()]
var equal := true
var heroes: Array[bool] = [true, true]
var day_cycle := false ## time passes
var hour := -1.0 ## the battle begins at; -1: the hour of the weather
var sky := "" ## a special night: "", "blood" or "aurora"


func _init() -> void:
	for side in 2:
		counts[side].resize(SLOTS)
		on[side].resize(SLOTS)
	default_mix(400)


static func name_of(race: String, kind: int) -> String:
	if not _libs.has(race): _libs[race] = UnitLibrary.new(race)
	var lib: UnitLibrary = _libs[race]
	var own := "%s-%s" % [lib.letter, UnitGroups.id(kind)]
	if lib.meta.units.has(own): return lib.meta.units[own].name
	return NAMES[race][kind] if kind >= 12 and kind < 16 else lib.name_of(kind)


## Soldiers of a kind that will stand on the field.
func count(side: int, kind: int) -> int:
	return counts[side][kind] if on[side][kind] else 0


func total(side: int) -> int:
	var n := 0
	for kind: int in KINDS: n += count(side, kind)
	return n


func in_all() -> int:
	return total(0) + total(1)


## Sets a number as far as the limit allows; with equal armies on both sides.
func set_count(side: int, kind: int, value: int) -> void:
	var sides := [0, 1] if equal else [side]
	var room := LIMIT - in_all()
	for s: int in sides: room += count(s, kind)
	value = clampi(value, 0, maxi(room / sides.size(), 0))
	for s: int in sides:
		counts[s][kind] = value
		on[s][kind] = 1


func set_on(side: int, kind: int, value: bool) -> void:
	for s: int in ([0, 1] if equal else [side]):
		on[s][kind] = int(value)
	if value: set_count(side, kind, counts[side][kind]) # it may no longer fit


func set_equal(value: bool) -> void:
	equal = value
	if not value: return
	counts[1] = counts[0].duplicate()
	on[1] = on[0].duplicate()
	if in_all() > LIMIT: resize_to(LIMIT)


## `n` soldiers in all, in the proportions there are now.
func resize_to(n: int) -> void:
	if in_all() == 0:
		default_mix(n)
		return
	var sides := 1 if equal else 2
	var weights := PackedFloat64Array()
	for side in sides:
		for kind: int in KINDS: weights.push_back(count(side, kind))
	var shares := _share(weights, n / 2 if equal else n)
	for side in sides:
		for i in KINDS.size():
			if on[side][KINDS[i]]: counts[side][KINDS[i]] = shares[side * KINDS.size() + i]
	if equal:
		counts[1] = counts[0].duplicate()
		on[1] = on[0].duplicate()


## The same ordinary army on both sides, `n` soldiers in all.
func default_mix(n := 0) -> void:
	if n <= 0: n = in_all() if in_all() > 0 else 400
	var weights := PackedFloat64Array()
	for kind: int in KINDS: weights.push_back(MIX[kind])
	var shares := _share(weights, n / 2)
	for side in 2:
		counts[side].fill(0)
		on[side].fill(0)
		for i in KINDS.size():
			counts[side][KINDS[i]] = shares[i]
			on[side][KINDS[i]] = 1


## Splits `n` by the weights; whoever has a weight gets at least one while there is enough.
static func _share(weights: PackedFloat64Array, n: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(weights.size())
	var sum := 0.
	var used := 0
	for w in weights:
		sum += w
		used += int(w > 0.)
	if sum <= 0.: return out
	var each := 1 if n >= used else 0
	var rest := n - used * each
	var left := rest
	var fraction: Array = []
	for i in weights.size():
		if weights[i] <= 0.: continue
		var exact := rest * weights[i] / sum
		out[i] = each + int(exact)
		left -= int(exact)
		fraction.push_back([exact - int(exact), i])
	fraction.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0] or a[0] == b[0] and a[1] < b[1])
	for i in left: out[fraction[i % fraction.size()][1]] += 1
	return out


## The options of the battle, as the contract has them.
func put_into(options: Dictionary) -> void:
	var out: Array = []
	for side in 2:
		var c := PackedInt32Array()
		c.resize(SLOTS)
		for kind: int in KINDS: c[kind] = count(side, kind)
		out.push_back(c)
	options.counts = out
	options.equal = equal
	options.heroes = [heroes[0], heroes[1]]
	options.day_cycle = day_cycle
	options.hour = hour
	options.sky = sky


func save(choice: Dictionary) -> void:
	var file := ConfigFile.new()
	for key: String in choice: file.set_value("choice", key, choice[key])
	for side in 2:
		file.set_value("army", "counts%d" % side, counts[side])
		file.set_value("army", "on%d" % side, on[side])
	file.set_value("army", "equal", equal)
	file.set_value("army", "heroes", heroes)
	file.set_value("army", "day_cycle", day_cycle)
	file.set_value("army", "hour", hour)
	file.set_value("army", "sky", sky)
	var err := file.save(path)
	if err != OK: push_warning("Setup not saved: " + error_string(err))


## Reads the last choice into `choice`; what does not fit stays as it was. `allowed`: key -> values it may have.
func load(choice: Dictionary, allowed: Dictionary) -> void:
	var file := ConfigFile.new()
	if file.load(path) != OK: return
	for key: String in allowed:
		var value: Variant = file.get_value("choice", key, "")
		if typeof(value) == typeof(choice[key]) and value in allowed[key]: choice[key] = value
	for side in 2:
		var c: Variant = file.get_value("army", "counts%d" % side, 0)
		var o: Variant = file.get_value("army", "on%d" % side, 0)
		if not (c is PackedInt32Array and o is PackedByteArray and c.size() == o.size() and c.size() in [16, 18, SLOTS]): continue # 16: saved before the pikemen
		for kind: int in KINDS.filter(func(k: int) -> bool: return k < c.size()):
			if kind >= c.size():
				counts[side][kind] = 0
				on[side][kind] = 0
				continue
			counts[side][kind] = clampi(c[kind], 0, LIMIT)
			on[side][kind] = int(o[kind] != 0)
	equal = file.get_value("army", "equal", true) == true
	if equal: set_equal(true)
	if in_all() > LIMIT: resize_to(LIMIT)
	var h: Variant = file.get_value("army", "heroes", 0)
	if h is Array and h.size() == 2: heroes.assign([h[0] == true, h[1] == true])
	day_cycle = file.get_value("army", "day_cycle", false) == true
	var at: Variant = file.get_value("army", "hour", -1.0)
	if at is float and at < 24.0: hour = at
	var night: Variant = file.get_value("army", "sky", "")
	if night is String and WeatherPresets.SKIES.has(night): sky = night
	var old := {weather = str(file.get_value("choice", "weather", "")), hour = hour, sky = sky}
	if WeatherPresets.MERGED.has(old.weather): # a weather chosen before the hour was chosen apart
		WeatherPresets.modern(old); choice.weather = old.weather; hour = old.hour; sky = old.sky
