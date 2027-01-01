extends RefCounted
## What is told about the commanders of native/src/sim/commanders.rs. The numbers of their duels are measured by
## scripts/cup.py and kept in commanders.json. The names are the same for every people, the faces are not.

const FIRST := "thalassar2" # the strongest in the tournament
const SKILLS := ["Uses many plans", "Forecasts fights", "Learns in battle", "Gathers first", "Sends men in waves", "Weighs the odds", "Helps the hard-pressed", "Takes empty flags"]
const ALL := {
	"malachar": {"name": "Malachar the Deceiver", "short": "Malachar", "skills": [0],
		"about": "The old fox. Feints at one flag, takes another, strikes from three sides or sends riders behind your back. Changes his plan when it bleeds.",
		"good": "Spreads over a wide land and holds many flags.", "bad": "His men come to the fight one by one."},
	"ozymar": {"name": "Ozymar the All-Seeing", "short": "Ozymar", "skills": [0, 1, 2, 7],
		"about": "Looks ahead every two seconds, compares plans by how they may end, and remembers which of them worked today.",
		"good": "Never makes the same mistake for long.", "bad": "Thinks more than strikes: changes orders on the march."},
	"kragmar": {"name": "Kragmar the Iron Fist", "short": "Kragmar", "skills": [0, 1, 2, 3, 7],
		"about": "One army, one fist. Gathers everybody, then falls on the weakest group nearby, riders from the side and bows behind.",
		"good": "Terrible when his whole army arrives.", "bad": "While he gathers, the flags are yours."},
	"thalassar": {"name": "Thalassar the Endless Tide", "short": "Thalassar", "skills": [0, 4, 5, 6],
		"about": "His men come like the sea, wave after wave. Nobody walks into a crowd he cannot match, and whoever is free helps in the nearest fight.",
		"good": "Nobody of his fights alone for long.", "bad": "Follows the fight and forgets far flags."},
	"thalassar2": {"name": "Thalassar the Endless Tide II", "short": "Thalassar II", "skills": [0, 4, 5, 6, 7],
		"about": "Older and wiser. The same waves, but small parties slip away to flags that nobody guards.",
		"good": "Fights together and still takes the land.", "bad": "His small parties are easy prey."},
}
const SIEGE := "In sieges Ozymar and Kragmar defend, and Thalassar always fights, by Malachar's plans."

static var _record := {}


## His banner in the way of a people; drawn by assets_src/ui/commanders.py.
static func face(people: String, key: String) -> Texture2D:
	var file := "res://ui/art/commanders/%s_%s.png" % [people, key]
	return load(file) if ResourceLoader.exists(file) else null


## Only the crest, for cloth in the battle; of the first commander if the key is not known.
static func crest(people: String, key: String) -> Texture2D:
	return face(people, (key if ALL.has(key) else FIRST) + "_mark")


## Battles one has won and lost against another; (0, 0) if they were never measured.
static func duels(key: String, other: String) -> Vector2i:
	if not _record:
		var file := "res://ui/pages/setup/commanders.json"
		if FileAccess.file_exists(file): _record = JSON.parse_string(FileAccess.get_file_as_string(file)).get("duels", {})
	var n: Array = _record.get(key, {}).get(other, [0, 0])
	return Vector2i(int(n[0]), int(n[1]))


## Won and lost against all others together.
static func total(key: String) -> Vector2i:
	var sum := Vector2i.ZERO
	for other: String in ALL:
		if other != key: sum += duels(key, other)
	return sum


## Place among all by the share of battles won, from 1; 0 without measurements.
static func place(key: String) -> int:
	if total(key) == Vector2i.ZERO: return 0
	return 1 + ALL.keys().filter(func(o: String) -> bool: return share(o) > share(key)).size()


static func share(key: String) -> float:
	var n := total(key)
	return float(n.x) / maxi(n.x + n.y, 1)
