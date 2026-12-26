extends Node3D
## Stand-in until game/world/world_view.gd exists.
func build(sim: BattleSim, _o: Dictionary) -> void:
	var n := int(sim.map_size() / 4); var h := sim.heights(); var w := n + 1
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in w * w: st.add_vertex(Vector3(i % w * 4, h[i], i / w * 4))
	for z in n:
		for x in n:
			var i := z * w + x
			for k in [i, i + 1, i + w, i + 1, i + w + 1, i + w]: st.add_index(k)
	st.generate_normals()
	var m := MeshInstance3D.new(); m.mesh = st.commit(); var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/terrain.gdshader"); m.material_override = mat; add_child(m)
	var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); e.sky.sky_material = ProceduralSkyMaterial.new(); e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = e; add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-42, 35, 0); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 120; add_child(sun)
