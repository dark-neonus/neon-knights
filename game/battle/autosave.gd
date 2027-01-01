class_name Autosave extends Node
## Saves the battle by itself every few minutes (Settings.autosave), into ten files of which the oldest is written over.
## Only copying the battle happens in the game's own time; writing it down, packing and the picture are done beside it.

var _b: Battle
var _wait := 0.0
var _busy := false       # a battle has been copied and is being written down
var _picture: Image
var _seen := false       # the picture has come, or will not
var _about := {}
var _look := Vector2.ZERO
var _task := -1
var _told := false       # that it does not work
static var _wrote := ""  # what the thread gave back

var _names: GDScript = load("res://ui/pages/menu.gd") # Battle.about asks it for names; loaded with the battle, not in the middle of it

func _init(b: Battle) -> void: _b = b

func _process(dt: float) -> void:
	if _busy: _go_on(); return
	if Settings.autosave <= 0 or _b._ended: _wait = 0.0; return
	_wait += dt
	if _wait >= Settings.autosave: start()

## Copies the battle now. False if it cannot be saved or the last one is still being written.
func start() -> bool:
	_wait = 0.0
	if _busy or _b._ended or _b._match.is_empty(): return false
	_about = _b.about(); _look = Vector2(_b.player.yaw, _b.player.pitch); _picture = null; _seen = false; _busy = true
	_b.sim.begin_save(); _photograph()
	return true

## The picture is fetched from the card without waiting for it.
func _photograph() -> void:
	var rd := RenderingServer.get_rendering_device(); var tex := get_viewport().get_texture()
	var on_card := RenderingServer.texture_get_rd_texture(tex.get_rid()) if rd else RID()
	if not on_card.is_valid() or rd.texture_get_format(on_card).format != RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM:
		_picture = tex.get_image(); _seen = true; return
	var form := rd.texture_get_format(on_card); var size := Vector2i(form.width, form.height) # the texture itself may tell the size of the stage instead
	var me: WeakRef = weakref(self)
	var got := func(data: PackedByteArray) -> void:
		var it: Autosave = me.get_ref()
		if not it: return
		if data.size() == size.x * size.y * 4: it._picture = Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, data)
		it._seen = true
	if rd.texture_get_data_async(on_card, 0, got) != OK: _seen = true

func _go_on() -> void:
	if _task < 0:
		if not _seen: return
		var sim: PackedByteArray = _b.sim.take_save()
		if sim.is_empty(): return
		_wrote = ""
		var about := _about; var picture := _picture; var options := _b.options.duplicate(true); var look := _look
		_task = WorkerThreadPool.add_task(func() -> void: _wrote = Saves.write(about, picture, options, sim, look, Saves.oldest_slot()), false, "autosave")
		_picture = null
	elif WorkerThreadPool.is_task_completed(_task): _finish()

func _finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task); _task = -1
		if _wrote == "" and not _told: _told = true; _b.hud.announce("The battle could not be saved by itself", 1)
	_busy = false

func _exit_tree() -> void:
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task); _task = -1
