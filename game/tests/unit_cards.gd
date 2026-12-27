extends Node
## Photographs every unit for the unit cards (battle setup, gallery) with the models and shaders of the game itself.
## `-- cards <folder of ui/art/skins> [ids, all by default]`, run by scripts/unit_cards.sh
const Stage := preload("res://ui/pages/gallery/stage.gd")
const SIZE := Vector2i(400, 490)
const TEAM := {"H": "Blue", "E": "Green", "N": "Purple"}
const HAZE := {"H": Color(.20, .21, .27), "E": Color(.12, .19, .13), "N": Color(.08, .19, .15)}
## Point to look at, height of the picture in metres, turn in degrees, the clip if not the unit's first. Others: head and chest.
## Shields and long weapons would hide the face in a fighting stance, so their bearers stand at ease.
const BUST := [Vector3(0, 1.52, 0), 1.0, 18.]
const EASE := [Vector3(0, 1.52, 0), 1.15, 22., "u15_idle"]
const FRAME := {"U01": EASE, "U02": EASE, "U05": EASE, "U17": EASE, "U13": EASE, "U06": [Vector3(0, 1.52, 0), 1.2, -24.], "U07": [Vector3(0, 1.58, 0), 1.35, -28.],
	"U08": [Vector3(0, 1.75, .35), 2.5, 38.], "U14": [Vector3(0, 1.4, 0), 2.4, 24.], "U11": [Vector3(0, 5.6, 1.), 12.5, 40.], "U12": [Vector3(0, 1.60, 0), 1.1, 14.]}
const OWN := {"N-U17": [Vector3(0, 1.45, 0), 1.25, -50., "u15_idle"], "E-U14": [Vector3(0, 1.9, .3), 3.6, 40.], "E-U06": [Vector3(0, 1.55, 0), 1.4, 18.], "N-U12": [Vector3(0, 1.72, 0), 1.1, 14.], "N-U10": [Vector3(0, 1.66, 0), 1.2, 14.],
	"N-U11": [Vector3(0, 4.6, 1.), 13.5, 40.], "E-U11": [Vector3(0, 5.2, 2.), 13.5, 40.]}


func run(a: Array) -> void:
	var stage: Stage = Stage.new(SIZE * 2, false)
	add_child(stage)
	stage.set_process(false) # the camera is ours
	stage.run(true)
	stage._sun.rotation_degrees = Vector3(-38, -32, 0)
	stage._sun.light_energy = 1.15
	stage._camera.fov = 16
	var haze := FastNoiseLite.new()
	haze.frequency = .006
	for race: String in Assets.RACES:
		if race == "X": continue
		var units: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Assets.ROOT + "%s/units/meta.json" % Assets.RACES[race])).units
		var ground := _ground(haze, HAZE[race])
		for id: String in units:
			var kind := id.substr(2)
			if not id.begins_with(race + "-U") or kind.length() > 3 or a.size() > 1 and not id in (a[1] as String).split(","): continue
			stage.team = TEAM[race]
			stage.put({"id": id, "kind": "Units", "meta": units[id]})
			var f: Array = OWN.get(id, FRAME.get(kind, BUST))
			stage.clip = "stand" if stage.is_beast() else f[3] if f.size() > 3 else units[id].clips[0]
			stage._time = 0.
			stage._live(.3)
			var turn := deg_to_rad(f[2])
			var far: float = f[1] * .5 / tan(deg_to_rad(8.))
			stage._camera.near = .1
			stage._camera.far = far * 4.
			stage._camera.look_at_from_position(f[0] + Vector3(sin(turn), .05, cos(turn)) * far, f[0])
			for i in 4: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var man := stage.picture()
			man.convert(Image.FORMAT_RGBA8)
			var card := ground.duplicate() as Image
			card.blend_rect(man, Rect2i(Vector2i.ZERO, man.get_size()), Vector2i.ZERO)
			card.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
			card.convert(Image.FORMAT_RGB8)
			card.save_jpg("%s/%s/unit_%s.jpg" % [a[0], Assets.RACES[race], kind], .92)
	get_tree().quit()


## Dark mist in the people's colour.
func _ground(noise: FastNoiseLite, color: Color) -> Image:
	var img := Image.create(SIZE.x / 2, SIZE.y / 2, false, Image.FORMAT_RGBA8)
	for y in img.get_height():
		for x in img.get_width():
			var edge := Vector2(x, y).distance_to(Vector2(img.get_size()) * .5) / img.get_height()
			var c := color * clampf(.75 + noise.get_noise_2d(x, y) * .9 - edge * .5, .12, 1.)
			img.set_pixel(x, y, Color(c, 1))
	img.resize(SIZE.x * 2, SIZE.y * 2, Image.INTERPOLATE_CUBIC)
	return img
