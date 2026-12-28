extends SceneTree
## Writes the licences of the engine and of what it is made of: godot --headless -s this.gd -- <file>.

func _init() -> void:
	var f := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	f.store_line(Engine.get_license_text())
	for part: Dictionary in Engine.get_copyright_info():
		f.store_line("\n" + part.name)
		for p: Dictionary in part.parts: f.store_line("  %s (%s)" % [", ".join(p.copyright), p.license])
	var texts := Engine.get_license_info()
	for n: String in texts: f.store_line("\n== %s ==\n%s" % [n, texts[n]])
	quit()
