extends Node
## The game updates itself from the latest release on GitHub (autoload "Updater"; see docs/RELEASING.md).
## An installed copy is <root>/neon-knights.sh (.bat on Windows), <root>/current and <root>/versions/<x.y.z>/. A new version is put beside the old one,
## checked, and only then named in `current`; the launcher goes back to `previous` if the new one never reaches the menu.
## Tests only: `-- update-url=http://127.0.0.1:port update-root=<folder> update-as=<x.y.z> update-test`.

signal changed

const API := "https://api.github.com/repos/dark-neonus/neon-knights/releases/latest"
const FILES_FROM := "https://github.com/dark-neonus/neon-knights/releases/download/" # nothing else is downloaded
const PAGE := "https://github.com/dark-neonus/neon-knights/releases/latest"
const PACKS := ["assets.pck"]   # loaded beside the main pack
const HOPS := 4                  # redirects followed, all over HTTPS

var state := "quiet"             # quiet, ready, loading, failed
var version := ""                # the newer one
var notes := ""
var error := ""
var done := 0                    # bytes
var total := 1
var local := ""                  # test server in place of GitHub
var root := ""                   # of the installed copy; empty: run from the source folder, never touched
var mine := ""
var _files: Array = []
var _urls := {}
var _web: HTTPRequest
var _run := 0                    # raised by cancel: an older download stops


func _init() -> void:
	var here := OS.get_executable_path().get_base_dir()
	for pack: String in PACKS:
		if FileAccess.file_exists(here.path_join(pack)): ProjectSettings.load_resource_pack(here.path_join(pack), false)
	if here.get_base_dir().get_file() == "versions" and FileAccess.file_exists(here.get_base_dir().get_base_dir().path_join("current")):
		root = here.get_base_dir().get_base_dir()


func _ready() -> void:
	mine = str(ProjectSettings.get_setting("application/config/version"))
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("update-url=http://127.0.0.1:"): local = a.substr(11)
		elif a.begins_with("update-root="): root = a.substr(12)
		elif a.begins_with("update-as="): mine = a.substr(10)
	if local == "" and root != "" and "update-root=" + root in args: root = "" # only with a test server
	if "update-test" in args: _test.call_deferred()
	else:
		_prove.call_deferred()
		if args.is_empty() or local != "":
			Settings.load()
			if Settings.updates: check()


## The new version has reached the menu: the launcher need not go back.
func _prove() -> void:
	if root == "": return
	await get_tree().create_timer(1.0).timeout
	for f in ["unproven", "tried"]: DirAccess.remove_absolute(root.path_join(f))


## All that differs between systems. `install`: "folder" swaps version folders.
## Windows: same folders, a .bat launcher; a running .exe or .dll cannot be overwritten, and nothing here overwrites one:
## the new version is written beside, and the launcher takes it at the next start.
## Android: download the APK and hand it to the system installer; it must be signed with the same key, and the player consents.
## Web: the server has the new build, reload the page.
static func platform() -> Dictionary:
	if OS.get_name() == "Linux" and Engine.get_architecture_name() == "x86_64": return {"key": "linux-x86_64", "install": "folder", "bin": "neon-knights.x86_64"}
	if OS.get_name() == "Windows" and Engine.get_architecture_name() == "x86_64": return {"key": "windows-x86_64", "install": "folder", "bin": "neon-knights.exe"}
	return {"key": "", "install": ""}


static func parse(v: String) -> Array:
	var p := v.trim_prefix("v").split(".")
	if p.size() != 3 or not (p[0].is_valid_int() and p[1].is_valid_int() and p[2].is_valid_int()): return []
	return [int(p[0]), int(p[1]), int(p[2])]


static func newer(a: String, b: String) -> bool:
	var x := parse(a)
	var y := parse(b)
	return not x.is_empty() and not y.is_empty() and x > y


static func safe_name(n: String) -> bool:
	return n != "" and not n.begins_with(".") and n.is_valid_filename() and not ("/" in n or "\\" in n or ".." in n)


func can_install() -> bool: return root != "" and platform().install == "folder"


func _allowed(url: String, first: bool) -> bool:
	if local != "": return url.begins_with(local + "/")
	if first: return url == API or url.begins_with(FILES_FROM)
	return url.begins_with("https://") # GitHub sends downloads on to its own file servers


## GET; to memory, or to a file. Null on any trouble.
func _get_url(url: String, file := "") -> Variant:
	var first := true
	for hop in HOPS:
		if not _allowed(url, first): return null
		_web = HTTPRequest.new()
		_web.max_redirects = 0
		_web.use_threads = true
		_web.timeout = 0.0 if file else 10.0
		_web.download_file = file
		add_child(_web)
		if _web.request(url, ["User-Agent: neon-knights"]) != OK: _web.queue_free(); return null
		var r: Array = await _web.request_completed
		_web.queue_free()
		if r[1] in [301, 302, 303, 307, 308]:
			url = ""
			for h: String in r[2]:
				if h.to_lower().begins_with("location:"): url = h.substr(9).strip_edges()
			first = false
			continue
		return r[3] if r[0] == HTTPRequest.RESULT_SUCCESS and r[1] == 200 else null
	return null


func _json(url: String) -> Dictionary:
	var body: Variant = await _get_url(url)
	if body == null: return {}
	var j := JSON.new()
	return j.data if j.parse(body.get_string_from_utf8()) == OK and j.data is Dictionary else {}


## Once at the start, in the background; says nothing when offline or when something is odd.
func check() -> void:
	var release := await _json(local + "/latest" if local else API)
	_urls.clear()
	for a: Variant in release.get("assets", []):
		if a is Dictionary: _urls[str(a.get("name"))] = str(a.get("browser_download_url"))
	if not _urls.has("latest.json"):
		changed.emit()
		return
	var about := await _json(_urls["latest.json"])
	if not newer(str(about.get("version")), mine):
		changed.emit()
		return
	version = str(about.version).trim_prefix("v")
	notes = str(about.get("notes", ""))
	var p: Dictionary = about.get("platforms", {}).get(platform().key, {})
	_files = p.get("files", [])
	if newer(str(about.get("minimum", "0.0.0")), mine): _files = [] # too old to be updated in place
	for f: Variant in _files: # parts that did not change stay with the release they came with
		if f is Dictionary and local == "" and not _urls.has(str(f.get("asset"))) and not parse(str(f.get("from"))).is_empty() and safe_name(str(f.get("asset"))):
			_urls[str(f.asset)] = FILES_FROM + str(f.from) + "/" + str(f.asset)
	for f: Variant in _files:
		if not (f is Dictionary and safe_name(str(f.get("name"))) and _urls.has(str(f.get("asset"))) and int(f.get("size", 0)) > 0 and str(f.get("sha256")).length() == 64):
			_files = []
			break
	state = "ready"
	changed.emit()


## Slow work (hashes, copies) off the main thread.
func _off(work: Callable) -> Variant:
	var t := Thread.new()
	t.start(work)
	while t.is_alive(): await get_tree().process_frame
	return t.wait_to_finish()


## Downloads into versions/<new>.part; what has not changed is copied from the running version. True when the new one is named in `current`.
func install() -> bool:
	if not can_install() or _files.is_empty() or state == "loading": return false
	_run += 1
	var run := _run
	state = "loading"
	done = 0
	total = 0
	for f: Dictionary in _files: total += int(f.size)
	var old := root.path_join("versions").path_join(FileAccess.get_file_as_string(root.path_join("current")).strip_edges())
	var part := root.path_join("versions").path_join(version + ".part")
	var fresh := root.path_join("versions").path_join(version)
	_remove(part)
	if DirAccess.make_dir_recursive_absolute(part) != OK: return _fail("Cannot write into the game folder.")
	var got := 0
	for f: Dictionary in _files:
		var to := part.path_join(f.name)
		var kept: String = old.path_join(f.name)
		var same: bool = FileAccess.file_exists(kept) and await _off(func() -> bool: return FileAccess.get_sha256(kept) == f.sha256)
		if run != _run: return false
		if same:
			if await _off(func() -> int: return DirAccess.copy_absolute(kept, to)) != OK: return _fail("Cannot write into the game folder.")
		else:
			var tick := func() -> void:
				if is_instance_valid(_web): done = got + _web.get_downloaded_bytes()
				changed.emit()
			get_tree().process_frame.connect(tick)
			var ok: Variant = await _get_url(_urls[f.asset], to)
			get_tree().process_frame.disconnect(tick)
			if run != _run: return false
			if ok == null: return _fail("The download broke off.")
		var right := same and FileAccess.get_size(to) == int(f.size) # a copy of what was just checked is not hashed again
		if not same: right = await _off(func() -> bool: return FileAccess.get_size(to) == int(f.size) and FileAccess.get_sha256(to) == f.sha256)
		if run != _run: return false
		if not right: return _fail("The downloaded files are damaged.")
		if f.name == platform().bin and OS.get_name() != "Windows": FileAccess.set_unix_permissions(to, 0x1ed) # rwxr-xr-x
		got += int(f.size)
		done = got
	_write(part.path_join("files.json"), JSON.stringify(_files))
	var was := old.get_file()
	if fresh == old: return _fail("This version is already here.")
	_remove(fresh)
	if not await _rename(part, fresh): return _fail("Cannot write into the game folder.")
	_write(root.path_join("previous"), was)
	DirAccess.remove_absolute(root.path_join("tried"))
	_write(root.path_join("unproven"), version)
	_write(root.path_join("current.new"), version)
	if DirAccess.rename_absolute(root.path_join("current.new"), root.path_join("current")) != OK: return _fail("Cannot write into the game folder.")
	for d in DirAccess.get_directories_at(root.path_join("versions")): # keep the new one and the one before it
		if not d in [was, version]: _remove(root.path_join("versions").path_join(d))
	return true


func cancel() -> void:
	if state != "loading": return
	_run += 1
	if is_instance_valid(_web):
		_web.cancel_request()
		_web.request_completed.emit(HTTPRequest.RESULT_REQUEST_FAILED, 0, PackedStringArray(), PackedByteArray())
	state = "ready"


## The launcher sees that `current` has changed and starts the new version.
func restart() -> void:
	get_tree().quit()


func _fail(why: String) -> bool:
	error = why
	state = "failed"
	_remove(root.path_join("versions").path_join(version + ".part"))
	changed.emit()
	return false


static func _write(file: String, text: String) -> void:
	var f := FileAccess.open(file, FileAccess.WRITE)
	if f: f.store_string(text)


## On Windows a virus scanner may hold the freshly written files for a moment.
func _rename(from: String, to: String) -> bool:
	for i in 10:
		if DirAccess.rename_absolute(from, to) == OK: return true
		await get_tree().create_timer(0.5).timeout
	return false


## A version folder holds plain files only.
static func _remove(dir: String) -> void:
	if not DirAccess.dir_exists_absolute(dir): return
	for f in DirAccess.get_files_at(dir): DirAccess.remove_absolute(dir.path_join(f))
	DirAccess.remove_absolute(dir)


func _test() -> void:
	await check()
	var ok := false
	if state == "ready" and can_install(): ok = await install()
	print("UPDATE state=%s version=%s installed=%s %s" % [state, version, ok, error])
	get_tree().quit()
