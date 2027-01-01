extends Node
## Renders the pictures of the setup page: every map in every weather at three times (day, low sun for dawn and dusk, night), castles in every race.
## `-- previews <folder> <maps> <weathers> [races]`, run by scripts/previews.sh
const SIZE := Vector2i(1100, 462)
const TIMES := {"day": 12.0, "low": 18.7, "night": 0.0} # picture -> hour it is taken at

func run(a: Array) -> void:
	var races: Array = Array((a[3] as String).split(",")) if a.size() > 3 else UnitLibrary.RACES.keys()
	for map: String in (a[1] as String).split(","):
		for race: String in races if map in preload("res://ui/pages/menu.gd").CASTLES else ["human"]: await _map(a[0], map, race, (a[2] as String).split(","))
	get_tree().quit()

func _map(dir: String, map: String, race: String, weathers: PackedStringArray) -> void:
	var screen := SubViewport.new(); screen.size = SIZE; screen.msaa_3d = Viewport.MSAA_4X; screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(screen)
	var sim := BattleSim.new(); var kind := UnitLibrary.RACES.keys().find(race)
	sim.setup_map(map, 7, kind, kind)
	var view := WorldView.new(); view.build(sim, {map = map, weather = weathers[0], quality = 2, seed = 7, races = [race, race]}); view.blend_time = 0; screen.add_child(view)
	var cam := Camera3D.new(); cam.far = 4000; cam.fov = 48; screen.add_child(cam)
	var s := sim.map_size(); var mid := Vector3(s / 2, sim.height(s / 2, s / 2), s / 2); var at := mid; var to := mid
	var forts: Array = sim.castles()
	if forts:
		var c: Dictionary = forts[-1]; var o := Vector3(c.front.x, 0, c.front.y); var l := Vector3(o.z, 0, -o.x); var h: float = c.half
		var like: String = map.replace("L05", "L03").replace("L06", "L03")
		var from: Vector3 = {"L03": o * (h + 150) + l * 70 + Vector3(0, 26, 0), "L03D": o * (h + 78) - l * 145 + Vector3(0, 74, 0), "L04": o * (h + 215) - l * 120 + Vector3(0, 60, 0)}[like]
		at = c.centre + from; to = c.centre + Vector3(0, {"L03": 26, "L03D": 30, "L04": 18}[like], 0)
		if map.begins_with("L05") or map.begins_with("L06"): at = c.centre + o * (h + 470) + l * 330 + Vector3(0, 330, 0); to = c.centre + o * 90 # from high up: the rock or the lake is the point
		at.y = maxf(at.y, sim.height(at.x, at.z) + 9)
	elif map == "L07": at = mid + Vector3(-s * .50, 190, s * .30); to = mid + Vector3(0, 0, 0) # into the gorge
	elif map == "L10": at = mid + Vector3(85, 75, 150); to = mid + Vector3(-10, 0, -20) # the ruins in their clearing
	else:
		at = mid + (Vector3(s * .10, s * .12, s * .46) if map == "L01" else Vector3(s * .16, s * .13, s * .56)); to = mid + Vector3(0, 8, -s * (.05 if map == "L01" else .02))
	cam.position = at; cam.look_at(to)
	for w in weathers:
		for time: String in TIMES:
			view.hour = TIMES[time]; view.set_weather(w)
			for i in 30: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var img := screen.get_texture().get_image()
			if time == "night": img.adjust_bcs(1.35, 1.0, 1.0) # dark ones stay readable beside bright paper
			img.save_webp("%s/%s_%s_%s%s.webp" % [dir, map, w, time, "_" + race if forts else ""], true, .78)
	screen.queue_free(); await get_tree().process_frame
