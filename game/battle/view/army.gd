class_name Army extends Node3D
## Draws every soldier, arrow and flag of a running BattleSim.
const KINDS := UnitData.COUNT # of the simulation, see sim/mod.rs
const TEAMS := [Color(.10, .33, .85), Color(.78, .10, .10), Color(.75, .73, .68)] # own, enemy, nobody
## Glow of each kind, by the number in its id: the same kinds in all three peoples have lamps to be seen by at night
## (lamps.gd gives them real light too); on all others eyes, arrows and candles only rest faintly. Giants have their own.
const GLOW := {"U06": 1.0, "U07": 1.0, "U08": 1.0, "U09": 1.0, "U10": 1.0, "U11": 1.0, "U13": 1.0, "U14": 1.0}
const REST := .12
## Corrections for one unit, so that no people is much easier to see than another.
const GLOW_OF := {}
static func glow_of(id: String) -> float: return GLOW_OF.get(id, GLOW.get(id.substr(2, 3), REST))
const CHILL := {"human": Color(.45, .72, 1), "elf": Color(.12, .42, .08), "necropolis": Color(.42, .30, .62)} # what ice, vines and fear do to a man's colour
const FLAG := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D atlas : source_color;
uniform vec3 team : source_color;
uniform sampler2D crest : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float crested = 0.0; // 1: with the crest of the side that holds it
varying vec2 on;
void vertex() { on = vec2((VERTEX.x - 0.62) / 1.02, (5.66 - VERTEX.y) / 1.02); float k = UV2.x * smoothstep(0.0, 1.2, abs(VERTEX.x) + abs(VERTEX.z)); VERTEX.z += k * 0.16 * sin(TIME * 4.0 - VERTEX.x * 4.0 + VERTEX.y); }
void fragment() { vec4 t = texture(atlas, UV); float k = max(UV2.x, (1.0 - t.a) / 0.8); ALBEDO = mix(t.rgb, team * (0.5 + 1.2 * dot(t.rgb, vec3(0.33))), k); vec4 c = texture(crest, on); if (k > 0.3) ALBEDO = mix(ALBEDO, c.rgb * 0.8, c.a * crested); ROUGHNESS = 0.9; }
"""
var sim: BattleSim
var races := ["human", "human"]
var spent := Vector2i.ZERO # microseconds of the last frame: men, beasts
var _beasts := BeastView.new()
var _libs: Array[UnitLibrary]
var _arrows := MultiMesh.new()
var spots: MultiMeshInstance3D # the soft dark under those close by
var _fire: Array[Fireball] = []
var _flags: Array = [] # [cloth material, ring material, banner node]

func build(s: BattleSim, libs: Array[UnitLibrary]) -> void:
	sim = s; _libs = libs; add_child(_beasts); _beasts.warm(s, libs)
	for i in 4: _ball().visible = false # the first one costs much time
	var size := sim.map_size()
	for team in 2:
		var lib := libs[team]
		for m in [lib.material, lib.ghost, lib.kit].filter(func(x: ShaderMaterial) -> bool: return x != null): m.set_shader_parameter("chill", CHILL[races[1 - team]])
		for kind in KINDS + 5: # after the kinds: captain with his bow, peasant man and woman with hoe and hammer
			var folk := 14 + (kind - KINDS - 1) / 2; var tool: String = ["H-W13", "H-W14"][(kind - KINDS - 1) % 2]
			var id := lib.id_of(kind if kind < KINDS else 12 if kind == KINDS else folk)
			if kind != KINDS: lib.set_clips(sim, team, kind, id)
			else: lib.set_bow_clips(sim, team, kind)
			for lod in 6: # four to look at; the shadows are cast by meshes two levels coarser than the man is drawn with
				var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
				var fine := lod if lod < 4 else lod - 2
				mm.mesh = lib.mesh(id, fine) if kind < KINDS else lib.with_bow(fine) if kind == KINDS else lib.with_tool(id, tool, fine)
				sim.set_mesh(team, kind, lod, mm); _show(mm, lib.look(id), lod > 3, size, glow_of(id))
	_arrows.transform_format = MultiMesh.TRANSFORM_3D
	var scene: Node = (load("res://assets/shared/units/X-W01.glb") as PackedScene).instantiate()
	var src: ArrayMesh = scene.find_children("*", "MeshInstance3D", true, false)[0].mesh
	scene.free()
	# The model points along +Y, flying arrows along +Z.
	var st := SurfaceTool.new(); st.append_from(src, 0, Transform3D(Basis(Vector3.RIGHT, PI / 2).scaled(Vector3(1.5, 1.5, 1.0)), Vector3.ZERO))
	_arrows.mesh = st.commit(); sim.set_arrows(_arrows)
	var m := StandardMaterial3D.new(); m.albedo_texture = load("res://assets/human/units/atlas.png")
	_show(_arrows, m, false, size)
	_missiles(size); _spots(size)
	for p: Vector3 in sim.places().flags: _flag(p)

## What throwers and summoners send, in the order of `Arrow.look` from 1: a stone, a hammer, a bone and a bolt of light. Small and built here.
func _missiles(size: float) -> void:
	var stone := SphereMesh.new(); stone.radius = .12; stone.height = .2; stone.radial_segments = 5; stone.rings = 2
	var haft := BoxMesh.new(); haft.size = Vector3(.05, .05, .42)
	var head := BoxMesh.new(); head.size = Vector3(.24, .13, .12)
	var shaft := BoxMesh.new(); shaft.size = Vector3(.06, .06, .36)
	var knob := BoxMesh.new(); knob.size = Vector3(.14, .09, .08)
	var bolt := SphereMesh.new(); bolt.radius = .1; bolt.height = .45; bolt.radial_segments = 6; bolt.rings = 2
	var lie := Basis(Vector3.RIGHT, PI / 2) # the bolt's long axis along the flight
	var looks := [[[[stone, Transform3D()]], Color(.34, .33, .31)],
		[[[haft, Transform3D()], [head, Transform3D(Basis(), Vector3(0, 0, .2))]], Color(.3, .24, .18)],
		[[[shaft, Transform3D()], [knob, Transform3D(Basis(), Vector3(0, 0, .2))], [knob, Transform3D(Basis(), Vector3(0, 0, -.2))]], Color(.62, .58, .48)],
		[[[bolt, Transform3D(lie, Vector3.ZERO)]], Color(.75, .8, .95)]]
	for i in looks.size():
		var st := SurfaceTool.new()
		for part: Array in looks[i][0]: st.append_from(part[0], 0, part[1])
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = st.commit(); sim.set_missile(i + 1, mm)
		var mat := StandardMaterial3D.new(); mat.albedo_color = looks[i][1]; mat.roughness = 1.0
		if i == 3: mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_show(mm, mat, false, size)

func _spots(size: float) -> void:
	var card := PlaneMesh.new(); card.size = Vector2(2, 2)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = card; sim.set_spots(mm)
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/spot.gdshader"); mat.render_priority = -10 # before water, smoke and fire
	_show(mm, mat, false, size); spots = get_child(-1)

func _show(mm: MultiMesh, mat: Material, shadow: bool, size: float, glow := 1.0) -> void:
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.material_override = mat; n.set_instance_shader_parameter("shine", glow)
	mm.custom_aabb = AABB(Vector3(0, -40, 0), Vector3(size, 800, size)) # else it is measured anew in every frame
	n.custom_aabb = mm.custom_aabb
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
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
		var held: bool = f.owner >= 0 and WorldProps.crests[f.owner] != null
		_flags[i][0].set_shader_parameter("crested", float(held))
		if held: _flags[i][0].set_shader_parameter("crest", WorldProps.crests[f.owner])

func _ball() -> Fireball:
	var b := Fireball.new(.34, true); add_child(b); _fire.append(b)
	return b

func draw(cam: Camera3D, f: float) -> void:
	var t := Time.get_ticks_usec(); sim.draw(cam.global_position, -cam.global_basis.z, deg_to_rad(cam.fov * .5 + 22.0), get_viewport().get_visible_rect().size.y * get_viewport().scaling_3d_scale / 1080.0 * tan(deg_to_rad(40.0)) / tan(deg_to_rad(cam.fov * .5)), f)
	spent.x = Time.get_ticks_usec() - t; _beasts.draw(sim, _libs, cam, f); spent.y = Time.get_ticks_usec() - t - spent.x
	var fire := sim.fireballs(f)
	for i in mini(fire.size() - _fire.size(), 2): _ball()
	for i in _fire.size():
		_fire[i].visible = i < fire.size()
		if i < fire.size(): _fire[i].race = races[int(fire[i].w)]; _fire[i].position = Vector3(fire[i].x, fire[i].y, fire[i].z)
