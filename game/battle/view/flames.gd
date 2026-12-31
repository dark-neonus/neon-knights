class_name Flames extends MultiMeshInstance3D
## Tongues of fire on burning men, three for each.
const MOST := 240

func _init() -> void:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/flame.gdshader")
	var q := QuadMesh.new(); q.center_offset = Vector3(0, .5, 0); q.material = m
	multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.mesh = q; multimesh.instance_count = MOST; multimesh.visible_instance_count = 0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)

func draw(sim: BattleSim, eye: Vector3, f: float) -> void: sim.draw_burning(multimesh, eye, f)
