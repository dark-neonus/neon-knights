class_name MagicView extends Node3D
## Everything one sees and hears of the hero's skills.
const HEAD := "shader_type spatial;\nrender_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;\nuniform vec3 colour : source_color = vec3(1.0);\nuniform float power = 1.0;\nfloat pw(float a, float b) { return pow(clamp(a, 0.0001, 1.0), b); }\n"
## Rings of blades around the hero.
const BLADES := HEAD + """void fragment() {
	float a = UV.x * 6.2832 - TIME * 17.0; float k = pw(0.5 + 0.5 * sin(a * 3.0), 5.0);
	float e = smoothstep(0.0, 0.25, UV.y) * smoothstep(1.0, 0.45, UV.y); float fine = 0.6 + 0.4 * sin(UV.y * 46.0 + a * 2.0);
	ALBEDO = mix(colour, vec3(1.0), k * 0.55) * k * e * fine * power * 1.5;
}"""
## Dome of light: honeycomb, brighter at its rim.
const DOME := HEAD + """varying vec3 at;
void vertex() { at = VERTEX; }
void fragment() {
	float rim = pw(1.0 - abs(dot(NORMAL, VIEW)), 2.5); vec2 p = vec2(atan(at.x, at.z) * 9.0, at.y * 1.25);
	float h = cos(p.x * 2.0) + cos(p.x + p.y * 1.73) + cos(p.x - p.y * 1.73); float cell = smoothstep(-0.9, -1.35, h);
	float wave = pw(0.5 + 0.5 * sin(at.y * 1.4 - TIME * 2.2), 6.0);
	ALBEDO = colour * (rim * 0.75 + cell * (0.16 + wave * 0.5) + 0.02) * power;
}"""
## Spiral on the ground that draws everything in.
const SPIRAL := HEAD + """void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p); float a = atan(p.y, p.x);
	float k = pw(0.5 + 0.5 * sin(a * 3.0 + 7.0 * log(r + 0.04) + TIME * 9.0), 2.0) * smoothstep(1.0, 0.55, r) * smoothstep(0.03, 0.2, r);
	ALBEDO = mix(colour, vec3(0.5, 0.6, 1.5), k * 0.5) * k * power * 1.4;
}"""
const FUNNEL := HEAD + """void fragment() {
	float k = pw(0.5 + 0.5 * sin(UV.x * 18.85 + UV.y * 9.0 + TIME * 11.0), 3.0) * smoothstep(0.0, 0.35, UV.y) * smoothstep(1.0, 0.7, UV.y);
	ALBEDO = colour * k * power * 0.55;
}"""
## Pale light around a summoned man.
const GHOST := HEAD + """void fragment() {
	float rim = pw(1.0 - abs(dot(NORMAL, VIEW)), 1.6);
	ALBEDO = colour * (rim * (0.55 + 0.25 * sin(UV.y * 22.0 - TIME * 6.0)) + 0.05) * smoothstep(1.0, 0.55, UV.y) * power * 0.45 * smoothstep(1.5, 7.0, length(VERTEX));
}"""
const BOLT := HEAD + "void fragment() { float k = 1.0 - abs(UV.y * 2.0 - 1.0); ALBEDO = (colour * k + vec3(1.0) * pw(k, 5.0)) * power * 2.4; }"
const BAT := """shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
void vertex() { float s = float(INSTANCE_ID); VERTEX.y += abs(VERTEX.x) * 1.1 * sin(TIME * (17.0 + mod(s, 5.0)) + s * 2.4); }
void fragment() { ALBEDO = vec3(0.035, 0.018, 0.05); }"""
const HUE := {"human": Color(.55, .8, 1), "elf": Color(.75, 1, .45), "necropolis": Color(.3, 1, .55)}
var battle: Battle
var _blades: Array[MeshInstance3D] = []
var _dome: MeshInstance3D
var _ghosts := MultiMeshInstance3D.new()
var _bats := MultiMeshInstance3D.new()
var _dark: ColorRect
var _light := OmniLight3D.new()
var _from := Vector3.ZERO


func _ready() -> void:
	var hue: Color = HUE[battle.options.race]
	for i in 3:
		var t := CylinderMesh.new(); t.top_radius = 3.9 - i * .55; t.bottom_radius = 3.5 - i * .5; t.height = .75; t.cap_top = false; t.cap_bottom = false; t.radial_segments = 48; t.rings = 1
		_blades.append(_thing(t, BLADES, [Color(1, .55, .35), Color(1, .8, .6), Color(.9, .9, 1)][i])); _blades[i].visible = false
	var s := SphereMesh.new(); s.radius = 9; s.height = 18; s.radial_segments = 64; s.rings = 32
	_dome = _thing(s, DOME, Color(.35, .8, 1)); _dome.visible = false
	var c := CapsuleMesh.new(); c.radius = .62; c.height = 2.7; c.radial_segments = 16; c.rings = 4; c.material = _mat(GHOST, hue)
	_many(_ghosts, c, 24)
	var b := SurfaceTool.new(); b.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w: float in [-1., 1.]:
		for v: Vector3 in [Vector3(0, 0, -.10), Vector3(0, 0, .13), Vector3(w * .2, 0, .02), Vector3(0, 0, -.10), Vector3(w * .2, 0, .02), Vector3(w * .24, 0, -.13), Vector3(w * .24, 0, -.13), Vector3(w * .2, 0, .02), Vector3(w * .52, 0, .10)]: b.add_vertex(v)
	var mesh := b.commit(); var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = BAT; mesh.surface_set_material(0, m)
	_many(_bats, mesh, 90)
	var layer := CanvasLayer.new(); layer.layer = -1; add_child(layer)
	_dark = ColorRect.new(); _dark.set_anchors_preset(Control.PRESET_FULL_RECT); _dark.color = Color(.12, .02, .2, 0); _dark.mouse_filter = Control.MOUSE_FILTER_IGNORE; layer.add_child(_dark)
	_light.omni_range = 16; _light.light_energy = 0; add_child(_light)


func _mat(code: String, c: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = code; m.set_shader_parameter("colour", c)
	return m


func _thing(mesh: PrimitiveMesh, code: String, c: Color, at := Vector3.ZERO) -> MeshInstance3D:
	mesh.material = _mat(code, c)
	var n := MeshInstance3D.new(); n.mesh = mesh; n.position = at; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)
	return n


func _many(n: MultiMeshInstance3D, mesh: Mesh, count: int) -> void:
	n.multimesh = MultiMesh.new(); n.multimesh.transform_format = MultiMesh.TRANSFORM_3D; n.multimesh.mesh = mesh; n.multimesh.instance_count = count; n.multimesh.visible_instance_count = 0
	n.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)


## Fades a thing out and removes it.
func _fade(n: MeshInstance3D, time: float, wait := 0.) -> void:
	var t := create_tween(); var m: ShaderMaterial = n.mesh.surface_get_material(0)
	if wait > 0: t.tween_interval(wait)
	t.tween_method(func(v: float) -> void: m.set_shader_parameter("power", v), 1.0, 0.0, time); t.tween_callback(n.queue_free)


func _flash(at: Vector3, c: Color, energy := 6.) -> void:
	_light.position = at + Vector3(0, 2.5, 0); _light.light_color = c; _light.light_energy = energy
	create_tween().tween_property(_light, "light_energy", 0., .7)


func draw(dt: float, part: float) -> void:
	var s: Vector4 = battle.sim.spells(); var p := battle.player; var alive: bool = p.state.get("alive", false)
	var at: Vector3 = p.state.pos if alive else Vector3.ZERO
	for i in 3:
		_blades[i].visible = alive and s.x > 0; _blades[i].position = at + Vector3(0, .8 + i * .5, 0)
	_dome.visible = alive and s.w > 0; _dome.position = at
	if _dome.visible: (_dome.mesh as SphereMesh).material.set_shader_parameter("power", minf(1., s.w * 1.5))
	var men: PackedVector3Array = battle.sim.guards(part)
	_ghosts.multimesh.visible_instance_count = mini(men.size(), 24)
	for i in mini(men.size(), 24): _ghosts.multimesh.set_instance_transform(i, Transform3D(Basis(), men[i] + Vector3(0, 1.2, 0)))
	var flying := alive and s.y > 0
	_bats.multimesh.visible_instance_count = 90 if flying else 0
	if flying:
		p.hands.visible = false
		var t := Time.get_ticks_msec() * .001; var basis := Basis(Vector3.UP, p.yaw + PI)
		for i in 90:
			var a := i * 2.4 + t * (1.4 + i % 4 * .3); var r := 2.6 + fmod(i * .73, 4.2)
			_bats.multimesh.set_instance_transform(i, Transform3D(basis.rotated(Vector3.UP, sin(a) * .5), p.cam.position + basis * Vector3(cos(a) * r, sin(a * 1.3) * r * .55 - .3, -fmod(i * 1.37, 9.) - 1.2)))
	elif alive and not p.hands.visible: p.hands.visible = true
	_dark.color.a = move_toward(_dark.color.a, .30 if flying else 0., dt * 1.2)


func show_skill(i: int, at: Vector3, second: bool) -> void:
	var fx: Node3D = battle.effects; var sounds: Node = battle.sounds; var hue: Color = HUE[battle.options.race]
	match i:
		1: sounds.own("swing", -2.0); fx._ring(at + Vector3(0, .3, 0), 5., Color(1, .5, .3), .5)
		5: sounds.own("swing", -3.0); fx.burst("dust", at)
		7: sounds.own("cast", 0.0); fx._ring(at + Vector3(0, .5, 0), 13., Color(1, .4, .1), 1.6)
		11:
			fx.blast(at, 10., battle.options.race); sounds.at(at, "blast", 8.0, .8); battle.hud.announce("Risen from the flames", 0); _flash(at, Color(1, .6, .2), 12.)
		13:
			fx._ring(at + Vector3(0, .3, 0), 15., Color(.5, .85, 1), .7); fx._ring(at + Vector3(0, .8, 0), 11., Color(.8, .95, 1), .5); sounds.own("cast", 0.0); _flash(at, Color(.5, .8, 1), 9.)
			for k in 6: fx.chill(at, k * TAU / 6, "human")
		16, 22:
			if second or i == 16:
				var c := CylinderMesh.new(); c.top_radius = .5; c.bottom_radius = 1.1 if second else 4.4; c.height = 5; c.cap_top = false; c.cap_bottom = false
				_fade(_thing(c, FUNNEL, hue if i == 16 else Color(.35, 1, .55), at + Vector3(0, 2.4, 0)), 1.2)
			else: fx._ring(at + Vector3(0, .3, 0), 20., Color(.35, 1, .55), 1.)
			if not second: sounds.own("horn", -4.0); _flash(at, hue)
		19:
			fx._ring(at + Vector3(0, .9, 0), 2.6, Color(.75, .4, 1), .4); fx.burst("dust", at + Vector3(0, .8, 0))
			if second: sounds.own("cast", -4.0); battle.player.cam.fov += 26.
		21: sounds.own("cast", -2.0); fx._ring(at + Vector3(0, .4, 0), 15., Color(1, .12, .2), .6)
		23:
			for k in 3: fx._ring(at + Vector3(0, .5 + k, 0), 19. - k * 4, Color(.6, .25, 1), .6 + k * .25)
			for k in 8: fx.chill(at, k * TAU / 8, "necropolis")
			sounds.own("cast", 2.0); battle.player._shake += .5
		24: sounds.own("cast", 0.0); fx._ring(at + Vector3(0, .8, 0), 4., Color(.5, .2, .8), .5)
		25: sounds.own("horn", 0.0); fx.wave(at, 6.); battle.player._shake += .8; _flash(at, Color(1, .4, .2), 9.)
		26:
			var q := QuadMesh.new(); q.size = Vector2(34, 34); q.orientation = PlaneMesh.FACE_Y
			_fade(_thing(q, SPIRAL, Color(1, .55, .2), at + Vector3(0, .8, 0)), .4, 3.7)
			var c := CylinderMesh.new(); c.top_radius = 6.5; c.bottom_radius = .7; c.height = 13; c.cap_top = false; c.cap_bottom = false; c.radial_segments = 32
			_fade(_thing(c, FUNNEL, Color(1, .6, .3), at + Vector3(0, 6.5, 0)), .4, 3.7); sounds.at(at, "cast", 8.0, .6)
		27: sounds.own("cast", -2.0); fx._ring(at + Vector3(0, .3, 0), 10., Color(.4, .85, 1), .7)


## One jump of lightning, or a stream of life.
func bolt(at: Vector3, first: bool, life: bool) -> void:
	if first: _from = at; return
	var a := _from; _from = at
	var c := Color(1, .1, .2) if life else Color(.35, .55, 1); var im := ImmediateMesh.new(); im.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _mat(BOLT, c))
	var eye := battle.player.cam.position; var n := maxi(4, int(a.distance_to(at) / 1.1)); var turns := 1 if life else 3
	for k in turns:
		var q := a; var wide := (.16 if life else .20) / (1 + k)
		for i in range(1, n + 1):
			var r := a.lerp(at, float(i) / n)
			if i < n: r += Vector3(randf() - .5, randf() - .5 + (.5 if life else 0.), randf() - .5) * (.5 if life else 1.1 + k * .5)
			var side := (r - q).cross(eye - q).normalized() * wide
			for v: Array in [[q - side, 0], [q + side, 1], [r + side, 1], [q - side, 0], [r + side, 1], [r - side, 0]]: im.surface_set_uv(Vector2(0, v[1])); im.surface_add_vertex(v[0])
			q = r
	im.surface_end()
	var m := MeshInstance3D.new(); m.mesh = im; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); _fade(m, .55 if life else .35, .08)
	battle.effects.burst("spark", at)
	if not life: battle.sounds.at(at, "blast", -4.0, 1.8); _flash(at, Color(.5, .7, 1), 7.)
