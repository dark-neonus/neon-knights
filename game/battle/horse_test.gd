extends Node3D
## Renders the icon of the ghost horse for each race: `res://battle/horse_test.tscn -- <folder>`.
func _ready() -> void:
	var v := SubViewport.new(); v.size = Vector2i(512, 512); v.transparent_bg = true; v.own_world_3d = true; v.msaa_3d = Viewport.MSAA_4X; v.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(v)
	var cam := Camera3D.new(); cam.fov = 28; v.add_child(cam); cam.look_at_from_position(Vector3(-2.6, -.35, -2.2), Vector3(0, -.76, -1.02))
	for race: String in GhostHorse.COLOURS:
		var h := GhostHorse.new(race); v.add_child(h)
		for i in 40: h.ride(.05, true, Vector3.ZERO, 0, 7.0); await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := v.get_texture().get_image(); im.convert(Image.FORMAT_RGBA8)
		for y in 512: for x in 512:
			var c := im.get_pixel(x, y); im.set_pixel(x, y, Color(minf(c.r * 1.5 + .05, 1), minf(c.g * 1.5 + .05, 1), minf(c.b * 1.5 + .05, 1), minf(c.a * 1.7, 1) * smoothstep(222.0, 200.0, Vector2(x - 256, y - 256).length())))
		im.resize(160, 160, Image.INTERPOLATE_LANCZOS); im.save_png("%s/%s.png" % [OS.get_cmdline_user_args()[0], race]); h.queue_free()
	get_tree().quit()
