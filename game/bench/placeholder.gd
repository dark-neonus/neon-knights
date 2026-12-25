class_name Placeholder
## Capsule soldier with baked procedural clips. It has the final triangle budget, so its cost is realistic.
const BONES := 11 # hips, chest, head, arms (upper, lower) x2, legs (upper, lower) x2
const PIVOT: Array[Vector3] = [Vector3(0, .95, 0), Vector3(0, 1.05, 0), Vector3(0, 1.5, 0),
	Vector3(.24, 1.42, 0), Vector3(.24, 1.14, 0), Vector3(-.24, 1.42, 0), Vector3(-.24, 1.14, 0),
	Vector3(.11, .92, 0), Vector3(.11, .5, 0), Vector3(-.11, .92, 0), Vector3(-.11, .5, 0)]
const PARENT: Array[int] = [-1, 0, 1, 1, 3, 1, 5, 0, 7, 0, 9]
const FPS := 30.0
const CLIPS := [["idle", 60, true], ["run", 20, true], ["melee", 27, false], ["shoot", 27, false], ["death", 30, false]]

static func pose(clip: String, t: float) -> Array[Vector3]:
	var r: Array[Vector3] = []
	r.resize(BONES)
	var s := sin(t * TAU)
	match clip:
		"idle":
			r[1].x = s * .03; r[3].x = -.3; r[5].x = -.3; r[4].x = -.6; r[6].x = -.6
		"run":
			r[1].x = .2; r[7].x = -s * .8; r[9].x = s * .8
			r[8].x = maxf(0, cos(t * TAU)) * 1.1; r[10].x = maxf(0, -cos(t * TAU)) * 1.1
			r[3].x = s * .7; r[5].x = -s * .7; r[4].x = -.9; r[6].x = -.9
		"melee":
			var k := smoothstep(0, .35, t) - 2.0 * smoothstep(.35, .5, t) + smoothstep(.6, 1, t)
			r[5].x = -1.2 - k * 1.3; r[6].x = -.5; r[1].y = k * .5; r[3].x = -.6; r[4].x = -.9
		"shoot":
			r[1].y = .6; r[3].x = -1.5; r[5].x = -1.4; r[6].x = -1.6 * smoothstep(0, .4, t) * (1 - smoothstep(.44, .5, t))
		"death":
			r[0].x = -1.5 * smoothstep(0, .8, t); r[7].x = .3 * t; r[8].x = .5 * t; r[3].z = 1.0 * t; r[5].z = -1.0 * t
	return r

static func bake(sim: BattleSim) -> ImageTexture:
	var rows := 0
	for c in CLIPS: rows += c[1]
	var img := Image.create(BONES * 3, rows, false, Image.FORMAT_RGBAF)
	var row := 0
	for id in CLIPS.size():
		var c: Array = CLIPS[id]
		sim.set_clip(id, row, c[1], FPS, c[2])
		for f in c[1]:
			var t: float = float(f) / (c[1] if c[2] else c[1] - 1)
			var rot := pose(c[0], t)
			var g: Array[Transform3D] = []
			for b in BONES:
				var origin := PIVOT[b] - (PIVOT[PARENT[b]] if b > 0 else Vector3.ZERO)
				if b == 0 and c[0] == "death": origin.y -= .8 * smoothstep(0, .8, t)
				var l := Transform3D(Basis.from_euler(rot[b]), origin)
				g.append(g[PARENT[b]] * l if b > 0 else l)
			for b in BONES:
				var m := g[b] * Transform3D(Basis(), -PIVOT[b])
				for k in 3:
					img.set_pixel(b * 3 + k, row, Color(m.basis.x[k], m.basis.y[k], m.basis.z[k], m.origin[k]))
			row += 1
	return ImageTexture.create_from_image(img)

static func mesh(kind: int, lod: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_custom_format(0, SurfaceTool.CUSTOM_RGBA_FLOAT)
	var steel := Color(.45, .47, .5); var skin := Color(.75, .52, .38); var brown := Color(.22, .12, .07)
	var cloth := Color(0, 0, 0, 0)
	var parts := [[0, Vector3(0, .98, 0), .17, .36, brown], [1, Vector3(0, 1.28, 0), .21, .56, cloth],
		[2, Vector3(0, 1.66, 0), .12, .28, skin], [2, Vector3(0, 1.75, 0), .14, .22, steel],
		[3, Vector3(.25, 1.3, 0), .07, .36, cloth], [4, Vector3(.25, 1.0, 0), .055, .36, skin],
		[5, Vector3(-.25, 1.3, 0), .07, .36, cloth], [6, Vector3(-.25, 1.0, 0), .055, .36, skin],
		[7, Vector3(.11, .72, 0), .09, .5, steel], [8, Vector3(.11, .26, 0), .075, .52, brown],
		[9, Vector3(-.11, .72, 0), .09, .5, steel], [10, Vector3(-.11, .26, 0), .075, .52, brown]]
	var seg: int = [14, 7, 4][lod]
	var rings: int = [4, 2, 1][lod]
	for p in parts:
		var c := CapsuleMesh.new()
		c.radius = p[2]; c.height = maxf(p[3], p[2] * 2.0); c.radial_segments = seg; c.rings = rings
		_add(st, c, Transform3D(Basis(), p[1]), p[0], p[4])
	var w := BoxMesh.new()
	w.size = [Vector3(.05, .05, .95), Vector3(.04, .04, 2.6), Vector3(.03, 1.4, .05), Vector3(.7, .06, .5)][mini(kind, 3)] if kind < 4 else Vector3(.08, .06, 1.2)
	_add(st, w, Transform3D(Basis(), Vector3(-.25, .82, .4 if kind != 2 else .1)), 6, Color(.35, .36, .4))
	return st.commit()

static func _add(st: SurfaceTool, m: PrimitiveMesh, x: Transform3D, b: int, col: Color) -> void:
	var a := m.get_mesh_arrays()
	for i in a[Mesh.ARRAY_INDEX]:
		var v: Vector3 = x * a[Mesh.ARRAY_VERTEX][i]
		var parent := maxi(PARENT[b], 0)
		var near := clampf(1.0 - v.distance_to(PIVOT[b]) / .12, 0, 1) * .5
		st.set_color(col); st.set_normal(x.basis * a[Mesh.ARRAY_NORMAL][i])
		st.set_custom(0, Color(b, parent, 1.0 - near, near))
		st.add_vertex(v)
