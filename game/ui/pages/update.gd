extends Control
## The sheet about a newer version, over the title page: nothing behind it can be pressed, so no battle starts during a download.

const Kit := preload("res://ui/kit/kit.gd")

static func open(page: Control) -> void:
	var p := Control.new()
	page.stage.add_child(p)
	p.size = Vector2(1920, 1080)
	p.mouse_filter = MOUSE_FILTER_STOP
	p.draw.connect(func() -> void: p.draw_rect(Rect2(-2000, -2000, 6000, 6000), Color(0, 0, 0, .65)))
	var sheet: Control = page._board(Rect2(510, 100, 900, 760))
	sheet.reparent(p)
	sheet.write("Version %s is ready" % Updater.version, Vector2(80, 48), 42, Kit.title)
	var notes := RichTextLabel.new() # plain text, scrolls
	notes.add_theme_font_override("normal_font", Kit.body)
	notes.add_theme_font_size_override("normal_font_size", 22)
	notes.add_theme_color_override("default_color", Kit.skin(page.race).ink)
	notes.text = Updater.notes.replace("### ", "")
	page._put(notes, Vector2(80, 130), sheet)
	notes.size = Vector2(740, 440)
	var line: Label = sheet.write("", Vector2(80, 590), 26, Kit.bold)
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.visible = false
	page._put(bar, Vector2(80, 630), sheet)
	bar.size = Vector2(740, 18)
	var go: Button
	if Updater.can_install() and not Updater._files.is_empty():
		go = page._button("sign", "Update", Rect2(1000, 860, 320, 107), Callable(), 32)
		go.reparent(p)
	elif Updater.root == "": line.text = "This copy runs from the source folder: git pull"
	else: line.text = "Get the new full package: " + Updater.PAGE.trim_prefix("https://")
	if not go: line.add_theme_font_size_override("font_size", 20)
	var back: Button = page._button("sign", "Later", Rect2(600, 860, 320, 107), Callable(), 32)
	back.reparent(p)
	var show_state := func() -> void:
		bar.visible = Updater.state == "loading"
		bar.value = 100.0 * Updater.done / maxi(Updater.total, 1)
		if Updater.state == "loading": line.text = "%d of %d MB" % [Updater.done >> 20, Updater.total >> 20]
		elif Updater.state == "failed": line.text = Updater.error
	Updater.changed.connect(show_state)
	p.tree_exiting.connect(func() -> void: Updater.changed.disconnect(show_state))
	back.pressed.connect(func() -> void:
		Updater.cancel()
		p.queue_free())
	if go:
		go.pressed.connect(func() -> void:
			go.disabled = true
			back.caption = "Cancel"
			back.queue_redraw()
			if await Updater.install(): Updater.restart()
			elif is_instance_valid(go): go.disabled = false)
	page._focus(go if go else back)
