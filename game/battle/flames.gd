class_name Flames extends MultiMeshInstance3D
## Tongues of fire on burning men, three for each.
const MOST := 240

func _init() -> void:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/flame.gdshader")
	var q := QuadMesh.new(); q.center_offset = Vector3(0, .5, 0); q.material = m
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.mesh = q; multimesh.instance_count = MOST; multimesh.visible_instance_count = 0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)

func draw(at: PackedVector3Array) -> void:
	var n := mini(at.size(), MOST / 3); multimesh.visible_instance_count = n * 3
	for i in n:
		for k in 3:
			var a := i * 1.3 + k * 2.1; var high: float = [.35, .9, 1.35][k]
			multimesh.set_instance_transform(i * 3 + k, Transform3D(Basis.from_scale(Vector3([.75, .62, .5][k], [1.1, .95, .85][k], 1)), at[i] + Vector3(sin(a) * .16, high, cos(a) * .16)))
