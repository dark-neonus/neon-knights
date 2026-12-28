extends Control
## The one picture of the battle to come: the land in its weather, the player's soldier on the left against the enemy's hero on the right.
const Kit := preload("res://ui/kit/kit.gd")
static var _libs := {} # race -> UnitLibrary

var _land := TextureRect.new()
var _past := TextureRect.new() # the picture before, fading away
var _screen := SubViewport.new()
var _sun := DirectionalLight3D.new()
var _env := Environment.new()
var _figures: Array[MultiMeshInstance3D] = []
var _clips := [{}, {}]
var _names := ["", ""]
var _race := "human"
var _file := ""
var _time := 0.0

func _init(big: Vector2) -> void:
	size = big; mouse_filter = MOUSE_FILTER_IGNORE; clip_contents = true
	for t: TextureRect in [_land, _past]:
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED; t.size = big; t.mouse_filter = MOUSE_FILTER_IGNORE; add_child(t)
	_screen.size = Vector2i(big * 1.5); _screen.transparent_bg = true; _screen.own_world_3d = true; _screen.msaa_3d = Viewport.MSAA_4X; add_child(_screen)
	_env.background_mode = Environment.BG_COLOR; _env.background_color = Color(0, 0, 0, 0); _env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	var world := WorldEnvironment.new(); world.environment = _env; _screen.add_child(world)
	_sun.rotation_degrees = Vector3(-38, 28, 0); _screen.add_child(_sun)
	var cam := Camera3D.new(); cam.fov = 26; cam.position = Vector3(0, 1.25, 5.6); cam.rotation_degrees.x = -2.5; _screen.add_child(cam)
	for i in 2:
		var m := MultiMesh.new(); m.mesh = BoxMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_custom_data = true; m.instance_count = 1
		var turn := deg_to_rad(38.0 if i == 0 else -38.0) # half towards each other, half towards us
		m.set_instance_transform(0, Transform3D(Basis(Vector3.UP, turn), Vector3(-2.15 if i == 0 else 2.15, 0, 0)))
		var f := MultiMeshInstance3D.new(); f.multimesh = m; f.custom_aabb = AABB(Vector3(-5, -1, -3), Vector3(10, 5, 6)); _figures.append(f); _screen.add_child(f)
	var men := TextureRect.new(); men.texture = _screen.get_texture(); men.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; men.size = big; men.mouse_filter = MOUSE_FILTER_IGNORE; add_child(men)
	var front := Control.new(); front.size = big; front.mouse_filter = MOUSE_FILTER_IGNORE; front.draw.connect(_front.bind(front)); add_child(front)

func display(o: Dictionary) -> void:
	_race = o.race
	var file := "res://ui/art/previews/%s_%s%s.jpg" % [o.map, o.weather, "" if not o.map.left(3) in ["L03", "L04", "L05", "L06"] else "_" + (o.race if o.map.ends_with("D") else o.enemy_race)]
	if file != _file and ResourceLoader.exists(file):
		_file = file; _past.texture = _land.texture; _past.modulate.a = 1.0; _land.texture = load(file)
	_figure(0, o.race, o.unit); _figure(1, o.enemy_race, "U12")
	var w := WeatherPresets.flat(o.weather); var c: Color = w.sun; var dark: float = 1.0 - clampf(w.horizon.get_luminance() * 1.7, 0.0, 1.0)
	_sun.light_color = c.lerp(Color.WHITE, .35); _sun.light_energy = lerpf(1.5, .75, dark)
	_env.ambient_light_color = Color.WHITE.lerp(w.horizon / maxf(w.horizon.get_luminance(), .05), .4); _env.ambient_light_energy = lerpf(.75, .4, dark)
	for f: Control in get_children().filter(func(n: Node) -> bool: return n is Control): f.queue_redraw()

func _figure(i: int, race: String, unit: String) -> void:
	if not _libs.has(race): _libs[race] = UnitLibrary.new(race)
	var lib: UnitLibrary = _libs[race]; var id := lib.id_of(UnitGroups.kind_of(unit))
	_names[i] = lib.meta.units[id].name
	var states: Array = lib.meta.units[id].get("states", UnitLibrary.STATES.get(id, ["idle"]))
	_clips[i] = lib.meta.clips[states[0]]
	_figures[i].multimesh.mesh = lib.mesh(id, 0); _figures[i].material_override = lib.look(id)

func _process(delta: float) -> void:
	var on := is_visible_in_tree()
	_screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	if not on: return
	_time += delta; _past.modulate.a = maxf(_past.modulate.a - delta * 2.5, 0.0)
	for i in 2:
		if _clips[i]: _figures[i].multimesh.set_instance_custom_data(0, Color(_clips[i].start + int(_time * UnitLibrary.FPS + i * 17) % int(_clips[i].frames), i, 0, 0))

func _front(c: Control) -> void:
	var light: Color = Kit.skin(_race).light
	Kit.text(c, Kit.title, Vector2(24, size.y - 18), _names[0], 28, light, Kit.LEFT, 8)
	Kit.text(c, Kit.title, Vector2(size.x - 24, size.y - 18), _names[1], 28, light, Kit.RIGHT, 8)
	Kit.text(c, Kit.title, Vector2(size.x / 2, size.y - 18), "against", 22, light, Kit.CENTER, 8)
	c.draw_rect(Rect2(Vector2.ZERO, size).grow(-3), Color(.08, .055, .04), false, 6); c.draw_rect(Rect2(Vector2.ZERO, size).grow(-7), Color(light, .55), false, 2)
