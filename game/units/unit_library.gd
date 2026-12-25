class_name UnitLibrary
## Loads unit meshes and baked clips built by assets_src/build_units.py for the crowd renderer.
const DIR := "res://assets/units/"
const BONES := 23
const FPS := 30.0
## Simulation animation states (native/src/sim.rs): idle, run, melee, shoot, death.
const STATES := {
	"H-U01": ["sword_idle", "run", "melee1", "melee1", "death"],
	"H-U02": ["spear_idle", "spear_run", "spear_attack", "spear_attack", "death"],
	"H-U03": ["bow_idle", "bow_run", "bow_shoot", "bow_shoot", "death"],
	"H-U05": ["block", "shield_run", "melee2", "melee2", "death"],
}
var material := ShaderMaterial.new()
var meta: Dictionary
var _cache := {}

func _init() -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + "meta.json"))
	var data := FileAccess.get_file_as_bytes(DIR + "clips.bin")
	var rows := data.size() / (BONES * 3 * 16)
	var img := Image.create_from_data(BONES * 3, rows, false, Image.FORMAT_RGBAF, data)
	material.shader = load("res://shaders/soldier.gdshader")
	material.set_shader_parameter("bones", ImageTexture.create_from_image(img))
	material.set_shader_parameter("atlas", load(DIR + "atlas.png"))

func set_clips(sim: BattleSim, kind: int, id: String) -> void:
	for state in STATES[id].size():
		var c: Dictionary = meta.clips[STATES[id][state]]
		sim.set_clip(kind, state, c.start, c.frames, FPS, c.loop)

## Mesh with bone indices and weights moved to CUSTOM0, which MultiMesh keeps.
func mesh(id: String, lod: int) -> ArrayMesh:
	var key := "%s/%d" % [id, lod]
	if _cache.has(key): return _cache[key]
	var root: Node = (load(DIR + id + ".glb") as PackedScene).instantiate()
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
	for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_INDEX]: out[k] = a[k]
	out[Mesh.ARRAY_CUSTOM0] = custom
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	root.free()
	_cache[key] = m
	return m
