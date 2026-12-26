class_name Saves
## Saved battles, one file each, as many as fit on the disk. A file holds a short description with a picture for the list, then the battle itself.
const AUTO := "auto.sav" # written when a battle is left; there is only one
const VERSION := 1
static var dir := "user://saves/"

## Writes a battle and returns the file name, "" if it did not work. `about` is what the list shows.
static func write(about: Dictionary, picture: Image, options: Dictionary, sim: PackedByteArray, look: Vector2, auto := false) -> String:
	DirAccess.make_dir_recursive_absolute(dir)
	var file := AUTO
	if not auto:
		var stamp := Time.get_datetime_string_from_system().replace(":", "-").replace("T", "_"); var n := 1
		file = stamp + ".sav"
		while FileAccess.file_exists(dir + file): n += 1; file = "%s_%d.sav" % [stamp, n]
	about = about.duplicate(); about.version = VERSION; about.at = Time.get_unix_time_from_system(); about.auto = auto
	if picture:
		picture = picture.duplicate(); var h := 180; picture.resize(roundi(h * float(picture.get_width()) / picture.get_height()), h, Image.INTERPOLATE_LANCZOS)
		about.picture = picture.save_jpg_to_buffer(.85)
	# Under another name first, so that a crash never leaves half a file in place of a good one.
	var f := FileAccess.open(dir + file + ".part", FileAccess.WRITE)
	if not f: return ""
	f.store_var(about)
	f.store_var({"options": options, "size": sim.size(), "sim": sim.compress(FileAccess.COMPRESSION_ZSTD), "look": look})
	var bad := f.get_error() != OK
	f.close()
	if bad or DirAccess.rename_absolute(dir + file + ".part", dir + file) != OK: DirAccess.remove_absolute(dir + file + ".part"); return ""
	return file

## All saves, newest first: file, title, sides, state, at, auto, picture (JPEG).
static func list() -> Array[Dictionary]:
	var all: Array[Dictionary] = []
	for file in DirAccess.get_files_at(dir) if DirAccess.dir_exists_absolute(dir) else PackedStringArray():
		if not file.ends_with(".sav"): continue
		var f := FileAccess.open(dir + file, FileAccess.READ)
		var about: Variant = f.get_var() if f and f.get_length() > 8 else null
		if not about is Dictionary: about = {"title": "Damaged file", "sides": file, "state": "", "at": FileAccess.get_modified_time(dir + file), "bad": true}
		about.file = file; all.append(about)
	all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at > b.at)
	return all

static func newest() -> String:
	for s in list():
		if not s.has("bad"): return s.file
	return ""

## Options for a battle that goes on from the file; empty if it cannot be read.
static func read(file: String) -> Dictionary:
	var f := FileAccess.open(dir + file, FileAccess.READ)
	if not f or f.get_length() < 9: return {}
	f.get_var()
	var d: Variant = f.get_var() if f.get_position() < f.get_length() else null
	if not d is Dictionary or not d.has_all(["options", "size", "sim", "look"]) or not d.options is Dictionary: return {}
	var o: Dictionary = d.options.duplicate()
	o.saved = {"sim": (d.sim as PackedByteArray).decompress(d.size, FileAccess.COMPRESSION_ZSTD), "look": d.look}
	return o

static func remove(file: String) -> void: DirAccess.remove_absolute(dir + file)
