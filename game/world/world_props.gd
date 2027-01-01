class_name WorldProps
## Meshes and materials for the battlefield: CC0 props with three detail levels, and simple camp goods built here.
const DIR := "res://assets/shared/props/"
const TEAM := [Color(.03, .13, .62), Color(.55, .03, .03)]
static var crests: Array[Texture2D] = [null, null] ## of the commanders of both sides, on their banners
const CREAM := Color(.62, .54, .40)
const WOOD := Color(.20, .115, .055)
## Leaf colours: dark, light, colour some plants turn to, crown bottom and top.
const LEAVES := {
	"X-P01": [Color(.030, .075, .012), Color(.150, .250, .035), Color(.36, .23, .025), 2.0, 7.0],
	"X-P02": [Color(.025, .066, .014), Color(.105, .205, .035), Color(.25, .25, .030), 2.4, 9.0],
	"X-P03": [Color(.014, .045, .022), Color(.075, .155, .055), Color(.12, .18, .05), 1.0, 7.4],
	"X-P04": [Color(.014, .042, .020), Color(.085, .150, .045), Color(.13, .17, .05), 2.0, 7.4],
	"X-P06": [Color(.035, .080, .015), Color(.190, .270, .045), Color(.30, .27, .05), -.2, 1.4],
	"X-P09": [Color(.040, .090, .015), Color(.170, .290, .050), Color(.24, .27, .05), -.3, .8],
}
var materials: Array[ShaderMaterial] = [] # all that react to weather
var _solid := {}

func material(shader: String, values: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	for k in values: m.set_shader_parameter(k, values[k])
	materials.append(m)
	return m

func painted() -> ShaderMaterial:
	if not _solid.has("paint"): _solid.paint = material("prop", {paint = 1.0})
	return _solid.paint

func _textured(tex: Texture2D, grey := 0.0, tint := Vector3.ONE, vary := .3) -> ShaderMaterial:
	var key := tex.resource_path.get_file().get_slice("_", 1) + str(tex.get_width(), grey) + tex.resource_path.get_file().substr(6)
	if not _solid.has(key): _solid[key] = material("prop", {tex = tex, grey = grey, tint = tint, vary = vary})
	return _solid[key]

## Detail levels of one asset: [near, middle, far], or fewer for simple things.
func levels(id: String) -> Array[ArrayMesh]:
	var root: Node = (load(DIR + id + ".glb") as PackedScene).instantiate()
	var node := root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var near := ArrayMesh.new(); var mid := ArrayMesh.new()
	var leaves := []; var trunk := []
	for i in node.mesh.get_surface_count():
		var a := node.mesh.surface_get_arrays(i)
		if node.scale != Vector3.ONE:
			for k in a[Mesh.ARRAY_VERTEX].size(): a[Mesh.ARRAY_VERTEX][k] *= node.scale
		var src := node.mesh.surface_get_material(i) as BaseMaterial3D
		var mat: ShaderMaterial
		var leaf := src.resource_name.begins_with("Leaves")
		if leaf:
			var c: Array = LEAVES[id]
			var v := c.slice(0, 3).map(func(x: Color) -> Vector3: return Vector3(x.r, x.g, x.b))
			mat = material("foliage", {tex = src.albedo_texture, dark = v[0], pale = v[1], other = v[2], base = c[3], top = c[4], sway = 1.0 if c[4] > 3 else 2.5})
			leaves = a
		elif id in ["X-P07", "X-P08"]:
			mat = _textured(src.albedo_texture, .75, Vector3(1.55, 1.42, 1.25), .35)
		elif src.resource_name.begins_with("Bark"):
			mat = _textured(src.albedo_texture, .6, Vector3(.62, .56, .48), .3)
			mat.set_shader_parameter("trunk", 1.0)
			trunk = a
		else:
			mat = _textured(src.albedo_texture, .35, Vector3(.85, .80, .72), .2)
		near.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		near.surface_set_material(near.get_surface_count() - 1, mat)
		mid.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _thin(a, 4, 1.75) if leaf and a[Mesh.ARRAY_VERTEX].size() > 600 else a)
		mid.surface_set_material(mid.get_surface_count() - 1, mat)
	root.free()
	if leaves.is_empty() or trunk.is_empty(): return [near]
	return [near, mid, _blob(id, leaves[Mesh.ARRAY_VERTEX], trunk[Mesh.ARRAY_VERTEX])]

## Only the foliage of a tree, for the branches of the elves' giant trees.
func crowns(id: String) -> Array[ArrayMesh]:
	var out: Array[ArrayMesh] = []
	for m in levels(id):
		if m.get_surface_count() == 1: out.append(m); continue
		var c := ArrayMesh.new()
		for i in m.get_surface_count():
			var mat := m.surface_get_material(i) as ShaderMaterial
			if not mat.shader.resource_path.ends_with("foliage.gdshader"): continue
			c.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, m.surface_get_arrays(i)); c.surface_set_material(0, mat)
		out.append(c)
	return out

## One of the castle pieces as a plant.
func dead_tree() -> Array[ArrayMesh]:
	var root: Node = (load("res://assets/necropolis/buildings/N-B17.glb") as PackedScene).instantiate()
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.surface_get_arrays(0))
	m.surface_set_material(0, CastleView.material("N"))
	root.free()
	return [m]

## Keeps every n-th leaf card and makes it larger.
func _thin(a: Array, every: int, grow: float) -> Array:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var root := PackedInt32Array(range(v.size()))
	var find := func(i: int) -> int:
		while root[i] != i: i = root[i]
		return i
	for t in range(0, idx.size(), 3):
		var r: int = find.call(idx[t])
		for k in [1, 2]:
			var q: int = find.call(idx[t + k])
			root[maxi(r, q)] = mini(r, q); r = mini(r, q)
	var parts := {}
	for i in v.size():
		var r: int = find.call(i)
		if not parts.has(r): parts[r] = [parts.size(), Vector3.ZERO, 0]
		parts[r][1] += v[i]; parts[r][2] += 1
	var out := a.duplicate(true)
	var keep := PackedInt32Array()
	for t in range(0, idx.size(), 3):
		if parts[find.call(idx[t])][0] % every == 0: keep.append_array([idx[t], idx[t + 1], idx[t + 2]])
	for i in v.size():
		var p: Array = parts[find.call(i)]
		var c: Vector3 = p[1] / p[2]
		v[i] = c + (v[i] - c) * grow
	out[Mesh.ARRAY_VERTEX] = v; out[Mesh.ARRAY_INDEX] = keep
	return out

## Far trees: solid faceted crowns the size of the real ones, one surface, no see-through texture.
func _blob(id: String, leaves: PackedVector3Array, trunk: PackedVector3Array) -> ArrayMesh:
	var box := AABB(leaves[0], Vector3.ZERO)
	for p in leaves: box = box.expand(p)
	var mid := box.get_center(); var half := box.size / 2
	var c: Array = LEAVES[id]
	var rng := RandomNumberGenerator.new(); rng.seed = 4
	var st := _begin()
	var face := func(p: Array, centre: Vector3) -> void:
		var n: Vector3 = (p[2] - p[0]).cross(p[1] - p[0]).normalized()
		n = (n + ((p[0] + p[1] + p[2]) / 3 - centre).normalized()).normalized()
		var h: float = clampf(((p[0].y + p[1].y + p[2].y) / 3 - box.position.y) / box.size.y, 0, 1)
		var col: Color = (c[0] as Color).lerp(c[1], clampf(h * .75 + n.y * .3 + .12, 0, 1)) * rng.randf_range(.88, 1.12)
		col = Color.from_hsv(col.h, col.s * .74, col.v) * Color(.90, .80, .86) * (.42 + .58 * smoothstep(-.1, .55, h + n.y * .25)) # as in foliage.gdshader
		for q in p: st.set_color(col); st.set_normal(n); st.set_uv(Vector2.ZERO); st.set_uv2(Vector2.ZERO); st.add_vertex(q)
	if id in ["X-P03", "X-P04"]:
		for k in 4: # skirts of branches, one above the other
			var y0: float = box.position.y + box.size.y * [.02, .24, .46, .68][k]; var y1: float = y0 + box.size.y * .38
			var r: float = half.x * [1.0, .84, .62, .40][k]; var top := Vector3(mid.x, y1 if k < 3 else box.end.y, mid.z)
			for s in 7:
				var a := TAU * (s + .4 * k) / 7; var e := TAU * (s + 1 + .4 * k) / 7; var m := (a + e) / 2
				var u := Vector3(mid.x + cos(a) * r, y0, mid.z + sin(a) * r); var w := Vector3(mid.x + cos(e) * r, y0, mid.z + sin(e) * r)
				var x := Vector3(mid.x + cos(m) * r * .72, y0 + .35, mid.z + sin(m) * r * .72)
				face.call([u, top, x], Vector3(mid.x, y0, mid.z)); face.call([x, top, w], Vector3(mid.x, y0, mid.z))
	else:
		for part in [[Vector3(0, .12, 0), .80], [Vector3(.42, -.28, .2), .56], [Vector3(-.40, -.22, -.25), .58], [Vector3(.05, -.35, -.45), .5]]:
			var o: Vector3 = mid + part[0] * half; var grid: Array[PackedVector3Array] = []
			for r in 5:
				var row := PackedVector3Array()
				for s in 7:
					var th := PI * r / 4; var ph := TAU * (s + .5 * (r % 2)) / 7
					var k: float = part[1] * (rng.randf_range(.86, 1.12) if r % 4 else 1.0)
					row.append(o + Vector3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph)) * half * k)
				grid.append(row)
			for r in 4:
				for s in 7:
					var a := grid[r][s]; var e := grid[r][(s + 1) % 7]; var f := grid[r + 1][s]; var g := grid[r + 1][(s + 1) % 7]
					if r % 2 == 1:
						if r < 3: face.call([a, f, g], o)
						face.call([a, g, e], o) if r < 3 else face.call([a, f, e], o)
					else:
						if r > 0: face.call([a, f, e], o)
						face.call([e, f, g], o) if r > 0 else face.call([a, f, g], o)
	var foot := Vector3.ZERO; var cnt := 0
	for p in trunk:
		if p.y < .4: foot += p; cnt += 1
	foot /= maxi(cnt, 1); foot.y = -.3
	tube(st, foot, mid, .24, .14, 4, Color(.13, .10, .07))
	var m := st.commit()
	var turn := Vector3(c[2].r / c[1].r, c[2].g / c[1].g, c[2].b / c[1].b)
	m.surface_set_material(0, material("prop", {paint = 1.0, vary = .3, turn = turn, leafy = 1.0, broad = 1.0 if c[1].r - c[1].b * .5 > .05 else 0.0}))
	return m

# --- Simple shapes, flat shaded, coloured by vertex ---

func quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, col: Color, sway := [0., 0., 0., 0.]) -> void:
	var p := [a, b, c, d]
	var n := (c - a).cross(b - a).normalized()
	if (d - a).length() < .001: n = (b - a).cross(c - b).normalized()
	for i in [0, 1, 2, 0, 2, 3]:
		st.set_color(col); st.set_normal(n); st.set_uv(Vector2.ZERO); st.set_uv2(Vector2(sway[i], 0)); st.add_vertex(p[i])

func tube(st: SurfaceTool, a: Vector3, b: Vector3, ra: float, rb: float, sides: int, col: Color) -> void:
	var z := (b - a).normalized()
	var x := z.cross(Vector3.RIGHT if absf(z.x) < .8 else Vector3.UP).normalized(); var y := z.cross(x)
	for s in sides:
		var u := x * cos(TAU * s / sides) + y * sin(TAU * s / sides)
		var v := x * cos(TAU * (s + 1) / sides) + y * sin(TAU * (s + 1) / sides)
		var n := (u + v).normalized()
		for p in [a + u * ra, b + u * rb, b + v * rb, a + u * ra, b + v * rb, a + v * ra]:
			st.set_color(col); st.set_normal(n); st.set_uv(Vector2.ZERO); st.set_uv2(Vector2.ZERO); st.add_vertex(p)

func _done(st: SurfaceTool) -> ArrayMesh:
	var m := st.commit(); m.surface_set_material(0, painted())
	return m

func _begin() -> SurfaceTool:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st

## Round pavilion with striped cloth, open towards +Z.
func pavilion(team: int) -> ArrayMesh:
	var st := _begin(); var n := 14; var c: Color = TEAM[team]
	for s in n:
		var a := TAU * s / n + PI / 2 + PI / n; var b := a + TAU / n
		var u := Vector3(cos(a), 0, sin(a)); var v := Vector3(cos(b), 0, sin(b))
		var col := c if s % 2 == 0 else CREAM
		var up := Vector3.UP
		if s != n - 1: quad(st, v * 2.7, u * 2.7, u * 2.45 + up * 2.1, v * 2.45 + up * 2.1, col.darkened(.12))
		quad(st, v * 2.75 + up * 2.05, u * 2.75 + up * 2.05, u * 1.2 + up * 3.0, v * 1.2 + up * 3.0, col)
		quad(st, v * 1.2 + up * 3.0, u * 1.2 + up * 3.0, up * 4.3, up * 4.3, col)
		quad(st, v * 2.75 + up * 1.72, u * 2.75 + up * 1.72, u * 2.76 + up * 2.05, v * 2.76 + up * 2.05, CREAM if s % 2 == 0 else c)
	tube(st, Vector3.ZERO, Vector3(0, 5.2, 0), .06, .05, 5, WOOD)
	_cloth(st, Vector3(.05, 5.15, 0), 1.3, .55, c, true)
	return _done(st)

## Ridge tent, open towards +Z.
func tent(team: int) -> ArrayMesh:
	var st := _begin(); var c: Color = TEAM[team]
	for x in [-1.0, 1.0]:
		for k in 5:
			var z0 := -2.2 + k * .88; var z1 := z0 + .88
			var col: Color = c if k % 2 == 1 else CREAM
			var e := Vector3(x * 1.75, 0, 0); var m := Vector3(x * .78, 1.12, 0); var t := Vector3(0, 2.35, 0)
			var a := Vector3(0, 0, z0); var b := Vector3(0, 0, z1)
			if x > 0:
				quad(st, e + a, e + b, m + b, m + a, col); quad(st, m + a, m + b, t + b, t + a, col)
			else:
				quad(st, e + b, e + a, m + a, m + b, col); quad(st, m + b, m + a, t + a, t + b, col)
		var f := Vector3(0, 0, 2.2)
		quad(st, f + Vector3(x * 1.75, 0, 0), f + Vector3(x * 1.1, 0, .35), f + Vector3(x * .3, 1.75, .1), f + Vector3(x * .78, 1.12, 0), CREAM.darkened(.15))
		quad(st, f + Vector3(x * .3, 1.75, .1), f + Vector3(0, 2.35, 0), f + Vector3(0, 2.35, 0), f + Vector3(x * .78, 1.12, 0), CREAM.darkened(.15))
	quad(st, Vector3(1.75, 0, -2.2), Vector3(-1.75, 0, -2.2), Vector3(-.78, 1.12, -2.2), Vector3(.78, 1.12, -2.2), CREAM.darkened(.2))
	quad(st, Vector3(.78, 1.12, -2.2), Vector3(-.78, 1.12, -2.2), Vector3(0, 2.35, -2.2), Vector3(0, 2.35, -2.2), CREAM.darkened(.2))
	for z in [-2.3, 2.3]: tube(st, Vector3(0, 0, z), Vector3(0, 2.6, z), .05, .04, 5, WOOD)
	return _done(st)

## Cloth that hangs from `at` towards +X and waves more at its end.
func _cloth(st: SurfaceTool, at: Vector3, length: float, drop: float, col: Color, point := false) -> void:
	var n := 7
	for k in n:
		var a := float(k) / n; var b := float(k + 1) / n
		var ha := drop * (1 - a if point else 1.0); var hb := drop * (1 - b if point else 1.0)
		var mid := drop / 2 if point else 0.0
		var top := func(t: float, h: float) -> Vector3: return at + Vector3(t * length, -(mid - h / 2 if point else 0.0) - .12 * t * t * length, 0)
		var p0: Vector3 = top.call(a, ha); var p1: Vector3 = top.call(b, hb)
		var sway := [a * .8, b * .8, b * .8, a * .8]
		if point: quad(st, p0, p1, p1 - Vector3(0, hb, 0), p0 - Vector3(0, ha, 0), col, sway)
		else:
			for s in [[0., .16, CREAM], [.16, .84, col], [.84, 1., CREAM]]:
				var y0 := Vector3(0, -drop * float(s[0]), 0); var y1 := Vector3(0, -drop * float(s[1]), 0)
				quad(st, p0 + y0, p1 + y0, p1 + y1, p0 + y1, s[2], sway)

func banner(team: int) -> ArrayMesh:
	var st := _begin()
	tube(st, Vector3(0, -.3, 0), Vector3(0, 7.2, 0), .075, .05, 6, WOOD)
	tube(st, Vector3(0, 7.15, 0), Vector3(0, 7.55, 0), .11, .0, 5, Color(.62, .42, .10))
	_cloth(st, Vector3(.05, 7.0, 0), 2.7, 1.7, TEAM[team])
	var m := _done(st)
	if crests[team]: _crest(m, crests[team], Vector3(.05, 7.0, 0), 2.7, 1.7)
	return m

## The crest on both faces of a `_cloth`, as a second surface. It has the corners of the middle stripe, so that it bends where the cloth bends.
func _crest(m: ArrayMesh, pic: Texture2D, at: Vector3, length: float, drop: float) -> void:
	var st := _begin(); var side := drop * .68; var from := (length - side) * .5; var n := 7
	for face in [-1., 1.]:
		for k in n:
			var p := []; var uv := []; var sway := []
			for e: Vector2 in [Vector2(k, 0), Vector2(k + 1, 0), Vector2(k + 1, 1), Vector2(k, 1)]:
				var t := e.x / n
				p.append(at + Vector3(t * length, -.12 * t * t * length - drop * .16 - side * e.y, .012 * face))
				uv.append(Vector2((t * length - from) / side, e.y)); sway.append(t * .8)
			for i: int in ([0, 1, 2, 0, 2, 3] if face > 0. else [0, 2, 1, 0, 3, 2]):
				st.set_normal(Vector3(0, 0, face)); st.set_uv(uv[i]); st.set_uv2(Vector2(sway[i], 0)); st.add_vertex(p[i])
	st.commit(m)
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/crest.gdshader"); mat.set_shader_parameter("pic", pic)
	m.surface_set_material(m.get_surface_count() - 1, mat)

## Two sharpened stakes, tied and leaning outwards (+Z).
func stakes() -> ArrayMesh:
	var st := _begin()
	for k in 3:
		var x := (k - 1) * .55; var lean := .35 + .1 * (k % 2); var top := 1.9 + .2 * ((k * 2) % 3)
		tube(st, Vector3(x, -.3, 0), Vector3(x + .04, top, lean), .13, .11, 6, WOOD.lightened(.05 * k))
		tube(st, Vector3(x + .04, top, lean), Vector3(x + .05, top + .38, lean + .06), .11, 0, 6, Color(.42, .30, .17))
	tube(st, Vector3(-.85, .9, .28), Vector3(.85, .95, .28), .06, .06, 5, WOOD.darkened(.2))
	return _done(st)

func campfire() -> ArrayMesh:
	var st := _begin()
	for k in 7:
		var a := TAU * k / 7
		tube(st, Vector3(cos(a) * .62, -.1, sin(a) * .62), Vector3(cos(a) * .58, .16, sin(a) * .58), .17, .10, 5, Color(.20, .19, .18))
	for k in 5:
		var a := TAU * k / 5 + .3
		tube(st, Vector3(cos(a) * .45, .05, sin(a) * .45), Vector3(0, .5, 0), .07, .05, 5, WOOD.darkened(.45))
	return _done(st)

func torch() -> ArrayMesh:
	var st := _begin()
	tube(st, Vector3(0, -.3, 0), Vector3(0, 2.0, 0), .06, .05, 6, WOOD.darkened(.3))
	tube(st, Vector3(0, 1.9, 0), Vector3(0, 2.2, 0), .09, .16, 7, Color(.10, .09, .09))
	return _done(st)

## Tongues of living fire on cards that turn to the eye.
func flame() -> ArrayMesh:
	var m := ArrayMesh.new(); var fire := ShaderMaterial.new(); fire.shader = load("res://shaders/flame.gdshader")
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var idx := PackedInt32Array()
	for k: Array in [[-.20, .05, .55, .85], [.22, .03, .50, .75], [0., .0, .95, 1.25]]: # across, height of the root, width, height
		var i := v.size()
		for q: Vector2 in [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]: v.append(Vector3(k[0] + (q.x - .5) * k[2], k[1] + (1 - q.y) * k[3], 0)); uv.append(q)
		idx.append_array([i, i + 2, i + 1, i, i + 3, i + 2])
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_INDEX] = idx
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); m.custom_aabb = AABB(Vector3(-.8, 0, -.8), Vector3(1.6, 1.4, 1.6)); m.surface_set_material(0, fire)
	return m

func tuft() -> ArrayMesh:
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var idx := PackedInt32Array()
	for k in 5:
		var a := TAU * k / 5 + .4 * k; var d := Vector3(cos(a), 0, sin(a)); var s := Vector3(-d.z, 0, d.x)
		var h := .34 + .13 * ((k * 3) % 5) / 4.0; var o := d * .07 * (1 + k % 3); var w := .030
		var i := v.size()
		v.append_array([o - s * w, o + s * w, o + d * .05 - s * w * .8 + Vector3(0, h * .55, 0), o + d * .05 + s * w * .8 + Vector3(0, h * .55, 0), o + d * .17 + Vector3(0, h, 0)])
		uv.append_array([Vector2(0, 0), Vector2(1, 0), Vector2(0, .55), Vector2(1, .55), Vector2(.5, 1)])
		idx.append_array([i, i + 1, i + 2, i + 1, i + 3, i + 2, i + 2, i + 3, i + 4])
	return _raw(v, uv, idx)

func blossom() -> ArrayMesh:
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var idx := PackedInt32Array()
	for k in 3:
		var a := TAU * k / 3; var o := Vector3(cos(a), 0, sin(a)) * .13; var h := .34 + .07 * k
		var i := v.size()
		v.append_array([o - Vector3(.008, 0, 0), o + Vector3(.008, 0, 0), o + Vector3(0, h, 0)])
		uv.append_array([Vector2(0, 0), Vector2(1, 0), Vector2(.5, .85)])
		idx.append_array([i, i + 1, i + 2])
		for q in 4:
			var b := TAU * q / 4; var e := b + TAU / 5
			i = v.size()
			v.append_array([o + Vector3(0, h - .01, 0), o + Vector3(cos(b) * .052, h + .022, sin(b) * .052), o + Vector3(cos(e) * .052, h + .022, sin(e) * .052)])
			uv.append_array([Vector2(.5, 1), Vector2(0, 1), Vector2(1, 1)])
			idx.append_array([i, i + 1, i + 2])
	return _raw(v, uv, idx)

func _raw(v: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array) -> ArrayMesh:
	var a := []; a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m
