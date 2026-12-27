extends TextureRect
## A lit ground with one model on it, seen from a camera that the mouse turns. Units move as they do in battle.

const Hands := preload("res://battle/view/hands.gd")
const TEAMS := {"Blue": Color(.050, .092, .200), "Red": Color(.250, .050, .042), "Green": Color(.03, .28, .05), "Purple": Color(.18, .02, .36)}
## In battle a blow carries the soldier; the same movement here: x, z, metres (SHOVE_DRAG of the simulation).
const SHOVE := {"hit_front": [0., -1., .8], "hit_head": [.25, -.97, .8], "hit_left": [-1., 0., .8], "hit_right": [1., 0., .8],
	"hit_back": [0., 1., .8], "knockdown": [0., -1., 2.4], "death_thrown": [0., -1., 3.]}
## Movements of a beast with bones of its own: group, caption, state of beast_view.gd, seconds until it begins again, speed.
const BEAST_MOVES := [["Move", "stand", BeastView.IDLE, 0., 0.], ["Move", "walk", BeastView.WALK, 0., 2.2],
	["Attack", "swing left", BeastView.ATTACK, 3., 0.], ["Attack", "swing right", BeastView.ATTACK + 1, 3., 0.],
	["Attack", "toss", BeastView.ATTACK + 2, 3., 0.], ["Attack", "stomp", BeastView.ATTACK + 3, 3., 0.],
	["Hit", "flinch", BeastView.HIT, 1.5, 0.], ["Hit", "knocked down", BeastView.DOWN, 3., 0.], ["Death", "death", BeastView.DEATH, 4., 0.]]

var item := {}
var lod := 0
var team := "Blue"
var state := "intact" # of a building or machine
var speed := 1.0
var clip := ""
var still := false    # does not turn by itself

var _screen := SubViewport.new()
var _camera := Camera3D.new()
var _sun := DirectionalLight3D.new()
var _ground := MeshInstance3D.new()
var _holder: Node3D
var _yaw := .5
var _pitch := .2
var _zoom := 1.0
var _box := AABB()
var _idle := 9.0
var _time := 0.0
var _libs := {}          # race -> UnitLibrary, our own so that the team colour is ours
var _man: MultiMesh      # a soldier of the crowd
var _meta := {}          # the clips of his people
var _beast: BeastView.Beast
var _sim: BattleSim      # only to give a beast flat ground to stand on
var _origin := Vector3.ZERO
var _castle: CastleView


func _init(pixels: Vector2i, ground := true) -> void:
	expand_mode = EXPAND_IGNORE_SIZE
	_screen.size = pixels
	_screen.own_world_3d = true
	_screen.transparent_bg = not ground
	_screen.msaa_3d = Viewport.MSAA_4X
	add_child(_screen)
	texture = _screen.get_texture()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(.16, .18, .22) if ground else Color(0, 0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(.72, .76, .86)
	env.ambient_light_energy = .85
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = env
	_screen.add_child(world)
	_sun.rotation_degrees = Vector3(-42, 35, 0)
	_sun.light_color = Color(1, .94, .84)
	_sun.light_energy = 1.5
	_sun.shadow_enabled = ground
	_screen.add_child(_sun)
	var back := DirectionalLight3D.new() # lifts the outline off the dark
	back.rotation_degrees = Vector3(-20, -140, 0)
	back.light_color = Color(.6, .7, 1)
	back.light_energy = .6
	_screen.add_child(back)
	var disc := CylinderMesh.new()
	disc.top_radius = 1.0
	disc.bottom_radius = 1.0
	disc.height = .02
	disc.radial_segments = 64
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(.24, .23, .19)
	soil.roughness = 1.0
	disc.material = soil
	_ground.mesh = disc
	_ground.visible = ground
	_screen.add_child(_ground)
	_camera.fov = 32
	_screen.add_child(_camera)


func picture() -> Image:
	return _screen.get_texture().get_image()


func run(on: bool) -> void:
	_screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED


## Puts an item on the ground; `keep_view` leaves the camera where it is.
func put(new_item: Dictionary, keep_view := false) -> void:
	if new_item.id != item.get("id", ""):
		clip = ""
		state = "intact"
	item = new_item
	if _holder:
		_screen.remove_child(_holder)
		_holder.queue_free()
	_holder = Node3D.new()
	_screen.add_child(_holder)
	_man = null
	_beast = null
	_castle = null
	_time = 0.0
	match item.kind:
		"Buildings", "Machines": _building()
		"Units": _unit()
		"Props": _model(null)
		"Weapons": _model(_flat_material())
		"Arms": _model(_arms_material())
	_box = _bounds(_holder)
	if not keep_view:
		_yaw = .5
		_pitch = .2 if item.kind != "Buildings" else .35
		_zoom = 1.0
	var flat := maxf(Vector2(_box.size.x, _box.size.z).length(), _box.size.y)
	_ground.scale = Vector3(maxf(flat * 1.1, 1.0), 1, maxf(flat * 1.1, 1.0))
	_ground.position = Vector3(0, minf(_box.position.y, 0.) - .012, 0)
	_sun.directional_shadow_max_distance = flat * 6.0 + 5.0
	_live(.001)
	_aim()


## [group, clip] of everything the unit on the ground can do.
func moves() -> Array:
	var out: Array = []
	if _beast:
		for m: Array in BEAST_MOVES: out.push_back([m[0], m[1]])
		return out
	if not _man: return out
	var about: Dictionary = item.meta
	var names: Array = about.get("clips", about.get("states", []))
	var attack := RegEx.create_from_string("attack|claw|spear_(high|low)|bow_(shoot|high|snap)|great_|maul|cast|fist_|ghost_(scream|wail|reach)|count_|slash|thrust|strike|swing|toss|stomp|dash")
	var hit := RegEx.create_from_string("hit|knock|flinch|stumble|rear_back")
	for n: String in names:
		if not _meta.clips.has(n): continue
		out.push_back(["Death" if "death" in n else "Hit" if hit.search(n) else "Attack" if attack.search(n) else "Move", n])
	return out


func play(name: String) -> void:
	clip = name
	_time = 0.0


func set_team(name: String) -> void:
	team = name
	put(item, true)


func set_state(name: String) -> void:
	state = name
	put(item, true)


## The piece breaks as in battle.
func smash() -> void:
	if not _castle: return
	if state == "rubble": set_state("intact")
	state = "rubble"
	_castle.shatter(0, Vector3(1.0, 1.0, _box.size.z), 8.0)
	for dust: CPUParticles3D in _castle.find_children("*", "CPUParticles3D", false, false): dust.mesh.material.albedo_color = Color(.55, .52, .5, .7) # its own is too bright under these lights


## Triangles of what is shown.
func triangles() -> int:
	var n := 0
	for m in _meshes(_holder):
		for s in m.get_surface_count():
			var a := m.surface_get_arrays(s)
			n += (a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX] else a[Mesh.ARRAY_VERTEX].size()) / 3
	return n


func size_of() -> Vector3:
	return _box.size


func is_beast() -> bool:
	return _beast != null


func _unit() -> void:
	var race: String = Assets.RACES[item.id[0]]
	if not _libs.has(race): _libs[race] = UnitLibrary.new(race)
	var lib: UnitLibrary = _libs[race]
	_meta = lib.meta
	if item.meta.has("rig"):
		if not _sim:
			_sim = BattleSim.new()
			_sim.setup_map("L01", 1, 0, 0)
			_origin = _sim.places().bases[0]
		_beast = BeastView.Beast.new()
		_beast.start(lib, 0, _sim)
		var holder := Node3D.new()
		holder.position = -_origin
		_holder.add_child(holder)
		holder.add_child(_beast.root)
		for m: MeshInstance3D in _beast.root.find_children("*", "MeshInstance3D", true, false):
			m.material_override.set_shader_parameter("team", TEAMS[team])
		if not _find_move(clip): clip = "stand"
		return
	_man = MultiMesh.new()
	_man.transform_format = MultiMesh.TRANSFORM_3D
	_man.use_custom_data = true
	_man.mesh = lib.mesh(item.id, lod)
	_man.instance_count = 1
	var men := MultiMeshInstance3D.new()
	men.multimesh = _man
	men.material_override = lib.look(item.id)
	men.material_override.set_shader_parameter("team_a", TEAMS[team])
	men.custom_aabb = AABB(Vector3(-20, -5, -20), Vector3(40, 30, 40))
	_holder.add_child(men)
	if not _meta.clips.has(clip):
		var all := moves()
		clip = all[0][1] if all else ""


func _find_move(name: String) -> Array:
	for m: Array in BEAST_MOVES:
		if m[1] == name: return m
	return []


func _building() -> void:
	_castle = CastleView.new()
	_castle.team = TEAMS[team]
	_holder.add_child(_castle)
	_castle.add_piece(item.id, Vector3.ZERO)
	var letter: String = item.id[0]
	if item.kind == "Machines" and letter != "X": # engines of a people have their own textures
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/building.gdshader")
		for k: Array in [["atlas", "atlas_"], ["bumps", "normal_"], ["glow", "glow_"]]: m.set_shader_parameter(k[0], load(Assets.dir(letter + "-S") + k[1] + letter + ".png"))
		for mesh: MeshInstance3D in _castle.find_children("*", "MeshInstance3D", true, false): mesh.material_override = m
	_castle.set_state(0, state)


func _model(material: Material) -> void:
	var n: Node3D = (load(item.file) as PackedScene).instantiate()
	_holder.add_child(n)
	if material:
		for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false): m.material_override = material
	for side: Array in [["hand_r", -.18], ["arm_r", -.18], ["hand_l", .18], ["arm_l", .18]]: # the parts of a pair lie on each other
		var part: Node3D = n.find_child(side[0], true, false)
		if part: part.position.x += side[1]


func _people_atlas() -> Texture2D:
	var letter: String = item.id[0]
	return load("%s%s/units/atlas.png" % [Assets.ROOT, Assets.RACES[letter if letter != "X" else "H"]])


func _flat_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/beast.gdshader")
	m.set_shader_parameter("atlas", _people_atlas())
	m.set_shader_parameter("team", TEAMS[team])
	return m


## The surfaces of the player's own arms, without the trick that draws them in front of everything.
func _arms_material() -> ShaderMaterial:
	var s := Shader.new()
	s.code = Hands.SHADER.replace("POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0); POSITION.z = mix(POSITION.w, POSITION.z, 0.25);", "")
	var grain := NoiseTexture2D.new()
	grain.seamless = true
	grain.noise = FastNoiseLite.new()
	grain.noise.frequency = .03
	var m := ShaderMaterial.new()
	m.shader = s
	m.set_shader_parameter("grain", grain)
	m.set_shader_parameter("atlas", _people_atlas())
	var dir: String = item.file.get_base_dir().get_base_dir() + "/units/" # the unit's own picture: that of its people's beasts, or of their kit
	if ResourceLoader.exists(dir + "beasts.png"):
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "meta.json"))
		var kit: bool = meta.units.get(item.file.get_file().get_basename().trim_suffix("-arms"), {}).get("kit", false)
		m.set_shader_parameter("beasts", load(dir + ("kit.png" if kit else "beasts.png")))
	m.set_shader_parameter("team", TEAMS[team])
	return m


static func _meshes(root: Node) -> Array[Mesh]:
	var out: Array[Mesh] = []
	if not root: return out
	for n: Node in root.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree(): continue
		if n is MeshInstance3D and n.mesh: out.push_back(n.mesh)
		elif n is MultiMeshInstance3D: out.push_back(n.multimesh.mesh)
	return out


static func _bounds(root: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for n: Node in root.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree(): continue
		var box: AABB
		if n is MeshInstance3D and n.mesh: box = root.global_transform.affine_inverse() * n.global_transform * n.mesh.get_aabb()
		elif n is MultiMeshInstance3D: box = n.multimesh.mesh.get_aabb()
		else: continue
		if n.get_parent() is Skeleton3D: box = n.mesh.get_aabb() # a beast stands at the origin
		out = box if first else out.merge(box)
		first = false
	return out if not first else AABB(Vector3(-1, 0, -1), Vector3(2, 2, 2))


func _aim() -> void:
	var centre := _box.get_center()
	var radius := maxf(_box.size.length() * .5, .1)
	var far := radius / sin(deg_to_rad(_camera.fov) * .5) * .92 * _zoom
	_camera.position = centre + Vector3(sin(_yaw) * cos(_pitch), sin(_pitch), cos(_yaw) * cos(_pitch)) * far
	_camera.look_at_from_position(_camera.position, centre)
	_camera.near = maxf(far * .02, .02)
	_camera.far = far * 8.0 + 50.0


func _live(delta: float) -> void:
	_time += delta * speed
	if _man and _meta.clips.has(clip):
		var c: Dictionary = _meta.clips[clip]
		var t := _time
		if not c.loop: t = fmod(t, c.frames / UnitLibrary.FPS + 1.0) # a moment's rest, then again
		var frame := int(t * UnitLibrary.FPS) % int(c.frames) if c.loop else mini(int(t * UnitLibrary.FPS), int(c.frames) - 1)
		_man.set_instance_custom_data(0, Color(c.start + frame, 0, 0, 0))
		var push: Array = SHOVE.get(RegEx.create_from_string("^u\\d+b?_").sub(clip, ""), [0., 0., 0.])
		var far: float = push[2] * (1.0 - exp(-5.0 * t))
		_man.set_instance_transform(0, Transform3D(Basis.IDENTITY, Vector3(push[0] * far, 0, push[1] * far)))
	if _beast:
		var m := _find_move(clip)
		var t: float = fmod(_time, m[3]) if m[3] > 0. else _time
		_beast.live(_origin, 0.0, m[2], t, Vector3(0, 0, m[4]), delta * speed)


func _process(delta: float) -> void:
	if not is_visible_in_tree() or not _holder: return
	_live(delta)
	_idle += delta
	if not still and _idle > 4.0: _yaw += delta * .25
	_aim()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT):
		_yaw -= event.relative.x * .008
		_pitch = clampf(_pitch + event.relative.y * .006, -.15, 1.4)
		_idle = 0.0
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_zoom = clampf(_zoom * (.88 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.14), .25, 3.0)
		_idle = 0.0
		accept_event()
