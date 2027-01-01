extends RefCounted
## Everything the gallery can show, found by itself from the lists of the game, so new assets appear without code.
## An item: {id, name, kind, people (letter of Assets.RACES), meta, and file or image}.

const KINDS := ["Units", "Weapons", "Arms", "Buildings", "Machines", "Props", "Maps", "Music", "Effects", "Voices"]
const PEOPLE := {"H": "Human", "E": "Elf", "N": "Necropolis", "X": "Shared"}
const PREVIEWS := "res://ui/art/previews/"


static func build() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var names := {} # id -> name, for the close-ups
	for letter: String in Assets.RACES:
		var folder: String = Assets.ROOT + Assets.RACES[letter] + "/units/"
		var meta: Dictionary = _json(folder + "meta.json")
		var seen := {}
		for part: String in ["units", "weapons"]:
			var all: Dictionary = meta.get(part, {})
			for id: String in all:
				var file: String = folder + id + ".glb"
				if ResourceLoader.exists(file):
					seen[id] = true
					_add(out, id, all[id].get("name", id), part.capitalize(), all[id], {"file": file})
					names[id] = all[id].get("name", id)
		for name in _files(folder):
			var id := name.get_basename()
			if name.ends_with(".glb") and id != "clips" and not id.ends_with("-rig") and not id.ends_with("-arms") and not seen.has(id):
				_add(out, id, {"X-P00": "Flag"}.get(id, names.get(id, id)), "Weapons" if id[2] == "W" else "Props", {}, {"file": folder + name})
	for letter: String in Assets.RACES: # the close-ups for the player's own hands; the game reads those in arms/ only
		var folder: String = Assets.ROOT + Assets.RACES[letter] + "/arms/"
		for name in _files(folder):
			var id := name.get_basename()
			if not name.ends_with(".glb"): continue
			var of := id.trim_suffix("-arms")
			_add(out, id, "%s, %s" % [names.get(of, of), "arms" if id.ends_with("-arms") else "close up"], "Arms", {}, {"file": folder + name})
	for list: String in ["buildings", "machines"]:
		var all: Dictionary = Assets.list(list)
		for id: String in all:
			if ResourceLoader.exists(Assets.model(id)): _add(out, id, all[id].name, list.capitalize(), all[id], {"file": Assets.model(id)})
	var props: Dictionary = _json(Assets.ROOT + "shared/props/meta.json")
	for id: String in props:
		if ResourceLoader.exists(Assets.model(id)): _add(out, id, props[id].name, "Props", props[id], {"file": Assets.model(id)})
	_maps(out)
	var audio: Dictionary = Assets.list("audio")
	for id: String in audio:
		if ResourceLoader.exists(Assets.sound(id)): _add(out, id, audio[id].name, audio[id].kind, audio[id], {"file": Assets.sound(id)})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var i := KINDS.find(a.kind) * 10 + "HENX".find(a.people)
		var j := KINDS.find(b.kind) * 10 + "HENX".find(b.people)
		return i < j or i == j and a.id.naturalnocasecmp_to(b.id) < 0)
	return out


## The pictures of the battlefields, as the setup page shows them: map_weather_hour[_people of the castle].
static func _maps(out: Array[Dictionary]) -> void:
	var pages: GDScript = load("res://ui/pages/menu.gd")
	var named := func(list: Array, id: String) -> String:
		for e: Array in list:
			if e[0] == id: return e[1]
		return id
	for name in _files(PREVIEWS):
		if not name.get_extension() in ["jpg", "png", "webp"]: continue
		var part := name.get_basename().split("_")
		if part.size() < 3: continue
		var people: String = part[3] if part.size() > 3 else ""
		var letter: String = {"human": "H", "elf": "E", "necropolis": "N"}.get(people, "X")
		var caption := "%s, %s" % [named.call(pages.MAPS, part[0]), named.call(pages.WEATHERS, part[1]).to_lower()]
		caption += {"day": "", "low": ", evening", "night": ", night"}.get(part[2], "")
		if people: caption += " (%s)" % people
		_add(out, name.get_basename(), caption, "Maps", {"source": "Rendered by the game"}, {"image": PREVIEWS + name}, letter)


static func _add(out: Array[Dictionary], id: String, name: String, kind: String, meta: Dictionary, more: Dictionary, people := "") -> void:
	var item := {"id": id, "name": name, "kind": kind, "people": people if people else id[0], "meta": meta}
	item.merge(more)
	out.push_back(item)


static func _files(folder: String) -> PackedStringArray:
	return ResourceLoader.list_directory(folder) if DirAccess.dir_exists_absolute(folder) else PackedStringArray()


static func _json(file: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(file)) if FileAccess.file_exists(file) else {}
