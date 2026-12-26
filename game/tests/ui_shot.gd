extends SceneTree
## Pictures of a scene at any exact size, whatever the monitor allows:
##   scripts/turn.sh tools/godot/godot --path game -s ui/shot.gd -- scene=hud size=2560x1440 shot=/tmp/a.png [options of demo.gd]


func _initialize() -> void:
	var scene := "hud"
	var size := Vector2i(1920, 1080)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("scene="): scene = a.get_slice("=", 1)
		if a.begins_with("size="): size = Vector2i(int(a.get_slice("=", 1).get_slice("x", 0)), int(a.get_slice("x", 1)))
	var view := SubViewport.new()
	view.size = size
	# Same scaling as Kit.fit() gives a window of this size.
	var k := minf(size.x / 1920., size.y / 1080.)
	view.size_2d_override = Vector2i((Vector2(size) / k).round())
	view.size_2d_override_stretch = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	await process_frame
	var node: Node = load("res://ui/%s/%s.tscn" % ["hud" if scene == "hud" else "pages", scene]).instantiate()
	view.add_child(node)
	node.add_child(load("res://tests/ui_demo.gd").new())
