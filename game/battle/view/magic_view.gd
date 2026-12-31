class_name MagicView extends Node3D
## Everything one sees and hears of the heroes' skills. Numbers of the skills as in profile/skills.gd.
const HEAD := "shader_type spatial;\nrender_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;\nuniform vec3 colour : source_color = vec3(1.0);\nuniform float power = 1.0;\nuniform sampler2D noise : repeat_enable;\nfloat pw(float a, float b) { return pow(clamp(a, 0.0001, 1.0), b); }\n"
## Winds of a tornado: torn bands of dust, darker inside, light where lightning runs in them.
const FUNNEL := """shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D noise : repeat_enable; uniform float power = 1.0; uniform float turn = 1.0;
void vertex() { float h = UV.y; VERTEX.xz += vec2(sin(TIME * 2.3 + h * 5.0), cos(TIME * 1.9 + h * 4.0)) * (1.0 - h) * 0.9; }
void fragment() {
	float n = texture(noise, vec2(UV.x * 2.0 + TIME * 1.1 * turn + UV.y * 0.8, UV.y * 0.7 + TIME * 0.35)).r * 0.6 + texture(noise, vec2(UV.x * 5.0 + TIME * 2.3 * turn, UV.y * 1.8)).r * 0.4;
	float k = smoothstep(0.42, 0.72, n) * smoothstep(0.0, 0.12, UV.y) * smoothstep(1.0, 0.86, UV.y);
	ALBEDO = mix(vec3(0.16, 0.15, 0.15), vec3(0.62, 0.60, 0.58), smoothstep(0.45, 0.8, n)); ALPHA = k * 0.62 * power;
}"""
const HERO_SIZE := 1.5 # as in sim/mod.rs
const BOLT := HEAD + "void fragment() { float k = 1.0 - abs(UV.y * 2.0 - 1.0); ALBEDO = (colour * pw(k, 2.2) * 1.6 + vec3(1.0) * pw(k, 9.0) * 3.0) * power * (0.7 + 0.3 * sin(TIME * 90.0)); }"
## Swamp that lies on the ground.
const MIRE := """shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
uniform sampler2D noise : repeat_enable; uniform float power = 0.0;
varying vec3 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float r = length(UV * 2.0 - 1.0); float n = texture(noise, at.xz * 0.11 + vec2(TIME * 0.012, 0.0)).r; float m = texture(noise, at.xz * 0.31 - vec2(0.0, TIME * 0.03)).r;
	float edge = smoothstep(power, power - 0.16, r + (n - 0.5) * 0.35); float water = smoothstep(0.40, 0.58, n * 0.6 + m * 0.4);
	ALBEDO = mix(vec3(0.060, 0.045, 0.022), vec3(0.018, 0.030, 0.010), water); float slime = smoothstep(0.62, 0.70, m) * (1.0 - water); ALBEDO = mix(ALBEDO, vec3(0.10, 0.16, 0.03), slime * 0.7);
	ROUGHNESS = mix(0.75, 0.07, water); SPECULAR = 0.6; NORMAL_MAP = vec3(0.5 + (m - 0.5) * 0.5, 0.5 + (n - 0.5) * 0.5, 1.0); NORMAL_MAP_DEPTH = 0.35 * (1.0 - water) + 0.05; ALPHA = edge * 0.96;
}"""
const BAT := """shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
void vertex() { float s = float(INSTANCE_ID); VERTEX.y += abs(VERTEX.x) * 1.1 * sin(TIME * (17.0 + mod(s, 5.0)) + s * 2.4); }
void fragment() { ALBEDO = vec3(0.035, 0.018, 0.05); }"""
const FIRE := Color(1, .42, .10)
const GHOST := {"human": Color(.45, .72, 1), "elf": Color(.45, 1, .7), "necropolis": Color(1, .35, .4)} # light of the ghost horse
const SPARK := Color(.38, .60, 1)
const ICE := Color(.50, .82, 1)
const WAR := Color(1, .30, .14)
const WILD := Color(.45, 1, .30)
const SHADE := Color(.60, .26, 1)
const LIFE := Color(1, .08, .16)
const HUE := {"human": Color(.55, .8, 1), "elf": Color(.75, 1, .45), "necropolis": Color(.3, 1, .55)}
var battle: Battle
var wings := preload("res://battle/view/wings.gd").new()
var dash := preload("res://battle/view/fx/dash.gd").new()
const RAIN := 12 # the skill whose zone burns
var _burning := PackedVector3Array() # clumps of men on fire, ten times a second
var _burn_due := 0.
var _horse: GhostHorse # of the enemy's hero
var _bats := MultiMeshInstance3D.new()
var _dark: ColorRect
var _from := Vector3.ZERO
var _zones := {} # own number: {node, seen, ...}
var _clock := 0.
var _beat := 0 # twenty times a second
var _noise := preload("res://ui/art/skins/shared/noise.png")
static var _shaders := {}


func _ready() -> void:
	battle.effects.sim = battle.sim; wings.setup(battle.libs[0], battle.options.race, battle.effects); add_child(wings); battle.player.wings = wings
	dash.fx = battle.effects; add_child(dash)
	var b := SurfaceTool.new(); b.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w: float in [-1., 1.]:
		for v: Vector3 in [Vector3(0, 0, -.10), Vector3(0, 0, .13), Vector3(w * .2, 0, .02), Vector3(0, 0, -.10), Vector3(w * .2, 0, .02), Vector3(w * .24, 0, -.13), Vector3(w * .24, 0, -.13), Vector3(w * .2, 0, .02), Vector3(w * .52, 0, .10)]: b.add_vertex(v)
	var mesh := b.commit(); mesh.surface_set_material(0, _mat(BAT, Color.WHITE))
	_bats.multimesh = MultiMesh.new(); _bats.multimesh.transform_format = MultiMesh.TRANSFORM_3D; _bats.multimesh.mesh = mesh; _bats.multimesh.instance_count = 36; _bats.visible = false
	_bats.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 9000); _bats.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_bats)
	var layer := CanvasLayer.new(); layer.layer = -1; add_child(layer) # the world pales while nobody sees him
	_dark = ColorRect.new(); _dark.set_anchors_preset(Control.PRESET_FULL_RECT); _dark.color = Color(.10, .03, .2, 0); _dark.mouse_filter = Control.MOUSE_FILTER_IGNORE; layer.add_child(_dark)


func _mat(code: String, c: Color) -> ShaderMaterial:
	if not _shaders.has(code): _shaders[code] = Shader.new(); _shaders[code].code = code
	var m := ShaderMaterial.new(); m.shader = _shaders[code]; m.set_shader_parameter("colour", c); m.set_shader_parameter("noise", _noise)
	return m


func _thing(mesh: Mesh, m: Material, at := Vector3.ZERO, shadow := false) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = mesh; n.material_override = m; n.position = at; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)
	return n


func _shake(at: Vector3, k: float) -> void: battle.player._shake += k * clampf(1 - at.distance_to(battle.player.cam.position) / 45., 0, 1)


## The horse under the enemy's hero.
func _champion(dt: float, part: float) -> void:
	var h := battle.sim.enemy_hero(part)
	if h.is_empty(): return
	if not _horse: _horse = GhostHorse.new(battle.options.enemy_race); add_child(_horse); _horse.scale = Vector3.ONE * HERO_SIZE; _horse._mat.set_shader_parameter("dense", .5)
	_horse.ride(dt, h[0] > 0 and h[6] == 2, Vector3(h[1], h[2] + GhostHorse.EYES.y * HERO_SIZE, h[3]), h[7] + PI, h[8])


func draw(dt: float, part: float) -> void:
	_champion(dt, part)
	_clock += dt; var beat := int(_clock * 20); var fresh := beat != _beat; _beat = beat
	var s: PackedFloat32Array = battle.sim.magic_state(); var p := battle.player; var alive: bool = p.state.get("alive", false); var fx := battle.effects; var S := fx.Specks
	var was := wings.on; wings.on = alive and s[4] > 0; wings.dash = s[5]
	if alive and not wings.on and wings._far <= .3 and not p.hands.visible: p.hands.visible = true
	if was and not alive: wings._far = 0; wings.visible = false
	_bats.visible = wings.visible and battle.options.race == "necropolis" and alive
	if _bats.visible:
		for i in 36:
			var a := i * 2.4 + _clock * (1.6 + i % 4 * .4); var r := 1.7 + fmod(i * .73, 2.4)
			_bats.multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, -a), p.state.pos + Vector3(cos(a) * r, 1.6 + sin(a * 1.3 + i) * r * .6, sin(a) * r)))
	_dark.color.a = move_toward(_dark.color.a, .22 if alive and s[3] > 0 else 0., dt)
	if fresh: # breath of the spirits
		for m: ShaderMaterial in p.hands._mats.values(): m.set_shader_parameter("gore", fx.blade)
		var men: PackedFloat32Array = battle.sim.guards(part)
		for i in range(0, men.size(), 7):
			if (beat + i) % 5 or men[i + 6] < 1: continue
			var at := Vector3(men[i], men[i + 1], men[i + 2])
			if at.distance_to(p.cam.position) < 70: S; fx.specks.add(S.WISP, at + Vector3(randf() - .5, randf() * men[i + 4] * .8, randf() - .5), Vector3(0, .9, 0), HUE[battle.sounds.races[int(men[i + 5])]], 1.1, .22, .7, 1., .3, .45)
		if alive and s[2] > 0: fx.specks.add(S.WISP, p.state.pos + Vector3(randf() - .5, .3, randf() - .5) * 2., Vector3(0, 3, 0), WAR, .8, .3, .9, 1., 1., .8)
		var balls := battle.sim.fireballs(part) # smoke and sparks behind them
		for i in mini(balls.size(), 24):
			var at := Vector3(balls[i].x, balls[i].y, balls[i].z)
			if at.distance_to(p.cam.position) > 110: continue
			var c: Color = Fireball.HUES[battle.sounds.races[int(balls[i].w)]][3]
			fx.specks.add(S.FIRE, at, fx._any(.5), c, .55, .4, .8, 1., .8, 1.8); for k in 2: fx.specks.add(S.SPARK, at, fx._any(2.5), c, randf_range(.5, 1.1), .022, .01, 1., -5., 4.)
	_field(dt, fresh)
	_dashes(dt, part, s, alive)
	_fires(dt, part)


## Everyone who dashes: the player's own hero, seen from behind or through his eyes, and the others.
func _dashes(dt: float, part: float, s: PackedFloat32Array, alive: bool) -> void:
	var p := battle.player; var eye := p.cam.global_position; dash.begin()
	if not dash.own.get_parent(): p.cam.add_child(dash.own)
	if alive and s[5] > 0:
		var v: Vector2 = p.state.vel; var way := Vector3(v.x, sin(p.pitch) * v.length(), v.y).normalized()
		if way == Vector3.ZERO: way = Vector3(sin(p.yaw), 0, cos(p.yaw))
		if wings.on: dash.flyer(-1, p.state.pos, way, battle.options.race, true, dt, eye)
		else: dash.through_eyes(battle.options.race, p.state.kind == Player.HERO, dt)
	var d: PackedFloat32Array = battle.sim.dashers(part)
	for i in range(0, d.size(), 8):
		dash.flyer(i, Vector3(d[i], d[i + 1], d[i + 2]), Vector3(d[i + 3], d[i + 4], d[i + 5]), battle.sounds.races[int(d[i + 6])], d[i + 7] > 0, dt, eye)

## Light of all that burns: balls in flight, burning men, burning ground.
func _fires(dt: float, part: float) -> void:
	var fx := battle.effects; var fire := fx.fire; var eye := battle.player.cam.global_position; var t := _clock
	var world: Node = battle.world
	fire.dark = world.dark() if world.has_method("dark") else 1. if world.has_method("is_night") and world.is_night() else .25
	_burn_due -= dt
	if _burn_due <= 0.:
		_burn_due = .1; var cells := {}
		for at: Vector3 in battle.sim.burning(part):
			var key := Vector2i(int(at.x / 6.), int(at.z / 6.))
			var c: Vector4 = cells.get(key, Vector4.ZERO); cells[key] = c + Vector4(at.x, at.y, at.z, 1)
		_burning = PackedVector3Array()
		for c: Vector4 in cells.values(): _burning.append(Vector3(c.x, c.y, c.z) / c.w + Vector3(0, minf(c.w, 3.) * .25, 0))
	for i in _burning.size():
		fire.add(_burning[i] + Vector3(0, 1.5, 0), Color(1, .45, .12), 1.8 + .35 * sin(t * 13. + i * 2.1) * sin(t * 7.3 + i), 22., .8)
	for q: Dictionary in _zones.values():
		if q.skill == RAIN: fire.add((q.node as Node3D).position + Vector3(0, 2.5, 0), FIRE, 2.6 + .5 * sin(t * 11.) * sin(t * 5.7), 20.)
	var men: PackedFloat32Array = battle.sim.casters(part); var cam := battle.player.cam
	for i in range(0, men.size(), 8): # magic in the hands of mages and heroes, and ghost horses, light those about them
		var people: String = battle.sounds.races[int(men[i + 3])]; var k := men[i + 5] * (1. + .1 * sin(t * 11. + i) * sin(t * 6.1 + i)); var at := Vector3(men[i], men[i + 1], men[i + 2]); var mine := men[i + 6] > 0.
		if men[i + 7] > 0.: fire.add(at + Vector3(0, 1.3, 0) + (Vector3(sin(battle.player.yaw), 0, cos(battle.player.yaw)) * 2.6 if mine else Vector3.ZERO), GHOST[people].lerp(Color.WHITE, .35), 11., 14.)
		if men[i + 7] > 0. and k < .551: continue
		var c: Color = HUE[people] if k > .85 else ICE if int(men[i + 4]) == 9 else (Fireball.HUES[people][3] as Color).lerp(Color.WHITE, .3)
		if mine: fire.add(cam.global_position - cam.global_basis.z * 1.6 + cam.global_basis.x * .5, c, (8. if k > .85 else 3.5 + 6. * battle.player.hands.charge) * k * 1.2, 10. + 7. * k)
		else: fire.add(at + Vector3(0, 2., 0), c, 6.5 * k, 8. + 6. * k)
	var balls := battle.sim.fireballs(part); fire.clear_cards()
	for i in balls.size():
		var at := Vector3(balls[i].x, balls[i].y, balls[i].z); var c: Color = Fireball.HUES[battle.sounds.races[int(balls[i].w)]][3]
		if at.distance_squared_to(eye) > 22500.: continue
		fire.add(at, c, 4.5, 13.)
		if fire.lit(at): continue
		var ground := Vector3(at.x, battle.sim.floor(at.x, at.y, at.z), at.z); var high := at.y - ground.y
		if high < 9.: fire.card(ground, fx._up(ground), c * (.6 * (1. - high / 9.) * lerpf(.3, 1., fire.dark)), 2.5 + high * .4)
	battle.torches.draw(battle.sim, fire, eye, part)
	fire.show_cards(); fire.update(dt, eye)


# --- what lies on the field -------------------------------------------------------------------------------------------
func _field(dt: float, fresh: bool) -> void:
	var z: PackedFloat32Array = battle.sim.zones(); var fx := battle.effects; var S := fx.Specks
	for q: Dictionary in _zones.values(): q.seen = false
	for i in range(0, z.size(), 10):
		var at := Vector3(z[i + 2], z[i + 3], z[i + 4]); var key := int(z[i + 9]); var skill := int(z[i]); var people: String = battle.sounds.races[int(z[i + 1])]
		if not _zones.has(key): _zones[key] = {"node": _lay(skill, at, z[i + 5], z[i + 8], people), "skill": skill}
		var q: Dictionary = _zones[key]; q.seen = true; var n: Node3D = q.node; var share: float = minf(z[i + 6] * 1.8, 1.) * clampf(z[i + 7] * 1.2, 0, 1)
		match skill:
			13:
				n.position = at
				for c: MeshInstance3D in n.get_children(): c.material_override.set_shader_parameter("power", share)
				if fresh:
					for k in 3:
						var a := randf() * TAU; var d := Vector3(cos(a), 0, sin(a)); fx.specks.add(S.SMOKE, at + d * randf_range(1, 4) + Vector3(0, .4, 0), Vector3(d.z, .5, -d.x) * 7. - d * 3., Color(.42, .36, .28), 1.1, .6, 2., 1.2, 2., .5)
						fx.specks.add(S.SHARD, at + d * 3., Vector3(d.z, 0, -d.x) * 11. + Vector3(0, randf_range(5, 13), 0) - d * 4., Color(.2, .15, .09), 1.5, .11, .09, .5, -3., 0.)
					if randf() < .10: _spark(at + Vector3(randf() - .5, 2, randf() - .5), at + Vector3(randf_range(-3, 3), 12, randf_range(-3, 3)), SPARK, .10); fx.flash(at + Vector3(0, 7, 0), SPARK, 5., 22., .2)
			17:
				((n as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("power", share)
				if fresh and randf() < .5: var p := at + Vector3(randf() - .5, 0, randf() - .5) * z[i + 8] * 1.3; p.y = battle.sim.height(p.x, p.z) + .05; fx.specks.add(S.DROP, p, Vector3(0, 1.3, 0), Color(.07, .10, .03), .4, .12, .22, 1., -3.); fx.specks.add(S.SMOKE, p, Vector3(0, .3, 0), Color(.22, .30, .12), 2.2, .5, 1.8, 1., .1, .22)
			18: n.scale.y = maxf(.02, minf(1., z[i + 6] * 3.2) * clampf(z[i + 7] * 1.5, 0, 1))
			26:
				if fresh and _beat % 2 == 0 and z[i + 7] > 2.:
					var a := randf() * TAU; var l := sqrt(randf()) * z[i + 8] * .9; var p := at + Vector3(cos(a) * l, 0, sin(a) * l); p.y = battle.sim.height(p.x, p.z) + randf_range(.8, 3.4)
					fx.specks.add(S.SMOKE, p, fx._any(.5), Color(.075, .06, .10), 5., 3., 6.5, .6, .02, .95); if randf() < .3: fx.specks.add(S.WISP, p, fx._any(.8), SHADE, 2.4, .4, 1.6, 1., .1, .5)
			6: n.scale.y = clampf(z[i + 7] * 2., 0.01, 1)
			12: if fresh and _beat % 3 == 0: var a := randf() * TAU; fx.specks.add(S.WISP, at + Vector3(cos(a), 0, sin(a)) * 12. * sqrt(randf()) + Vector3(0, .3, 0), Vector3(0, 3, 0), FIRE, .9, .2, .8, 1., 1., .8)
	for key: int in _zones.keys(): if not _zones[key].seen: (_zones[key].node as Node).queue_free(); _zones.erase(key)


func _lay(skill: int, at: Vector3, yaw: float, size: float, people: String) -> Node3D:
	match skill:
		13:
			var all := Node3D.new(); all.position = at; add_child(all)
			for k in 3:
				var c := CylinderMesh.new(); c.top_radius = 5.4 - k * 1.5; c.bottom_radius = 1.5 - k * .4; c.height = 15; c.cap_top = false; c.cap_bottom = false; c.radial_segments = 28; c.rings = 12
				var n := _thing(c, _mat(FUNNEL, Color.WHITE), Vector3(0, 7.3, 0)); (n.material_override as ShaderMaterial).set_shader_parameter("turn", 1. + k * .5); n.reparent(all, false)
			return all
		17:
			var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var n := 18
			for i in n + 1: for k in n + 1:
				var u := Vector2(i, k) / n; var x := (u.x * 2 - 1) * size * 1.1; var y := (u.y * 2 - 1) * size * 1.1
				st.set_uv(u); st.set_normal(Vector3.UP); st.set_tangent(Plane(1, 0, 0, 1)); st.add_vertex(Vector3(x, battle.sim.height(at.x + x, at.z + y) - at.y + .07, y))
			for i in n: for k in n: var o := i * (n + 1) + k; for v: int in [o, o + n + 1, o + 1, o + 1, o + n + 1, o + n + 2]: st.add_index(v)
			return _thing(st.commit(), _mat(MIRE, Color.WHITE), at)
		18: return _wall(at, yaw, size, people)
		6: return _banner(at, yaw)
	var none := Node3D.new(); add_child(none); return none


## Ice for humans, thorny stems for elves, bones for the dead.
func _wall(at: Vector3, yaw: float, size: float, people: String) -> Node3D:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var side := Vector3(cos(yaw), 0, -sin(yaw)); var front := Vector3(sin(yaw), 0, cos(yaw)); var rng := RandomNumberGenerator.new(); rng.seed = 5
	var stem := func(way: PackedVector3Array, r0: float, r1: float, n: int) -> void: # tube along a way
		for i in way.size() - 1:
			var d := (way[i + 1] - way[i]).normalized(); var u := d.cross(Vector3(.3, .2, .9)).normalized(); var v := d.cross(u); var a := lerpf(r0, r1, float(i) / (way.size() - 1)); var b := lerpf(r0, r1, float(i + 1) / (way.size() - 1))
			for k in n:
				var p := u * cos(k * TAU / n) + v * sin(k * TAU / n); var q := u * cos((k + 1) * TAU / n) + v * sin((k + 1) * TAU / n)
				for w: Vector3 in [way[i] + p * a, way[i + 1] + p * b, way[i] + q * a, way[i] + q * a, way[i + 1] + p * b, way[i + 1] + q * b]: st.add_vertex(w)
	var m := StandardMaterial3D.new(); var n := int(size * (2.4 if people != "elf" else 1.8))
	for i in n:
		var l := (i + .5) / n * 2. - 1.; var foot := side * l * size + front * rng.randf_range(-.45, .45); foot.y = battle.sim.height(at.x + foot.x, at.z + foot.z) - at.y - .3; var high := rng.randf_range(2.1, 3.7) * (1. - .35 * absf(l))
		if people == "elf":
			var way := PackedVector3Array(); var bend := rng.randf() * TAU
			for k in 9: var u := k / 8.; way.append(foot + Vector3(0, sin(u * PI * .62) * high, 0) + (side * cos(bend + u * 5.) + front * sin(bend + u * 5.)) * (.25 + u * .75))
			stem.call(way, .15, .03, 6)
			for k in range(1, 8): var out := (side * rng.randf_range(-1, 1) + front * rng.randf_range(-1, 1) + Vector3(0, .3, 0)).normalized(); stem.call(PackedVector3Array([way[k], way[k] + out * .42]), .05, .0, 4)
		else:
			var lean := side * rng.randf_range(-.5, .5) + front * rng.randf_range(-.35, .35)
			if people == "human": stem.call(PackedVector3Array([foot, foot + lean * .7 + Vector3(0, high * .72, 0), foot + lean + Vector3(0, high, 0)]), rng.randf_range(.30, .48), .0 if i % 2 else .05, 6)
			else: var curve := front * rng.randf_range(-.7, .7); stem.call(PackedVector3Array([foot, foot + Vector3(0, high * .35, 0) + curve * .7, foot + Vector3(0, high * .7, 0) + curve, foot + Vector3(0, high, 0) + lean * .4]), .17, .015, 6)
	st.generate_normals()
	if people == "human": m.albedo_color = Color(.55, .80, .96, .86); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS; m.roughness = .08; m.metallic_specular = .9; m.rim_enabled = true; m.rim = 1.; m.emission_enabled = true; m.emission = Color(.10, .28, .45)
	elif people == "elf": m.albedo_color = Color(.13, .17, .06); m.roughness = .8; m.rim_enabled = true; m.rim_tint = .8
	else: m.albedo_color = Color(.68, .62, .48); m.roughness = .7
	return _thing(st.commit(), m, at, true)


func _banner(at: Vector3, yaw: float) -> Node3D:
	var pole: Node3D = (load("res://assets/shared/units/X-P00.glb") as PackedScene).instantiate(); pole.position = at; pole.scale = Vector3.ONE * 1.25; pole.rotation.y = yaw; var c := _mat(Army.FLAG, Color.WHITE)
	c.set_shader_parameter("atlas", load("res://assets/human/units/atlas.png")); c.set_shader_parameter("team", Army.TEAMS[0])
	for mi: MeshInstance3D in pole.find_children("*", "MeshInstance3D", true, false): mi.material_override = c
	var all := Node3D.new(); add_child(all); all.position = at; pole.position = Vector3.ZERO; all.add_child(pole); return all


# --- moments ----------------------------------------------------------------------------------------------------------
## Light that rises where someone appears.
func _rise(at: Vector3, c: Color, big := 1.) -> void:
	var fx := battle.effects; var S := fx.Specks
	for i in 9: var a := i * .7; fx.specks.add(S.WISP, at + Vector3(cos(a) * .5, .2, sin(a) * .5) * big, Vector3(-sin(a) * 1.2, randf_range(1.5, 4.5), cos(a) * 1.2) * big, c, .9, .35 * big, .9 * big, 1.6, .5, 1.5)
	fx.specks.add(S.GLOW, at + Vector3(0, 1.1 * big, 0), Vector3.ZERO, c, .4, 1.5 * big, 3.2 * big, 1., 0., 2.); fx.sparks(at + Vector3(0, .4, 0), 6, 3.5 * big, c, .8, .018, 1.4, -2.)


func _called(n: int, c: Color, big := 1.) -> void:
	var men: PackedFloat32Array = battle.sim.guards(1.); var fx := battle.effects
	for i in range(maxi(0, men.size() - n * 7), men.size(), 7): var at := Vector3(men[i], men[i + 1], men[i + 2]); _rise(at, c, big); if n < 9: fx.mark(7, at, 1.1 * big, c, 3.5, 5.)


## `b`: 1 for a second place, 2 for the dash.
func show_skill(i: int, at: Vector3, b: float) -> void:
	var fx := battle.effects; var S := fx.Specks; var sounds: Node = battle.sounds; var hue: Color = HUE[battle.options.race]; var up := Vector3.UP; var second := b > 0
	match i:
		3: sounds.own("swing", -3.0); fx.puffs(at, 9, 5., Color(.42, .35, .25), 1., 1., .7); fx.ring(at + up * .2, 3.5, WAR, .4); battle.player._shake += .3
		4:
			if not second: sounds.own("wave", 0.0); battle.player._shake += .5; fx.ring(at + up * .2, 4., WAR, .4); return
			sounds.at(at, "wave", 1.0, .8); fx.mark(6, at, 2.8, Color(.05, .035, .03), 12., 0.); fx.mark(6, at, 1.9, WAR, 6., 9.); _shake(at, .22)
			for k in 12: fx.specks.add(S.SHARD, at + fx._any(.9) * Vector3(1, 0, 1), Vector3(randf_range(-2, 2), randf_range(4, 10), randf_range(-2, 2)), Color(.19, .14, .09), 1.3, randf_range(.12, .38), .16, .3, -11., 0.)
			fx.puffs(at, 4, 3., Color(.34, .27, .18), 1.3, 1.5, .8, 2.); fx.sparks(at + up * .3, 9, 7., FIRE, .8, .03, 1.); fx.specks.add(S.GLOW, at + up * .4, Vector3.ZERO, WAR, .5, 2., 3., 1., 0., 2.)
		5:
			sounds.own("horn", 0.0); fx.wave(at, 6.); battle.player._shake += .8; fx.flash(at + up * 3, WAR, 10., 18., .9)
			for k in 26: var a := k * .5; fx.specks.add(S.WISP, at + Vector3(cos(a) * 1.6, k * .12, sin(a) * 1.6), Vector3(-sin(a) * 3., 3., cos(a) * 3.), WAR, 1.1, .5, 1.6, 1.4, 0., 1.6, k * .015)
		6: sounds.own("horn", 1.0); fx.flash(at + up * 2, WAR.lerp(Color.GOLD, .5), 7., 16., .8); fx.ring(at + up * .2, 6., Color(1, .7, .3), .6); fx.mark(7, at, 4.6, Color(1, .55, .2), 5., 5.); fx.wave(at, 2.5); _called(8, Color(1, .65, .3))
		9:
			fx.blast(at, 10., battle.options.race); sounds.at(at, "blast", 8.0, .8); battle.hud.announce("Risen from the flames", 0)
			for k in 24: var a := k * TAU / 24.; fx.specks.add(S.FIRE, at + up, Vector3(cos(a) * 11., 6. * absf(sin(a * 2.)), sin(a) * 11.), FIRE, 1.1, .8, 2., 1.6, 1., 3.)
		10: sounds.own("cast", -3.0)
		11:
			sounds.own("cast", 0.0); fx.flash(at + up * 2, ICE, 10., 22., .7); fx.ring(at + up * .3, 15., ICE, .65); fx.ring(at + up * .7, 10., Color(.8, .95, 1), .45); fx.shock(at + up, 13.); fx.mark(5, at, 13., Color(.72, .88, 1), 9., .5); battle.player._shake += .35
			for k in 90: var a := randf() * TAU; var d := Vector3(cos(a), randf() * .25, sin(a)); fx.specks.add(S.SHARD, at + d * randf_range(1, 5) + up * .6, d * randf_range(8, 24) + up * 2.5, Color(.62, .84, 1), randf_range(.6, 1.1), randf_range(.06, .2), .03, 1.6, -7., 1.1)
			for k in 22: var a := k * TAU / 22.; fx.specks.add(S.SMOKE, at + Vector3(cos(a) * 2, .5, sin(a) * 2), Vector3(cos(a), 0, sin(a)) * 20., Color(.75, .88, 1), 1.3, 1., 3.2, 2., .2, .5)
		12: sounds.own("cast", 0.0); fx.mark(7, at, 12., FIRE, 5., 6.); fx.ring(at + up * .4, 13., FIRE, 1.4); fx.flash(at + up * 5, FIRE, 5., 30., 1.4)
		13: sounds.at(at, "cast", 8.0, .6); fx.puffs(at, 12, 7., Color(.42, .36, .28), 1.8, 1.8)
		16: sounds.own("cast", -1.0, ); fx.flash(at + up * 2, hue, 7., 14., .7); _called(8, hue)
		17: sounds.at(at, "cast", 3.0, .7); fx.puffs(at, 14, 9., Color(.20, .24, .10), 1.6, 1.8, .7); fx.ring(at + up * .2, 12., Color(.35, .5, .12), .8)
		18:
			sounds.at(at, "wave", 1.0, 1.2); var yaw := battle.player.yaw; var c: Color = {"human": ICE, "elf": WILD, "necropolis": Color(.7, .65, .5)}[battle.options.race]; _shake(at, .4)
			for k in 17: var p := at + Vector3(cos(yaw), 0, -sin(yaw)) * (k - 8.); fx.puffs(p, 2, 1.6, Color(.36, .29, .2), .9, 1.2, .7); fx.specks.add(S.GLOW, p + up, Vector3.ZERO, c, .5, 1.2, 2., 1., 0., 1.); fx.sparks(p, 3, 5., c, .7, .02, 1.3)
		19: sounds.own("horn", 1.0); sounds.own("hoof", 0.0); fx.flash(at + up * 2, hue, 8., 20., .8); _called(10, hue, 1.5); battle.player._shake += .4
		20: sounds.at(at, "wave", 5.0, .5); fx.mark(7, at, 4., hue, 6., 7.); fx.wave(at, 5.); fx.flash(at + up * 3, hue, 9., 20., 1.); _called(1, hue, 2.6); _shake(at, .9)
		29: # Healing Light: it rises round the healed; round the hero himself only on the ground, so that nothing covers his view
			var c := Color(.45, 1, .55).lerp(SHADE, .4) if battle.options.race == "necropolis" else Color(1, .85, .45)
			if second: _rise(at, c, .7)
			else:
				sounds.own("cast", -3.0); fx.flash(at + up * 2.5, c, 5., 12., 1.2); fx.ring(at + up * .2, 10., c, .9)
				for k in 24: var a := k * TAU / 24.; fx.specks.add(S.WISP, at + Vector3(cos(a) * 2.6, .1, sin(a) * 2.6), Vector3(0, randf_range(.6, 1.6), 0), c, 1.6, .2, .5, 1., 0., .8, k * .05)
		30: sounds.own("cast", -5.0, 1.5); fx.ring(at + up * .2, 3.5, Color(.7, .85, 1), .4)
		14: _rise(at, hue) # a summoned man leaves
		23:
			fx.ring(at + up * .9, 2.8, SHADE, .35); fx.shock(at + up, 3.)
			for k in 14: fx.specks.add(S.SMOKE, at + up * randf_range(.2, 2.) + fx._any(.3), fx._any(2.2), Color(.07, .04, .12), .9, .4, 1.4, 2.5, .5, .85); fx.specks.add(S.WISP, at + up * randf() * 2, fx._any(2.), SHADE, .7, .3, .9, 2., 0., 1.4)
			fx.flash(at + up, SHADE, 5., 9., .35)
			if second: sounds.own("cast", -4.0); battle.player.cam.fov += 26.
		24: sounds.own("cast", -2.0); fx.ring(at + up * .4, 15., LIFE, .55); fx.flash(at + up * 2, LIFE, 6., 14., .7)
		25: sounds.own("cast", -2.0); _called(3, SHADE, 1.2); for k in 20: fx.specks.add(S.SMOKE, at + up + fx._any(.6), fx._any(3.4), Color(.07, .04, .12), 1.4, .7, 2.4, 2., .4, .9)
		26: sounds.at(at, "cast", 5.0, .5); fx.ring(at + up * .5, 18., SHADE, .9); for k in 34: var a := k * 2.4; var l := sqrt(k / 34.) * 16.; fx.specks.add(S.SMOKE, at + Vector3(cos(a) * l * .4, 1.6, sin(a) * l * .4), Vector3(cos(a), 0, sin(a)) * l * .7, Color(.075, .06, .10), 6., 2., 6.5, 1.2, .02, .95)
		27:
			if second: fx.puffs(at, 3, 1.2, Color(.2, .17, .12), .7, 1.2); _rise(at, Color(.35, 1, .55)); fx.mark(7, at, 1.2, Color(.3, 1, .5), 3., 5.)
			else: fx.ring(at + up * .3, 20., Color(.35, 1, .55), .9); sounds.own("horn", -4.0); fx.flash(at + up * 2, Color(.35, 1, .55), 6., 20., .9)
		28:
			if b > 1: sounds.own("swing", 2.0); battle.player._shake += .35; fx.shock(at + up * 1.5, 4.); fx.flash(at + up, hue, 6., 12., .4); return
			sounds.own("cast", 0.0); sounds.own("swing", 0.0, ); var c: Color = {"human": Color(1, .86, .5), "elf": Color(.6, 1, .35), "necropolis": Color(.85, .08, .18)}[battle.options.race]
			fx.flash(at + up * 2, c, 12., 20., .8); fx.ring(at + up * .3, 7., c, .55); fx.shock(at + up * 1.5, 6.); fx.specks.add(S.GLOW, at + up * 1.6, Vector3.ZERO, c, .45, 4., 8., 1., 0., 4.); if not second: fx.mark(7, at, 3.2, c, 3., 7.)
			for k in 34: # feathers, leaves or scraps of darkness whirl up
				var a := k * .55; fx.specks.add(S.WISP if k % 3 == 0 or battle.options.race == "necropolis" else S.LEAF, at + Vector3(cos(a), .1 + k * .07, sin(a)), Vector3(-sin(a) * 6., randf_range(2, 7), cos(a) * 6.), c if k % 3 == 0 else Color(.95, .93, .86) if battle.options.race == "human" else c.darkened(.4), 1.5, .14 if k % 3 else .5, .16 if k % 3 else 1.3, 1.8, -1.5, .6)


## A jagged band of light between two places.
func _spark(a: Vector3, b: Vector3, c: Color, wide: float, life := false) -> void:
	var im := ImmediateMesh.new(); im.surface_begin(Mesh.PRIMITIVE_TRIANGLES); var eye := battle.player.cam.position; var n := maxi(4, int(a.distance_to(b) / .8))
	var run := func(from: Vector3, to: Vector3, w: float, steps: int, rough: float) -> Array:
		var q := from; var all := [from]
		for i in range(1, steps + 1):
			var r := from.lerp(to, float(i) / steps)
			if i < steps: r += Vector3(randf() - .5, randf() - .5 + (.5 if life else 0.), randf() - .5) * rough
			var side := (r - q).cross(eye - q).normalized() * w
			for v: Array in [[q - side, 0], [q + side, 1], [r + side, 1], [q - side, 0], [r + side, 1], [r - side, 0]]: im.surface_set_uv(Vector2(0, v[1])); im.surface_add_vertex(v[0])
			q = r; all.append(r)
		return all
	var way: Array = run.call(a, b, wide * 1.7, n, .5 if life else 1.)
	if not life: # branches
		for k in 4: var s: Vector3 = way[randi() % way.size()]; run.call(s, s + (b - a).normalized() * 1.4 + Vector3(randf() - .5, randf() - .3, randf() - .5) * 3.2, wide * .6, 4, .6)
	run.call(a, b, wide * .7, n, .7 if life else 1.7); im.surface_end()
	var m := _mat(BOLT, c); var node := _thing(im, m); var t := create_tween(); t.tween_interval(.06)
	t.tween_method(func(v: float) -> void: m.set_shader_parameter("power", v), 1.0, 0.0, .5 if life else .3); t.tween_callback(node.queue_free)


## One jump of lightning, or a stream of life.
func bolt(at: Vector3, first: bool, life: bool) -> void:
	if first: _from = at; return
	var a := _from; _from = at; var fx := battle.effects; var S := fx.Specks; _spark(a, at, LIFE if life else SPARK, .13 if life else .20, life)
	if life:
		for i in 10: fx.specks.add(S.WISP, a.lerp(at, i / 10.), (at - a) * .5 + fx._any(.6), LIFE, .8, .2, .5, 1., .4, 1.3, i * .03)
		return
	battle.sounds.at(at, "blast", -4.0, 1.8); fx.flash(at, SPARK, 8., 12., .3); fx.sparks(at, 14, 8., Color(.6, .78, 1), .5, .022, .3); fx.specks.add(S.GLOW, at, Vector3.ZERO, SPARK, .22, 1.8, 3., 1., 0., 4.); fx.mark(4, at, 1.1, Color(.03, .03, .035), 25., .3); fx.puffs(at, 2, .8, Color(.2, .2, .23), .7, 1.4, .5)
