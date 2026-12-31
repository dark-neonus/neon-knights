class_name Player extends Node3D
## The player's eyes and hands: turns input into orders for the simulation and moves the camera.
const EYE := 1.64
var sim: BattleSim
var cam := Camera3D.new()
var hands := Hands.new()
var state := {}
var sense := .0022
var fov := 80.0
var active := true
var yaw := 0.0
var pitch := 0.0
var _held := false
var _run := false # Shift switches running on and off, unless the settings say to hold it
var _dash := false # dashes through the air as long as the button is held
var _attack := 0.0
var impact := Impact.new()
var _shake: float: # adding to it shakes; impact.gd limits and damps it
	get: return impact.shake
	set(v): if v > impact.shake: impact.add(v - impact.shake)
var _roll := 0.0
var _full := 0.0 # seconds the charge has been full
var _blows := 0 # blows the simulation has let go
var _hover := 0.0
var _drop := 0.0
var _eye := EYE
var _dead := 0.0
var _from := Vector3.ZERO # where the eyes were when he fell
var _rest := Vector3.ZERO
var _jump := false
var horse: GhostHorse
var _call := false # use what is at hand, or call the ghost horse
var _raise := false # a ladder
var _reins := false # of the beast he rides on
var _tread := 0.0 # metres the giant under him has gone since its last step
var _riding := false
const HERO := 11
const HEAVY := [5, 6] # greatsword and great hammer
const RAIL := 1.5 # metres he stands higher on a beast, to look over the rail of its deck
const REIN_RISE := 1.3 # and higher still with the reins in hand
const RIDER := 7
const FLYER := 13
const DASH_WIDE := 1.18 # how much wider the view is in a dash
const FOLK := [14, 15] # peasants: fists and a hoe
const FIRE_MAGE := 8
const ICE_MAGE := 9
const ARMS := {KEY_1: 0, KEY_2: 1, KEY_4: 2, KEY_5: 3} # 3 is kept for the crossbow
var book: Control # the spellbook of the HUD
var wings: Node3D # set by MagicView: he flies while wings.on
signal stepped
signal taken
signal mounted
signal charged # the moment of full strength
signal ordered(order: int, heard: int) # the hero to the groups around him

func _ready() -> void:
	add_child(cam); cam.add_child(hands); cam.near = .04; cam.far = 3000
	horse = GhostHorse.new(hands.race); add_child(horse)

func spawned() -> void:
	state = sim.player_state(1.0); yaw = state.yaw; pitch = -.2 if state.reins else 0.0; _dead = 0.0; _held = false; _attack = 0.0; _blows = state.blows; _run = false
	hands.item = state.item; hands.equip(state.kind); hands.visible = true

func _unhandled_input(e: InputEvent) -> void:
	if not active or not state.get("alive", false): return
	if book and book.input(e): return
	if e is InputEventMouseMotion:
		var k := sense * cam.fov / 80.0
		yaw -= e.relative.x * k; pitch = clampf(pitch - e.relative.y * k, -1.45, 1.45); hands.look(e.relative)
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT: press(e.pressed)
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_SHIFT and Settings.run_toggle: _run = not _run
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_SPACE: _jump = true
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_E: _call = true
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_F: _raise = true
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_C: _reins = true
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_TAB: sim.player_torch() # stuck into the ground, by night
	elif e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_R: sim.give_up()
	elif e is InputEventKey and e.pressed and not e.echo and state.kind in [HERO, FLYER] and e.physical_keycode == Skills.WING_KEY[1]: sim.cast(Skills.order(Skills.WINGS) + 1) # take wing, or come down
	elif e is InputEventKey and e.pressed and not e.echo and state.kind == HERO and e.physical_keycode >= KEY_6 and e.physical_keycode <= KEY_9:
		var order: int = e.physical_keycode - KEY_6 + 1
		ordered.emit(order, sim.hero_order(order))
	elif e is InputEventKey and e.pressed and not e.echo and ARMS.has(e.physical_keycode): take(ARMS[e.physical_keycode])
	elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]: take(posmod(hands.item + (1 if e.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1), 2 if state.kind in FOLK else 4))

## The hero changes his weapon.
func take(item: int) -> void:
	var kind: int = state.get("kind", 0)
	if kind != HERO and not (kind in FOLK and item < 2) or item == state.item or hands.charge > 0.0: return
	sim.take(item); state = sim.player_state(1.0)
	if state.item != hands.item: hands.item = state.item; hands.equip(kind); hands.kick(Vector3(0, -.22, .05)); taken.emit()

func press(down: bool) -> void:
	if wings and wings.on:
		_dash = down; _held = false; hands.charge = 0.0; return
	if down: _held = true
	elif _held:
		_held = false
		# The simulation keeps a click that comes a little early. Above 1: let go just as it was full.
		_attack = 1.5 if _full > 0.0 and _full <= .25 else maxf(hands.charge, .02)
		hands.charge = 0.0; _full = 0.0

func update(dt: float, f: float) -> void:
	state = sim.player_state(f)
	if not state.alive: _fall(dt); return
	var walk := Vector2.ZERO; var keys := 0; var on := active
	if on:
		walk = Vector2(int(_down(KEY_D, KEY_RIGHT)) - int(_down(KEY_A, KEY_LEFT)), int(_down(KEY_W, KEY_UP)) - int(_down(KEY_S, KEY_DOWN))).limit_length()
		keys = int(_run if Settings.run_toggle else _down(KEY_SHIFT)) | int(_down(KEY_CTRL)) << 1 | int(_jump or wings and wings.on and _down(KEY_SPACE)) << 2 | int(_call) << 4 | int(_raise) << 5 | int(_reins) << 6
	var block := on and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	order(dt, walk, keys, block)

## Also used by the self-playing test.
func order(dt: float, walk: Vector2, keys: int, block: bool) -> void:
	if wings and wings.on: if _dash: _attack = 1.0
	else: _dash = false
	_jump = false; _call = false; _raise = false; _reins = false
	var riding: bool = state.horse
	if riding and not _riding: mounted.emit()
	_riding = riding
	var guard: bool = block and not state.ranged and not _held
	if _held and state.ready:
		hands.charge = minf(hands.charge + dt / (.9 if state.ranged else .45 if state.kind == HERO and state.item == 2 else .65), 1.0)
		if hands.charge >= 1.0:
			if _full == 0.0: charged.emit()
			_full += dt
	if hands.charge == 0.0: _full = 0.0
	if state.blows != _blows:
		_blows = state.blows; hands.release(state.chain == 3); _shake += .03
	# The simulation looks along +Z at yaw 0, the camera along -Z.
	var ahead := Vector2(sin(yaw), cos(yaw)); var side := Vector2(-cos(yaw), sin(yaw))
	sim.player_input(ahead * walk.y + side * walk.x, yaw, pitch, keys | int(guard) << 3, _attack); _attack = 0.0
	var v: Vector2 = state.vel; var speed := v.length() if state.air <= 0.0 else 0.0
	var running: bool = keys & 1 != 0 and walk.y > .3
	var high := minf(EYE * state.scale, state.room - .12) # stoops where the ceiling is low
	_eye = lerpf(_eye, high + .95 if riding else minf(high, 1.05 * state.scale) if keys & 2 else high + (RAIL + REIN_RISE * int(state.reins)) * int(state.beast > 0.0) * (1.0 - state.perch), 1 - exp((-6 if riding else -12) * dt)) # no rail to look over on the lookout
	var before := sin(hands._bob)
	if state.beast > 0.0: # each heavy step of the giant nods the view
		_tread += v.length() * dt
		if _tread > 3.2: _tread = 0.0; _drop += .07
	hands.loaded = state.ready
	# Dracula floats over the ground: no steps, no bobbing, only a slow swaying.
	var floats: bool = hands.race == "necropolis" and state.kind == HERO and not riding
	_hover = lerpf(_hover, (.25 if speed > .5 else .08) + sin(Time.get_ticks_msec() * .0017) * .05 if floats and high >= EYE * state.scale else 0.0, 1 - exp(-4 * dt))
	hands.update(dt, 0.0 if floats else minf(speed / 1.5, 6.5), running and not riding, guard)
	if speed > .5 and signf(before) != signf(sin(hands._bob)): stepped.emit()
	_roll = lerpf(_roll, -walk.x * .012, 1 - exp(-6 * dt)); _drop = lerpf(_drop, 0.0, 1 - exp(-9 * dt))
	cam.position = state.pos + Vector3(0, _eye - _drop + _hover - (0.0 if floats else absf(cos(hands._bob)) * .03 * minf(speed / 3.0, 1.5)), 0)
	cam.rotation = Vector3(pitch, yaw + PI, _roll)
	impact.apply(cam, state.ranged and (block or hands.charge > 0.0), dt) # never the aim: the sim is given yaw and pitch above
	horse.ride(dt, riding, cam.position, state.heading + PI, speed)
	if wings: wings.ride(self, dt)
	var rush: bool = sim.magic_state()[5] > 0 and not (wings and wings.on)
	hands.dashing = rush
	var near := 1.5 if state.kind == HERO and state.item == 3 or state.kind == FIRE_MAGE else 1.0 if state.kind == ICE_MAGE else 3.0 # how much closer things look while he aims
	var zoom: float = rad_to_deg(2 * atan(tan(deg_to_rad(fov) / 2) / near)) / fov if state.ranged and (block or hands.charge > .0) else 1.16 if riding and speed > 15.0 else 1.13 if state.haste and speed > 1.0 else 1.07 if running else 1.0
	if rush: zoom = DASH_WIDE
	cam.fov = lerpf(cam.fov, fov * zoom, 1 - exp(-8 * dt))
	var same := tan(deg_to_rad(cam.fov) / 2) / tan(deg_to_rad(fov) / 2)
	hands.scale = Vector3(same, same, 1) # what he holds does not come closer with the view

## His blade takes some of the blood of whom he hits near by.
func bloodied(effects: Effects, at: Vector3) -> void:
	if not state.get("ranged", true) and at.distance_to(cam.position) < 7: effects.blade = minf(1., effects.blade + .22)

## His blow went home, near by. A strong one (kill, heavy weapon, parry, in a dash) stops the hands a moment;
## true if it did, so that the caller can give it its sound. Arrows and fire from afar leave the view alone.
func struck(kill: bool, near := true, parried := false) -> bool:
	if not near: return false
	var strong: bool = kill or parried or hands.dashing or state.kind in HEAVY or state.kind == HERO and state.item == 2
	var side := hands.swing_side(); var k := 1.0 if strong else .35
	impact.thrust(Vector3(-side * .025, -.01 if side != 0.0 else -.025, -.045) * k, side * .012 * k) # along the swing
	impact.add(.14 if strong else .05)
	return strong and impact.stop(hands)

## Away from the blow. angle: 0 = from the front, positive = from the left.
func hurt(angle: float, damage: float) -> void:
	var on := minf(Impact.level(), 1.0)
	impact.thrust(Vector3(sin(angle), 0, cos(angle)) * clampf(damage / 500.0, .02, .08), .07 * signf(angle) * minf(absf(angle), 1.0))
	impact.add(clampf(damage / 45.0, .15, .7)); _drop += minf(damage * .004, .16) * on
	hands.kick(Vector3(signf(angle) * .05, -.05, .08) * on)

## The view of the fallen: it rises above the bodies, stays out of walls and ground, and looks down at the place.
func _fall(dt: float) -> void:
	hands.visible = false; horse.visible = false; _riding = false; _run = false
	if _dead == 0.0:
		_from = state.get("pos", cam.position - Vector3(0, EYE, 0)) + Vector3(0, EYE, 0)
		_rest = _resting(state.get("room", 9.0))
		cam.fov = fov; _eye = EYE
	_dead += dt
	var k := 1 - exp(-4 * dt)
	cam.position = cam.position.lerp(_rest, k)
	cam.quaternion = cam.quaternion.slerp(Basis.looking_at(_from - Vector3(0, 1.4, 0) - _rest).get_rotation_quaternion(), k)

## Where that view comes to rest: behind and above the place, as far as there is room.
func _resting(room: float) -> Vector3:
	var back := Vector3(sin(yaw), 0, cos(yaw)) * -1.0
	var to := _from + back * 3.5 + Vector3(0, 4.5, 0)
	var beasts := sim.beasts(1.0) # too large to look over: step aside
	for i in range(0, beasts.size(), 10):
		var off := Vector3(to.x - beasts[i + 2], 0, to.z - beasts[i + 4])
		if off.length() < 10.0 and beasts[i + 6] < 12: to += off.normalized() * (10.0 - off.length())
	to.y = minf(to.y, _from.y + maxf(room - .5 - EYE, 0.0))
	var hit := sim.strikes(_from, to)
	if hit <= 1.0: to = _from.lerp(to, maxf(hit - .15, 0.0))
	for i in range(1, 9): # a slope or a bank of earth
		var p := _from.lerp(to, i / 8.0)
		if sim.height(p.x, p.z) > p.y - .6: to = _from.lerp(to, (i - 1) / 8.0); break
	to.y = maxf(to.y, sim.floor(to.x, to.y, to.z) + 1.2)
	return to

func _down(a: Key, b: Key = KEY_NONE) -> bool:
	return Input.is_physical_key_pressed(a) or b != KEY_NONE and Input.is_physical_key_pressed(b)
