class_name Heap
## A low pile of broken stone (or wood), for what has no rubble model of its own.
const TONE := {"H": Color(.34, .32, .29), "E": Color(.26, .19, .12), "N": Color(.11, .10, .11)}
static var _rocks := {}

static func rock(race: String) -> Mesh:
	if not _rocks.has(race):
		var m := BoxMesh.new(); m.size = Vector3(1.3, .7, 1.0)
		var s := StandardMaterial3D.new(); s.albedo_color = TONE.get(race, TONE.H); s.roughness = 1.0; s.metallic_specular = .1
		m.material = s; _rocks[race] = m
	return _rocks[race]

static func make(wide: Vector2, high: float, race: String) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = rock(race)
	mm.instance_count = clampi(int(wide.x * wide.y * .5), 4, 90)
	var rng := RandomNumberGenerator.new(); rng.seed = int(wide.x * 31 + wide.y)
	for i in mm.instance_count:
		var u := rng.randf_range(-1, 1); var v := rng.randf_range(-1, 1)
		var y := high * maxf(1.0 - maxf(absf(u), absf(v)), 0.0) * rng.randf()
		var b := Basis.from_euler(Vector3(rng.randf_range(-.6, .6), rng.randf() * TAU, rng.randf_range(-.6, .6)))
		mm.set_instance_transform(i, Transform3D(b.scaled(Vector3.ONE * rng.randf_range(.5, 1.5) * minf(.4 + high * .4, 1.4)), Vector3(u * wide.x * .55, y + .15, v * wide.y * .55)))
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.visibility_range_end = 420
	return n
