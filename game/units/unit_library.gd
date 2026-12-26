class_name UnitLibrary
## Loads unit meshes and baked clips built by assets_src/build_units.py for the crowd renderer.
## Race -> [folder, first letter of its IDs]. The order is the race number in sim/mod.rs.
const RACES := {"human": ["human", "H"], "elf": ["elf", "E"], "necropolis": ["necropolis", "N"]}
## Stand-ins for kinds whose own model (U01 to U16) is missing.
const SLOTS := ["U01", "U02", "U03", "U03", "U05", "U05", "U05", "U05", "U03", "U03", "U05", "U12", "U12", "U01", "U01", "U01"]
const NAMES := {"H": ["Captain", "Angel Knight", "Peasant", "Peasant Woman"], "E": ["Warden", "Eagle Rider", "Elf", "Elf Woman"], "N": ["Captain of the Dead", "Vampire", "Skeleton", "Ghost"]} # U13 to U16, until their models bring their own
const BONES := 23
const FPS := 30.0
## Clips per simulation state, in the order of native/src/sim/mod.rs:
## idle, run, 4 attacks, then SUFFER (5 hits, knockdown, 4 deaths) shared by all.
const STATES := {
	"H-U01": ["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"],
	"H-U12": ["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"],
	"H-U02": ["spear_idle", "spear_run", "spear_attack", "spear_high", "spear_low", "attack_bash"],
	"H-U03": ["bow_idle", "bow_run", "bow_shoot", "bow_shoot", "bow_high", "bow_snap"],
	"H-U05": ["block", "shield_run", "attack_chop", "attack_overhead", "attack_finisher", "attack_bash"],
}
const SUFFER := ["hit_front", "hit_head", "hit_left", "hit_right", "hit_back", "knockdown", "death_forward", "death_twist", "death_thrown", "death_crumple"]
## Shield bearers: standing and running with the shield low, then with it raised.
const SHIELDS := {1: ["spear_rest", "u02_spear_run", "block", "guard_run_spear"], 4: ["u01_sword_idle", "u01_run", "u05_block", "guard_run"]}
const Poses := preload("res://units/poses.gd")
var material := ShaderMaterial.new()
var ghost: ShaderMaterial
var meta: Dictionary
var _cache := {}

var dir: String
var letter: String

func _init(race := "human") -> void:
	dir = "res://assets/%s/units/" % RACES[race][0]; letter = RACES[race][1]
	meta = JSON.parse_string(FileAccess.get_file_as_string(dir + "meta.json"))
	var data := Poses.add(FileAccess.get_file_as_bytes(dir + "clips.bin"), meta.clips)
	var rows := data.size() / (BONES * 3 * 16)
	var img := Image.create_from_data(BONES * 3, rows, false, Image.FORMAT_RGBAF, data)
	material.shader = load("res://shaders/soldier.gdshader")
	material.set_shader_parameter("bones", ImageTexture.create_from_image(img))
	material.set_shader_parameter("atlas", load(dir + "atlas.png"))
	material.set_shader_parameter("beasts", load(dir + "beasts.png"))
	ghost = material.duplicate(); ghost.shader = load("res://shaders/ghost.gdshader")

## What a unit is drawn with: ghosts let the light through.
func look(id: String) -> ShaderMaterial: return ghost if meta.units[id].get("ghost", false) else material

func id_of(kind: int) -> String:
	var own := "%s-U%02d" % [letter, kind + 1]
	return own if meta.units.has(own) else "%s-%s" % [letter, SLOTS[kind]]
func name_of(kind: int) -> String:
	return NAMES[letter][kind - 12] if kind > 11 and not meta.units.has("%s-U%02d" % [letter, kind + 1]) else meta.units[id_of(kind)].name

func set_clips(sim: BattleSim, team: int, kind: int, id: String) -> void:
	var names: Array = meta.units[id].get("states", STATES.get(id, []))
	if names.size() == 6: names = names + SUFFER # horses and giants bring all 16 of their own
	for state in names.size():
		var c: Dictionary = meta.clips[names[state]]
		sim.set_clip(team, kind, state, c.start, c.frames, FPS, c.loop)
	if SHIELDS.has(kind):
		for k in 4:
			var c: Dictionary = meta.clips[SHIELDS[kind][k]]
			sim.set_clip(team, kind, [0, 1, 16, 17][k], c.start, c.frames, FPS, c.loop)

## COLOR: r = baked shade (1 open, 0 hidden), g = worn edges, b = height in a flame. See assets_src/base/forms.py.
## Mesh with bone indices and weights moved to CUSTOM0, which MultiMesh keeps.
func mesh(id: String, lod: int) -> ArrayMesh:
	var key := "%s/%d" % [id, lod]
	if _cache.has(key): return _cache[key]
	if lod == 3: return _far(id)
	var root: Node = (load(dir + id + ".glb") as PackedScene).instantiate()
	var src := (root.find_child("LOD%d" % lod, true, false) as MeshInstance3D).mesh
	var a := src.surface_get_arrays(0)
	var n: int = a[Mesh.ARRAY_VERTEX].size()
	var per: int = a[Mesh.ARRAY_BONES].size() / n
	var custom := PackedFloat32Array(); custom.resize(n * 4)
	for i in n:
		custom[i * 4] = a[Mesh.ARRAY_BONES][i * per]
		custom[i * 4 + 1] = a[Mesh.ARRAY_BONES][i * per + 1]
		custom[i * 4 + 2] = a[Mesh.ARRAY_WEIGHTS][i * per]
		custom[i * 4 + 3] = a[Mesh.ARRAY_WEIGHTS][i * per + 1]
	var out := []; out.resize(Mesh.ARRAY_MAX)
	for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_INDEX]: out[k] = a[k]
	out[Mesh.ARRAY_CUSTOM0] = custom
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	root.free()
	_cache[key] = m
	return m

## The third mesh once more with as few triangles as keep his shape, for men who are only a few pixels tall.
func _far(id: String) -> ArrayMesh:
	var from := mesh(id, 2)
	var a := from.surface_get_arrays(0); var flags := Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	var made := ImporterMesh.new(); made.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, null, "", flags); made.generate_lods(60, 0, [])
	for k in made.get_surface_lod_count(0): # finest first
		var index := made.get_surface_lod_indices(0, k)
		if index.size() >= 180: a[Mesh.ARRAY_INDEX] = index
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, flags)
	_cache["%s/3" % id] = m
	return m
