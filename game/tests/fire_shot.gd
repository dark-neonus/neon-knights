extends Node3D
## Fire and dashes by night on one sheet: `fire_shot.tscn -- <picture>`. A fireball in flight and bursting, the three kings in a dash seen from outside, and one dash through his own eyes.
const Wings := preload("res://battle/view/wings.gd")
const Dash := preload("res://battle/view/fx/dash.gd")
const RACES := ["human", "elf", "necropolis"]
const PART := Vector2i(640, 400)
var fx := Effects.new()
var dash := Dash.new()
var cam := Camera3D.new()
var sheet := Image.create(PART.x * 3, PART.y * 2, false, Image.FORMAT_RGB8)
var _libs := {}

func _ready() -> void:
	get_window().size = PART
	var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(.012, .018, .035); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(.25, .32, .55); env.ambient_light_energy = .35; env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var moon := DirectionalLight3D.new(); moon.light_color = Color(.5, .62, 1); moon.light_energy = .25; moon.rotation = Vector3(-.8, .6, 0); add_child(moon)
	var ground := MeshInstance3D.new(); var pl := PlaneMesh.new(); pl.size = Vector2(300, 300); var gm := StandardMaterial3D.new(); gm.albedo_color = Color(.16, .17, .11); gm.roughness = 1.; pl.material = gm; ground.mesh = pl; add_child(ground)
	add_child(cam); cam.current = true; add_child(fx); dash.fx = fx; add_child(dash); cam.add_child(dash.own)
	_run()

func _look(from: Vector3, to: Vector3, fov := 55.) -> void: cam.position = from; cam.look_at(to); cam.fov = fov

func _take(i: int) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image(); img.resize(PART.x, PART.y); img.convert(Image.FORMAT_RGB8)
	sheet.blit_rect(img, Rect2i(Vector2i.ZERO, PART), Vector2i(i % 3 * PART.x, i / 3 * PART.y))

## Runs `act` in every frame for a while.
func _play(time: float, act: Callable) -> void:
	var t := 0.
	while t < time:
		var dt := minf(get_process_delta_time(), .05); t += dt
		dash.begin(); act.call(dt, t); fx.fire.clear_cards(); fx.fire.show_cards(); fx.fire.update(dt, cam.position)
		await get_tree().process_frame

func _run() -> void:
	# a ball of each people in flight, towards the right
	_look(Vector3(0, 3.2, 11), Vector3(0, 2., 0))
	var balls: Array[Fireball] = []
	for i in 3: var b := Fireball.new(.34, true); b.race = RACES[i]; add_child(b); balls.append(b)
	await _play(.9, func(dt: float, t: float) -> void:
		fx.fire.clear_cards()
		for i in 3:
			balls[i].position = Vector3(-14. + t * 17. + i * .8, 1. + i * 1.5, -1. + i * -1.)
			var c: Color = Fireball.HUES[RACES[i]][3]; fx.fire.add(balls[i].position, c, 4.5, 13.)
			if randf() < dt * 20.: fx.specks.add(fx.Specks.FIRE, balls[i].position, fx._any(.5), c, .55, .4, .8, 1., .8, 1.8); fx.specks.add(fx.Specks.SPARK, balls[i].position, fx._any(2.5), c, .8, .022, .01, 1., -5., 4.))
	await _take(0)
	for b in balls: b.queue_free()
	await _play(.3, func(_dt: float, _t: float) -> void: pass)
	_look(Vector3(0, 6, 16), Vector3(0, 1.5, 0))
	fx.blast(Vector3(0, .2, 0), 4.5, "human"); fx.blast(Vector3(10, .2, -8), 3., "necropolis")
	await _play(.22, func(_dt: float, _t: float) -> void: pass)
	await _take(1)
	await _play(2.5, func(_dt: float, _t: float) -> void: pass)
	# the kings, from before and aside
	for i in 3:
		var w := Wings.new(); add_child(w)
		var lib := UnitLibrary.new(RACES[i]); w.setup(lib, RACES[i], fx); w.visible = true; _libs[i] = lib
		var home := Vector3(i * 40. - 40., 3., -20.); var way := Vector3(.75, -.08, .66).normalized()
		_look(home + Vector3(5.2, 2.2, 6.2), home + Vector3(.4, 1.4, .4), 50.)
		var c: Dictionary = w._clips[2]; var big: float = (1. if w.own else 1.5) * (Wings.KING_GROWS if i == 2 else 1.)
		await _play(.8, func(dt: float, t: float) -> void:
			var at := home + way * (t - .8) * 6.
			w.position = at; w.basis = Basis(Vector3.UP, atan2(way.x, way.z)) * Basis(Vector3.RIGHT, .2)
			w.body.multimesh.set_instance_transform(0, Transform3D(Basis.from_scale(Vector3.ONE * big), Vector3.ZERO)); w.body.multimesh.set_instance_custom_data(0, Color(c.start + 12. + floorf(fmod(t * 78., 10.)), 0, 0, 0))
			fx.fire.add(home + Vector3(4, 4, 3), Color(1, .6, .3), 1.6, 12.)
			dash.flyer(i, at, way, RACES[i], true, dt, cam.position))
		await _take(2 + i)
		w.queue_free()
		await _play(.3, func(_dt: float, _t: float) -> void: pass)
	# through his own eyes
	_look(Vector3(0, 6, 0), Vector3(0, 4.5, -10), 92.)
	var hands := Hands.new(); hands.race = "human"; cam.add_child(hands); hands.equip(13); hands.dashing = true
	await _play(.62, func(dt: float, t: float) -> void:
		hands.update(dt, 20., false, false); fx.fire.add(Vector3(2, 5, -3), Color(1, .6, .3), 1., 10.)
		dash.through_eyes("human", true, dt))
	await _take(5)
	sheet.save_png(OS.get_cmdline_user_args()[0]); get_tree().quit()
