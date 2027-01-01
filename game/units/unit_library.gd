class_name UnitLibrary
## Loads unit meshes and baked clips built by assets_src/build_units.py for the crowd renderer.
## Race -> [folder, first letter of its IDs]. The order is the race number in sim/mod.rs.
const RACES := UnitData.RACES
const WORK := ["hoe", "hammer", "talk", "sit", "sit_talk", "mend", "arms_folded"] # by kind of place, see ANIM_WORK in the simulation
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
const SHIELDS := {1: ["spear_rest", "u02_spear_run", "block", "guard_run_spear"], 4: ["u01_sword_idle", "u01_run", "u05_block", "guard_run"],
	17: ["u17_pike_idle", "u17_pike_run", "block", "guard_run_spear"]} # the pikemen take their own block clip `u17_block` once it is there
const SPINE := 4
const Poses := preload("res://units/poses.gd")
var material := ShaderMaterial.new()
var kit: ShaderMaterial # null for a people without one
var ghost: ShaderMaterial
var crest: Texture2D: # of the commander, on the banners of the captains; set before the first mesh is taken
	set(value):
		crest = value
		for m: ShaderMaterial in [material, kit] + _looks.values(): if m: m.set_shader_parameter("crest", value)
static var surfaces := true # the baked surface of the kit units (kit/unit_maps.py); off only to compare
var _looks := {}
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
	if ResourceLoader.exists(dir + "hero_shade.png"): material.set_shader_parameter("shade", load(dir + "hero_shade.png"))
	ghost = material.duplicate(); ghost.shader = load("res://shaders/ghost.gdshader")
	if ResourceLoader.exists(dir + "kit.png"):
		kit = material.duplicate(); kit.set_shader_parameter("beasts", load(dir + "kit.png")); _dress(kit)
		material.set_shader_parameter("lent", load(dir + "kit.png")); kit.set_shader_parameter("lent", load(dir + "beasts.png"))

## A kit material: its picture, the baked occlusion of its units and how rough and metal each cell of the picture is.
func _dress(m: ShaderMaterial) -> void:
	m.set_shader_parameter("own_picture", true)
	if ResourceLoader.exists(dir + "kit_shade.png"): m.set_shader_parameter("shade", load(dir + "kit_shade.png"))
	var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "kit.json"))
	var like := PackedVector2Array(); for s: Array in about.surface: like.append(Vector2(s[0], s[1]))
	like.resize(40); m.set_shader_parameter("surface", like); m.set_shader_parameter("kit_row", about.row)

## What a unit is drawn with: ghosts let the light through; units built from the kit have the picture of their people, kit.png, in the place of beasts.
func look(id: String) -> ShaderMaterial:
	var base: ShaderMaterial = ghost if meta.units[id].get("ghost", false) else kit if meta.units[id].get("kit", false) else material
	if not surfaces or base == ghost or not ResourceLoader.exists(dir + id + "-maps.png"): return base
	if not _looks.has(id):
		var m: ShaderMaterial = base.duplicate(); m.set_shader_parameter("maps", load(dir + id + "-maps.png")); m.set_shader_parameter("mapped", true); _looks[id] = m
	return _looks[id]

func id_of(kind: int) -> String:
	var own := "%s-U13r" % letter if kind == 16 else "%s-%s" % [letter, UnitGroups.id(kind)]
	return own if meta.units.has(own) else "%s-%s" % [letter, UnitData.STAND_IN[kind]]
func name_of(kind: int) -> String: return UnitData.NAMES[letter][kind]

func set_clips(sim: BattleSim, team: int, kind: int, id: String) -> void:
	var names: Array = meta.units[id].get("states", STATES.get(id, []))
	if names.size() == 6: names = names + SUFFER # horses and giants bring all 16 of their own
	for state in names.size():
		var c: Dictionary = meta.clips[names[state]]
		sim.set_clip(team, kind, state, c.start, c.frames, FPS, c.loop)
	if kind == 11 and meta.clips.has("hero_seat"):
		var c: Dictionary = meta.clips.hero_seat; sim.set_clip(team, kind, 16, c.start, c.frames, FPS, true)
	var work: Dictionary = meta.units[id].get("work", {})
	for k in WORK.size() if work else 0: # what the people do at their places
		var c: Dictionary = meta.clips[work.get(WORK[k], work.sit)]
		sim.set_clip(team, kind, 18 + k, c.start, c.frames, FPS, c.loop)
	if kind < UnitData.COUNT and SHIELDS.has(UnitData.LIKE[kind]): # beyond: slots of the people with tools
		for k in 4:
			var c: Dictionary = meta.clips.get("u17_block", meta.clips.block) if kind == 17 and k == 2 else meta.clips[SHIELDS[UnitData.LIKE[kind]][k]]
			sim.set_clip(team, kind, [0, 1, 16, 17][k], c.start, c.frames, FPS, c.loop)

## COLOR: r = baked shade (1 open, 0 hidden), g = worn edges, b = height in a flame. See assets_src/base/forms.py.
## Mesh with bone indices and weights moved to CUSTOM0, which MultiMesh keeps.
func mesh(id: String, lod: int) -> ArrayMesh:
	var key := "%s/%d" % [id, lod]
	if _cache.has(key): return _cache[key]
	if lod == 3: return _far(id)
	var root: Node = (load(dir + id + ".glb") as PackedScene).instantiate()
	var m := skinned((root.find_child("LOD%d" % lod, true, false) as MeshInstance3D).mesh)
	root.free()
	if crest and id.substr(2) in ["U13", "U13r"]: m = _sign(m)
	_cache[key] = m
	return m

## The cloth of the banner on his back shows the crest of his commander instead of its old picture: only its places on the picture change.
func _sign(m: ArrayMesh) -> ArrayMesh:
	var a := m.surface_get_arrays(0); var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var part := _parts(a, SPINE); var box: AABB; var cloth := {}
	for r: int in part.size:
		var b: AABB = part.size[r]
		if part.alone[r] and b.size.x > .3 and b.size.x < .8 and b.size.y > .45 and b.size.z < .35 and b.get_center().y > 1.6:
			cloth[r] = true; box = b if box.size == Vector3.ZERO else box.merge(b)
	if not cloth: return m
	var mid := box.get_center(); var wide := box.size.x * .92; var maps: Variant = a[Mesh.ARRAY_CUSTOM1]; var per: int = maps.size() / at.size() if maps else 0
	for i in at.size():
		if not cloth.has(part.of[i]): continue
		uv[i] = Vector2(4.5 + (at[i].x - mid.x) / wide, .5 + (mid.y - at[i].y) / wide)
		for k in per: maps[i * per + k] = 0.
	a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_CUSTOM1] = maps
	var out := ArrayMesh.new(); out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, m.surface_get_format(0) & ~((1 << Mesh.ARRAY_FORMAT_CUSTOM_BASE) - 1))
	return out

## A mesh as imported, made ready for the soldier shader.
static func skinned(src: Mesh) -> ArrayMesh:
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
	var flags := Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if a[Mesh.ARRAY_CUSTOM0] is PackedFloat32Array and a[Mesh.ARRAY_CUSTOM0].size() == n * 2: # the hero's place on his baked shade
		out[Mesh.ARRAY_CUSTOM1] = a[Mesh.ARRAY_CUSTOM0]; flags |= Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	elif a[Mesh.ARRAY_CUSTOM0] is PackedFloat32Array and a[Mesh.ARRAY_CUSTOM0].size() == n * 4: # also a place on its own maps (kit/unit_maps.py)
		out[Mesh.ARRAY_CUSTOM1] = a[Mesh.ARRAY_CUSTOM0]; flags |= Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out, [], {}, flags)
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

## The captain as a bowman: the archer's clips, and his own wounds and deaths. The second attack is a throw.
func set_bow_clips(sim: BattleSim, team: int, slot: int) -> void:
	set_clips(sim, team, slot, id_of(12))
	var names: Array = meta.units[id_of(2)].get("states", STATES["H-U03"]).slice(0, 4)
	if meta.clips.has("cast_throw"): names[3] = "cast_throw"
	for k in 4:
		var c: Dictionary = meta.clips[names[k]]
		sim.set_clip(team, slot, k, c.start, c.frames, FPS, c.loop)

## The captain without his sword, with the bow of the archers in his left hand.
func with_bow(lod: int) -> ArrayMesh:
	var key := "bow/%d" % lod
	if _cache.has(key): return _cache[key]
	var man := mesh(id_of(12), lod).surface_get_arrays(0); var archer := mesh(id_of(2), lod).surface_get_arrays(0)
	var sword := _held(man, 14); var bow := _held(archer, 10)
	sword.merge(_held(man, SPINE, .9, 2.0)) # the bow on his back, but not the banner
	_fit(archer, _is_kit(id_of(2)), man, _is_kit(id_of(12)))
	var keep := PackedInt32Array()
	for i in man[Mesh.ARRAY_INDEX]:
		if not sword.has(i): keep.append(i)
	var base: int = man[Mesh.ARRAY_VERTEX].size()
	for i in archer[Mesh.ARRAY_INDEX]:
		if bow.has(i): keep.append(base + i)
	for k in Mesh.ARRAY_MAX:
		if k != Mesh.ARRAY_INDEX and man[k] != null and archer[k] != null: man[k].append_array(archer[k])
	man[Mesh.ARRAY_INDEX] = keep
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, man, [], {}, _flags(man))
	_cache[key] = m
	return m

## The fist of the right hand in the pose the meshes are made in, as `rig.grip_matrix("r")` gives it: tools lie along its Y.
const FIST := Transform3D(Vector3(-.0036, -1.0, -.0062), Vector3(-.1677, -.0055, .9858), Vector3(-.9858, .0045, -.1677), Vector3(-.8188, 1.4239, -.07))
## One of the people with a tool in his right hand. Ghosts work without.
func with_tool(id: String, tool: String, lod: int) -> ArrayMesh:
	if lod > 2 or not (meta.units[id].get("work", {}) as Dictionary).has("hoe"): return mesh(id, lod)
	var key := "%s/%s/%d" % [id, tool, lod]
	if _cache.has(key): return _cache[key]
	var man := mesh(id, lod).surface_get_arrays(0)
	var root: Node = (load("res://assets/human/units/%s.glb" % tool) as PackedScene).instantiate() # all atlases have the same tiles
	var t := (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.surface_get_arrays(0); root.free()
	var at: PackedVector3Array = t[Mesh.ARRAY_VERTEX]; var n: PackedVector3Array = t[Mesh.ARRAY_NORMAL]; var custom := PackedFloat32Array()
	for i in at.size(): at[i] = FIST * at[i]; n[i] = FIST.basis * n[i]; custom.append_array([14, 14, 1, 0])
	t[Mesh.ARRAY_VERTEX] = at; t[Mesh.ARRAY_NORMAL] = n
	_fit(t, false, man, _is_kit(id))
	var base: int = man[Mesh.ARRAY_VERTEX].size(); var index: PackedInt32Array = man[Mesh.ARRAY_INDEX]
	for i: int in t[Mesh.ARRAY_INDEX]: index.append(base + i)
	for k in Mesh.ARRAY_CUSTOM0:
		if man[k] != null and t[k] != null: man[k].append_array(t[k])
	man[Mesh.ARRAY_CUSTOM0].append_array(custom); man[Mesh.ARRAY_INDEX] = index
	if man[Mesh.ARRAY_CUSTOM1] != null: man[Mesh.ARRAY_CUSTOM1].append_array(t[Mesh.ARRAY_CUSTOM1])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, man, [], {}, _flags(man))
	_cache[key] = m
	return m

func _is_kit(id: String) -> bool: return meta.units[id].get("kit", false)

static func _flags(a: Array) -> int:
	var flags := Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if a[Mesh.ARRAY_CUSTOM1] == null: return flags
	return flags | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT if a[Mesh.ARRAY_CUSTOM1].size() == a[Mesh.ARRAY_VERTEX].size() * 4 else Mesh.ARRAY_CUSTOM_RG_FLOAT) << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT

## Makes the corners of another model fit the man who takes them over, before they are appended to his. A kit picture and
## beasts.png share the same UVs: what comes from the other one is marked by 2 added to u (see soldier.gdshader, `lent`).
## A man with a place on the baked shade needs one for every corner; nowhere (0, 0) leaves a corner its own vertex shade.
static func _fit(taken: Array, taken_kit: bool, man: Array, man_kit: bool) -> void:
	if taken_kit != man_kit:
		var uv: PackedVector2Array = taken[Mesh.ARRAY_TEX_UV]
		for i in uv.size():
			if uv[i].y > 1.0: uv[i].x += 2.0
		taken[Mesh.ARRAY_TEX_UV] = uv
	if man[Mesh.ARRAY_CUSTOM1] == null: taken[Mesh.ARRAY_CUSTOM1] = null; return
	var n: int = taken[Mesh.ARRAY_VERTEX].size(); var per: int = man[Mesh.ARRAY_CUSTOM1].size() / man[Mesh.ARRAY_VERTEX].size()
	var at := PackedFloat32Array(); at.resize(n * per)
	if taken_kit and man_kit and taken[Mesh.ARRAY_CUSTOM1] != null: # the place on kit_shade stays; a place on the other unit's maps does not
		var w: int = taken[Mesh.ARRAY_CUSTOM1].size() / n
		for i in n: at[i * per] = taken[Mesh.ARRAY_CUSTOM1][i * w]; at[i * per + 1] = taken[Mesh.ARRAY_CUSTOM1][i * w + 1]
	taken[Mesh.ARRAY_CUSTOM1] = at

## Corners of the long things a hand holds: joined pieces that hang on that hand alone. Bones as in poses.gd.
static func _held(a: Array, hand: int, least := .22, top := 99.) -> Dictionary:
	var part := _parts(a, hand); var out := {}
	for i in part.of.size():
		var r: int = part.of[i]
		if part.alone[r] and (part.size[r] as AABB).get_longest_axis_size() > least and (part.size[r] as AABB).end.y < top: out[i] = true
	return out

## The joined pieces of a mesh: `of` the piece of each corner, `size` of each, and whether it hangs `alone` on this bone.
static func _parts(a: Array, hand: int) -> Dictionary:
	var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var c: PackedFloat32Array = a[Mesh.ARRAY_CUSTOM0]; var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var first := {}; var up := PackedInt32Array(); up.resize(at.size())
	for i in at.size(): # corners in one place belong together
		var p := at[i].snapped(Vector3.ONE * .0005)
		up[i] = first.get_or_add(p, i)
	var root := func(i: int) -> int:
		while up[i] != i: i = up[i]
		return i
	for t in range(0, index.size(), 3):
		for k in 2: up[root.call(index[t + k + 1])] = root.call(index[t])
	var size := {}; var alone := {}
	for i in at.size():
		var r: int = root.call(i)
		size[r] = (size[r] as AABB).expand(at[i]) if size.has(r) else AABB(at[i], Vector3.ZERO)
		var on := c[i * 4] == hand and c[i * 4 + 2] > .99 or c[i * 4 + 1] == hand and c[i * 4 + 3] > .99
		alone[r] = alone.get(r, true) and on
	for i in at.size(): up[i] = root.call(i)
	return {"of": up, "size": size, "alone": alone}
