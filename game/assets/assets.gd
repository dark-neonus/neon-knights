class_name Assets
## Where a file lies follows from its ID: the first letter is the people, the next its kind. H-B01 is human/buildings/H-B01.glb.
## The same rule stands in assets_src/base/places.py and viewer/index.html.
const ROOT := "res://assets/"
const RACES := {"H": "human", "E": "elf", "N": "necropolis", "X": "shared"}
const KINDS := {"U": "units", "W": "units", "B": "buildings", "D": "buildings", "S": "machines", "P": "props", "T": "music", "V": "voices", "F": "effects"}

## Folder of an ID, with a slash at the end.
static func dir(id: String) -> String: return "%s%s/%s/" % [ROOT, RACES[id[0]], KINDS[id[2]]]
static func model(id: String) -> String: return dir(id) + id + ".glb"
static func sound(id: String) -> String: return dir(id) + id + ".ogg"
## Close-up of arms or a weapon for the player's own hands.
static func arms(id: String) -> String: return "%s%s/arms/%s.glb" % [ROOT, RACES[id[0]], id]
## List of all "buildings", "machines" or "audio".
static func list(what: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string("%sshared/%s.json" % [ROOT, what]))
