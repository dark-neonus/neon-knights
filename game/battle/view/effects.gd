class_name Effects extends Node3D
## What fights throw about: blood, sparks, smoke, fire, marks on the ground, and the light of it. Everything comes from pools with a fixed number.
const Specks := preload("res://battle/view/fx/specks.gd")
const Stains := preload("res://battle/view/fx/stains.gd")
const FAR := 60. # metres up to which blood is shown
const WOUNDS := 26 # at most in one frame
## Air that is pushed away bends what lies behind it.
const SHOCK := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float power = 1.0;
void fragment() { vec2 p = UV * 2.0 - 1.0; float r = length(p); float k = smoothstep(0.55, 0.86, r) * smoothstep(1.0, 0.86, r);
	ALBEDO = textureLod(screen, SCREEN_UV - p * k * 0.05 * power, 0.0).rgb * (1.0 + 0.12 * k * power); ALPHA = smoothstep(0.0, 0.1, k * power); }
"""
const RING := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec3 colour : source_color;
uniform float power = 1.0;
uniform sampler2D noise : repeat_enable;
void vertex() { VERTEX.y += 0.0; }
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p); float a = atan(p.y, p.x) / 6.2832;
	float n = texture(noise, vec2(a * 6.0, r * 0.7 - TIME * 0.8)).r; float front = smoothstep(0.55, 0.93, r + 0.10 * (n - 0.5)) * (1.0 - smoothstep(0.94, 1.0, r));
	ALBEDO = (colour * front * (0.35 + 1.3 * n) + vec3(1.0) * pow(max(front, 0.0001), 6.0) * 0.35) * power * 1.5;
}
"""
const COLD := Color(.45, .78, 1)
## What runs in them: colour, whether splinters of bone or wood fly, and how it glows.
const RED := Color(.30, .006, .008)
const ICHOR := Color(.030, .055, .022)
const SAP := Color(.42, .24, .03)
var sim: BattleSim
var specks := Specks.new()
var _blood := Stains.new(1400)
var _marks := Stains.new(160)
const FireLights := preload("res://battle/view/fx/fire_lights.gd")
var fire := FireLights.new() # all light of fire and flashes
var _rings: Array[MeshInstance3D] = []
var _ring_next := 0
var _shocks: Array[MeshInstance3D] = []
var _shock_next := 0
var _wounds := 0
var _bloody := true
## Blood on the player's blade, 0 to 1.
var blade := 0.

func _ready() -> void:
	add_child(_blood); add_child(_marks); add_child(specks)
	var on: Variant = (Settings as GDScript).get("blood"); _bloody = on == null or on == true
	add_child(fire)
	for i in 24: _rings.append(_card(RING, true))
	for i in 4: _shocks.append(_card(SHOCK, false))

func _card(code: String, flat: bool) -> MeshInstance3D:
	var q := QuadMesh.new(); q.size = Vector2(2, 2)
	if flat: q.orientation = PlaneMesh.FACE_Y
	var m := ShaderMaterial.new(); m.shader = Shader.new(); m.shader.code = code; q.material = m
	if flat: m.set_shader_parameter("noise", preload("res://ui/art/skins/shared/noise.png"))
	var n := MeshInstance3D.new(); n.mesh = q; n.visible = false; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n)
	return n

func _process(dt: float) -> void: _wounds = 0; blade = maxf(0., blade - dt * .02)

func _eye() -> Vector3: var c := get_viewport().get_camera_3d(); return c.global_position if c else Vector3.ZERO
func _any(k := 1.) -> Vector3: return Vector3(randf() - .5, randf() - .5, randf() - .5) * 2. * k
## Way up of the ground there.
func _up(p: Vector3) -> Vector3:
	if not sim or absf(sim.height(p.x, p.z) - p.y) > .4: return Vector3.UP
	return Vector3(sim.height(p.x - .7, p.z) - sim.height(p.x + .7, p.z), 1.4, sim.height(p.x, p.z - .7) - sim.height(p.x, p.z + .7)).normalized()
func _ground(p: Vector3) -> Vector3: return Vector3(p.x, sim.floor(p.x, p.y, p.z), p.z) if sim else Vector3(p.x, 0, p.z)

# --- blood ------------------------------------------------------------------------------------------------------------
## 0 blood, 1 bone, 2 dark ichor, 3 wisps, 4 sap.
static func runs(people: String, kind: int) -> int:
	if people == "necropolis": return 3 if kind == 9 else 2 if kind in [5, 6, 7, 10] else 0 if kind == 11 else 1
	return 4 if people == "elf" and kind in [5, 9] else 0

## A blow of `harm` that went in the direction `way`, as the simulation counts yaw.
func wound(at: Vector3, people: String, kind: int, harm: float, way: float) -> void:
	var far := at.distance_to(_eye())
	if far > FAR or _wounds > WOUNDS: return
	_wounds += 1
	var what := runs(people, kind)
	if not _bloody and what != 3: burst("dust", at); return
	var d := Vector3(sin(way), .28, cos(way)); var k := clampf(harm / 45., .5, 2.); var n := int((11. if far < 14 else 6. if far < 30 else 2.) * k)
	if what == 3:
		for i in n: specks.add(Specks.WISP, at + _any(.3), d * randf() * 2.4 + _any(.6), Color(.45, .9, .8), .9, .22, .6, 1.5, .8, .8)
		return
	var c: Color = [RED, Color(.62, .56, .44), ICHOR, RED, SAP][what]
	for i in n:
		var v := (d + _any(.42)) * randf_range(1.6, 6.2) * sqrt(k)
		if what == 1: specks.add(Specks.SHARD, at + _any(.12), v * .8, c, .8, randf_range(.03, .07), .03, .6, -9.8, 0.)
		else: specks.add(Specks.DROP, at + _any(.10), v, c, randf_range(.45, .8), randf_range(.012, .034), .008, .5, -9.8)
	if far < 34: # a red mist, or dust of bones
		for i in (2 if what != 1 else 3): specks.add(Specks.SMOKE, at + _any(.1), d * (1.2 + i), c.lightened(.08) if what != 1 else Color(.55, .5, .42), .38 + .2 * i, .14, .55 * sqrt(k), 3., -1., .5)
	if what == 1: return
	# Stains where it comes down, and on a wall behind him.
	if randf() < (.75 if far < 25 else .4) * k:
		var p := _ground(at + Vector3(d.x, 0, d.z) * randf_range(.3, 1.7) * sqrt(k)); _blood.add([0, 1, 2, 3, 14].pick_random(), p, _up(p), randf_range(.22, .55) * sqrt(k), c, 70, 0, d, randf_range(1., 1.7))
	if sim and far < 25:
		var to := at + Vector3(d.x, .1, d.z) * 2.6; var s := sim.strikes(at, to)
		if s < 1: # its direction from two more looks beside the first
			var p := at.lerp(to, s); var side := Vector3(d.z, 0, -d.x) * .12; var s2 := sim.strikes(at + side, to + side); var s3 := sim.strikes(at + Vector3(0, .12, 0), to + Vector3(0, .12, 0))
			if s2 < 1 and s3 < 1:
				var a := (at + side).lerp(to + side, s2) - p; var b := (at + Vector3(0, .12, 0)).lerp(to + Vector3(0, .12, 0), s3) - p; var up := a.cross(b).normalized()
				if up.dot(d) > 0: up = -up
				if up.is_normalized(): _blood.add(randi() % 4, p, up, randf_range(.3, .6) * sqrt(k), c, 70, 0, Vector3.DOWN, 1.5)

## What gathers under the fallen.
func pool(at: Vector3, people: String, kind: int) -> void:
	var what := runs(people, kind)
	if not _bloody or at.distance_to(_eye()) > FAR or what in [1, 3]: return
	var p := _ground(at + Vector3(randf() - .5, .4, randf() - .5)); _blood.add(12, p, _up(p), randf_range(.5, .95) * (1.6 if kind in [5, 6, 10] else 1.), [RED, RED, ICHOR, RED, SAP][what], 80)

# --- light, rings, marks ----------------------------------------------------------------------------------------------
func flash(at: Vector3, c: Color, energy := 6., wide := 14., time := .5) -> void:
	if at.distance_to(_eye()) <= 120: fire.flash(at, c, energy, wide, time)

func _run(n: MeshInstance3D, from: Vector3, to: Vector3, time: float) -> void:
	if n.has_meta("t") and (n.get_meta("t") as Tween).is_valid(): (n.get_meta("t") as Tween).kill()
	var m: ShaderMaterial = (n.mesh as PrimitiveMesh).material; n.scale = from; n.visible = true; m.set_shader_parameter("power", 1.)
	var t := create_tween().set_parallel(); n.set_meta("t", t)
	t.tween_property(n, "scale", to, time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.tween_method(func(v: float) -> void: m.set_shader_parameter("power", v), 1., 0., time)
	t.chain().tween_callback(n.hide)

func ring(at: Vector3, radius: float, c: Color, time: float) -> void:
	var n := _rings[_ring_next]; _ring_next = (_ring_next + 1) % _rings.size(); var up := _up(at)
	n.position = at; n.quaternion = Quaternion(Vector3.UP, up) if up.dot(Vector3.UP) < .999 else Quaternion.IDENTITY
	((n.mesh as PrimitiveMesh).material as ShaderMaterial).set_shader_parameter("colour", c); _run(n, Vector3.ONE * .3, Vector3(radius, 1, radius), time)

func shock(at: Vector3, radius: float) -> void:
	var eye := _eye(); var far := at.distance_to(eye)
	if far > 45 or far < 1.5: return
	var n := _shocks[_shock_next]; _shock_next = (_shock_next + 1) % _shocks.size(); n.position = at; n.look_at(eye, Vector3.RIGHT if absf((eye - at).normalized().y) > .99 else Vector3.UP, true); _run(n, Vector3.ONE * .4, Vector3.ONE * radius, .32)

func mark(tile: int, at: Vector3, size: float, c: Color, life: float, glow := 0.) -> void:
	var p := _ground(at + Vector3(0, .6, 0)); _marks.add(tile, p, _up(p), size, c, life, glow)

func puffs(at: Vector3, n: int, wide: float, c: Color, size: float, life: float, cover := .8, rise := .8) -> void:
	for i in n:
		var a := randf() * TAU; var v := Vector3(cos(a), 0, sin(a)) * wide * randf_range(.6, 1.3); specks.add(Specks.SMOKE, at + v * .12 + Vector3(0, size * .3, 0), v + Vector3(0, rise * randf(), 0), c, life * randf_range(.7, 1.2), size * .4, size * randf_range(1., 1.7), 2.4, rise * .3, cover)

func sparks(at: Vector3, n: int, speed: float, c: Color, life := .7, size := .03, up := .6, pull := -9., heat := 5.) -> void:
	for i in n: specks.add(Specks.SPARK, at, (_any() + Vector3(0, up, 0)) * speed * randf_range(.4, 1.), c, life * randf_range(.5, 1.2), size, size * .3, 1.2, pull, heat)

# --- called by the battle ---------------------------------------------------------------------------------------------
func burst(kind: String, at: Vector3) -> void:
	match kind:
		"blood": wound(at, "human", 0, 30, randf() * TAU)
		"spark": sparks(at, 9, 4.5, Color(1, .66, .26), .32, .014, .4, -9., 4.); specks.add(Specks.GLOW, at, Vector3.ZERO, Color(1, .7, .35), .09, .5, .7, 1., 0., 3.)
		"dust": puffs(at, 3, .8, Color(.42, .36, .28), .42, .9, .45)
		"ember": sparks(at, 22, 8., Color(1, .4, .08), .8)
		"earth":
			for i in 16: specks.add(Specks.SHARD, at, (_any() + Vector3(0, 1.1, 0)) * randf_range(2., 6.5), Color(.17, .12, .07), 1., randf_range(.05, .13), .05, .4, -9.8, 0.)
			puffs(at, 4, 2., Color(.33, .26, .18), 1., 1.2, .7)
		"wood":
			for i in 8: specks.add(Specks.SHARD, at, (_any() + Vector3(0, .5, 0)) * 3.2, Color(.36, .23, .12), .7, .05, .04, .5, -9.8, 0.)

## Breath of ice, vines or fear along a direction.
func chill(at: Vector3, yaw: float, race: String) -> void:
	var c: Color = {"human": COLD, "elf": Color(.35, .75, .18), "necropolis": Color(.58, .32, 1)}[race]; var d := Vector3(sin(yaw), 0, cos(yaw)); var from := at + d + Vector3(0, 1.6, 0)
	for i in 26:
		var v := (d + _any(.17)) * randf_range(9., 19.)
		specks.add([Specks.SHARD, Specks.LEAF, Specks.WISP][["human", "elf", "necropolis"].find(race)], from, v + Vector3(0, .8, 0), c if race != "elf" else Color(.2, .5, .1), randf_range(.6, 1.), .07 if race != "necropolis" else .4, .10 if race != "necropolis" else 1.3, .8, -2., .9)
	for i in 7: specks.add(Specks.SMOKE, from + d * i, d * 11., c.lerp(Color.WHITE, .5) if race == "human" else c.darkened(.3), .9, .5, 2.2, 1.6, 0., .35, i * .03)
	for l: float in [4., 8., 12.]: ring(_ground(at + d * l + Vector3(0, 1, 0)) + Vector3(0, .15, 0), 1.2 + l * .32, c, .35 + l * .04)
	mark(5 if race == "human" else 6, at + d * 6., 3.4, c if race == "human" else c.darkened(.6), 7.)

## Ring of thrown earth that runs outwards over the ground; dust rolls after it, the ground cracks and dirt flies.
func wave(at: Vector3, radius: float) -> void:
	burst("earth", at + Vector3(0, .2, 0)); var n := int(clampf(radius * 2.2, 6, 22))
	for i in n:
		var d := Vector3(cos(i * TAU / n), 0, sin(i * TAU / n)); specks.add(Specks.SMOKE, at + d * .8 + Vector3(0, .3, 0), d * radius * 2.4, Color(.38, .31, .22), 1.1, .5, 1.6 + radius * .08, 2.6, .4, .75)
		specks.add(Specks.SHARD, at + d * radius * .4, d * 4. + Vector3(0, randf_range(3, 7), 0), Color(.2, .15, .1), 1., randf_range(.07, .18), .08, .3, -9.8, 0.)
	ring(at + Vector3(0, .25, 0), radius, Color(1, .82, .5), .42); shock(at + Vector3(0, .8, 0), radius)
	cracks(at, radius)

## Broken ground: dark cracks that run out, and clods.
func cracks(at: Vector3, radius: float) -> void:
	if at.distance_to(_eye()) > 90: return
	var dirt := Color(.05, .035, .022); mark(6, at, radius * .55, dirt, 25.)
	for i in 7: # crooked lines from the middle
		var a := i * TAU / 7. + randf(); var p := at
		for k in 3:
			a += randf_range(-.5, .5); var d := Vector3(cos(a), 0, sin(a)); var step := radius * randf_range(.13, .22); var q := p + d * step
			var g := _ground(q + Vector3(0, .8, 0)); _marks.add(14, g - d * step * .5, _up(g), step * .6, Color(.025, .018, .012), 22., 0., d, 4.5); p = q
	for i in int(clampf(radius * 3., 6, 24)):
		var d := Vector3(cos(i * 2.4), 0, sin(i * 2.4)); specks.add(Specks.SHARD, at + d * randf() * radius * .4, d * randf_range(1, 5) + Vector3(0, randf_range(3, 9), 0), Color(.13, .09, .055), randf_range(.8, 1.4), randf_range(.08, .22), .07, .3, -11., 0.)

## A dead flyer hits the ground.
func crash(at: Vector3, radius: float) -> void:
	wave(at, radius)
	puffs(at, 7, 2.5, Color(.3, .24, .17), 1.2, 2.2, .75, 1.6)

## First a flash, then the ball of fire that turns to smoke, sparks, flying embers, light, two rings and soot that fades.
func blast(at: Vector3, radius: float, race := "human") -> void:
	var c: Color = Fireball.HUES[race][3]; var far := at.distance_to(_eye()); var near := far < 70; var mid := at + Vector3(0, radius * .16, 0)
	specks.add(Specks.GLOW, mid, Vector3.ZERO, c.lerp(Color.WHITE, .5), .16, radius * 1.3, radius * 2.6, 1., 0., 3.); specks.add(Specks.GLOW, mid, Vector3.ZERO, c, .55, radius * 1.5, radius * 2.2, 1., 0., .9)
	for i in (18 if near else 5):
		var v := (_any() + Vector3(0, .5, 0)) * radius * 1.8; specks.add(Specks.FIRE, mid + v * .08, v, c, randf_range(.6, 1.15) + radius * .03, radius * .34, radius * randf_range(.55, .9), 3.4, 2.2, 1.7)
	flash(at + Vector3(0, 1.5, 0), c, 9., radius * 3.2, .8)
	if not near: return
	sparks(mid, 26, radius * 2.1, c, .9, .04); puffs(mid, 5, radius * .5, Color(.12, .11, .11), radius * .45, 2.4, .55, 2.2)
	for i in 22: # embers that fly high and fall glowing
		specks.add(Specks.SPARK, mid, (_any() + Vector3(0, 1.3, 0)) * radius * randf_range(.8, 1.9), c, randf_range(1.2, 2.4), .028, .012, .7, -7., 3.5)
	for i in 8: specks.add(Specks.SHARD, at, (_any(.8) + Vector3(0, 1, 0)) * radius * 1.2, Color(.1, .08, .06), 1.1, randf_range(.06, .15), .06, .3, -9.8, 0.)
	for i in 5: specks.add(Specks.FIRE, _ground(at + _any(radius * .45) + Vector3(0, 1, 0)) + Vector3(0, .25, 0), Vector3(0, .5, 0), c, randf_range(1.2, 2.2), .5, .25, 1., .3, 1.1, randf() * .3) # what still burns a little
	ring(at + Vector3(0, .3, 0), radius * 1.25, c, .4); ring(at + Vector3(0, .2, 0), radius * 1.7, c.darkened(.7), .9); shock(mid, radius * 1.3); mark(4, at, radius * .65, Color(.022, .019, .017), 30., 1. if race == "human" else .35)
