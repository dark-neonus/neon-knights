class_name Army extends Node3D
## Draws every soldier, arrow and flag of a running BattleSim.
const TEAMS := [Color(.10, .33, .85), Color(.78, .10, .10), Color(.75, .73, .68)] # own, enemy, nobody
const CHILL := {"human": Color(.45, .72, 1), "elf": Color(.12, .42, .08), "necropolis": Color(.42, .30, .62)} # what ice, vines and fear do to a man's colour
const FLAG := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D atlas : source_color;
uniform vec3 team : source_color;
void vertex() { float k = UV2.x * smoothstep(0.0, 1.2, abs(VERTEX.x) + abs(VERTEX.z)); VERTEX.z += k * 0.16 * sin(TIME * 4.0 - VERTEX.x * 4.0 + VERTEX.y); }
void fragment() { vec4 t = texture(atlas, UV); float k = max(UV2.x, (1.0 - t.a) / 0.8); ALBEDO = mix(t.rgb, team * (0.5 + 1.2 * dot(t.rgb, vec3(0.33))), k); ROUGHNESS = 0.9; }
"""
var sim: BattleSim
var races := ["human", "human"]
var _mm: Array = [] # [team, kind, lod, MultiMesh]
var _beasts := BeastView.new()
var _libs: Array[UnitLibrary]
var _arrows := MultiMesh.new()
var _fire: Array[Fireball] = []
var _flags: Array = [] # [cloth material, ring material, banner node]

func build(s: BattleSim, libs: Array[UnitLibrary], kinds: Array, most: int) -> void:
	sim = s; _libs = libs; add_child(_beasts)
	var size := sim.map_size()
	for team in 2:
		var lib := libs[team]
		lib.material.set_shader_parameter("chill", CHILL[races[1 - team]])
		for kind: int in kinds:
			if kind == Player.HERO: # one body at most, when he has fallen
				lib.set_clips(sim, team, kind, lib.id_of(kind))
				if team == 1: continue
			lib.set_clips(sim, team, kind, lib.id_of(kind))
			if kind == 10 and lib.meta.units.get(lib.letter + "-U11", {}).has("rig"): continue # beasts have bones of their own
			for lod in 3:
				var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
				mm.mesh = lib.mesh(lib.id_of(kind), lod); mm.instance_count = most if kind < 3 else 8 if kind == Player.HERO else 40 if kind == 10 else most / 2
				_mm.append([team, kind, lod, mm])
				_show(mm, lib.material, lod < 2, size)
	_arrows.transform_format = MultiMesh.TRANSFORM_3D
	var scene: Node = (load("res://assets/shared/units/X-W01.glb") as PackedScene).instantiate()
	var src: ArrayMesh = scene.find_children("*", "MeshInstance3D", true, false)[0].mesh
	scene.free()
	# The model points along +Y, flying arrows along +Z.
	var st := SurfaceTool.new(); st.append_from(src, 0, Transform3D(Basis(Vector3.RIGHT, PI / 2).scaled(Vector3(1.5, 1.5, 1.0)), Vector3.ZERO))
	_arrows.mesh = st.commit(); _arrows.instance_count = 1200
	var m := StandardMaterial3D.new(); m.albedo_texture = load("res://assets/human/units/atlas.png")
	_show(_arrows, m, false, size)
	for p: Vector3 in sim.places().flags: _flag(p)

func _show(mm: MultiMesh, mat: Material, shadow: bool, size: float) -> void:
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.material_override = mat
	n.custom_aabb = AABB(Vector3(0, -20, 0), Vector3(size, 320, size))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)

func _flag(p: Vector3) -> void:
	var cloth := ShaderMaterial.new(); cloth.shader = Shader.new(); cloth.shader.code = FLAG
	cloth.set_shader_parameter("atlas", load("res://assets/human/units/atlas.png"))
	var pole: Node3D = (load("res://assets/shared/units/X-P00.glb") as PackedScene).instantiate()
	pole.position = p; pole.scale = Vector3.ONE * 2.0
	for mi: MeshInstance3D in pole.find_children("*", "MeshInstance3D", true, false): mi.material_override = cloth
	add_child(pole)
	# Capture zone, laid on the ground.
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in 97:
		for r in [11.6, 12.0]:
			var x: float = p.x + cos(i * TAU / 96) * r; var z: float = p.z + sin(i * TAU / 96) * r
			st.add_vertex(Vector3(x, sim.height(x, z) + .08, z))
	var ring := MeshInstance3D.new(); ring.mesh = st.commit()
	var rm := StandardMaterial3D.new(); rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; rm.cull_mode = BaseMaterial3D.CULL_DISABLED
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring.material_override = rm; ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)
	_flags.append([cloth, rm])

func show_flags(flags: Array) -> void:
	for i in flags.size():
		var f: Dictionary = flags[i]
		var c: Color = TEAMS[2].lerp(TEAMS[0] if f.progress > 0 else TEAMS[1], absf(f.progress))
		_flags[i][0].set_shader_parameter("team", c)
		_flags[i][1].albedo_color = Color(c, .55)

func draw(cam: Camera3D, f: float) -> void:
	sim.build(cam.global_position, -cam.global_basis.z, deg_to_rad(cam.fov * .5 + 22.0), f)
	for m: Array in _mm: sim.upload(m[0], m[1], m[2], m[3])
	sim.upload_arrows(_arrows); _beasts.draw(sim, _libs, cam, f)
	var fire := sim.fireballs(f)
	while _fire.size() < fire.size(): var b := Fireball.new(.30, true); add_child(b); _fire.append(b)
	for i in _fire.size():
		_fire[i].visible = i < fire.size()
		if i < fire.size(): _fire[i].race = races[int(fire[i].w)]; _fire[i].position = Vector3(fire[i].x, fire[i].y, fire[i].z)
