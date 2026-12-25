class_name Flames extends MultiMeshInstance3D
## Tongues of fire on burning men, two for each.
const MOST := 160

func _init() -> void:
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = Fireball.CODE
	var s := SphereMesh.new(); s.radius = .5; s.height = 1.0; s.radial_segments = 12; s.rings = 7; s.material = m
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.mesh = s; multimesh.instance_count = MOST; multimesh.visible_instance_count = 0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)

func draw(at: PackedVector3Array) -> void:
	var n := mini(at.size(), MOST / 2); multimesh.visible_instance_count = n * 2
	var t := Time.get_ticks_msec() * .001
	for i in n:
		var w := sin(t * 9.0 + i * 1.7) * .12
		multimesh.set_instance_transform(i * 2, Transform3D(Basis.from_euler(Vector3(w, i, w)).scaled(Vector3(.85, 1.5 + w, .85)), at[i] + Vector3(0, .85, 0)))
		multimesh.set_instance_transform(i * 2 + 1, Transform3D(Basis.from_euler(Vector3(-w, i + 2, w)).scaled(Vector3(.5, 1.1 - w * 2, .5)), at[i] + Vector3(w, 1.75, 0)))
