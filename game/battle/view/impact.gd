class_name Impact extends RefCounted
## What blows do to the picture: shake, a push of the view, a short stop of the hands. The aim is never touched:
## the view only rolls about its middle and moves a few centimetres, so the crosshair stays on what it showed.
const MOST := .8          # most shake at once
const PUSH_MOST := .09    # metres the view is thrown at most
const ROLL_MOST := .06    # radians
const AIMING := .33       # share that is left while he draws or aims
const STOP := .05         # seconds the hands stand at a strong blow
const AGAIN := .3         # and not again sooner
const STRIDE := .75       # seconds between a giant's steps
const GIANT := 35.0       # metres they are felt
var shake := 0.0
var push := Vector3.ZERO  # in the view's own directions
var roll := 0.0
var _worn := 0.0          # what was added of late: the more, the less the next counts, so a crowd is not felt all the time
var _wait := 0.0
var _step := 0.0

static func level() -> float: return Settings.shake / .7 # 1 at the usual setting, 0: off

func add(k: float) -> void:
	k /= 1.0 + _worn * 1.5; _worn += k; shake = minf(shake + k, MOST)

func thrust(v: Vector3, turn := 0.0) -> void:
	var k := 1.0 / (1.0 + _worn)
	push = (push + v * k).limit_length(PUSH_MOST); roll = clampf(roll + turn * k, -ROLL_MOST, ROLL_MOST)

## Something heavy at a place: less with distance, and away from it.
func near(at: Vector3, cam: Camera3D, strength: float, reach: float) -> void:
	var k := strength * (1.0 - at.distance_to(cam.position) / reach)
	if k <= 0.0: return
	thrust((cam.basis.inverse() * (cam.position - at)).normalized() * k * .08); add(k)

## A strong blow of his own. False if the last one is too fresh.
func stop(hands: Hands) -> bool:
	if _wait > 0.0: return false
	_wait = AGAIN
	if level() > 0.0: hands.hit(STOP)
	return true

## The steps of a giant close by. `rows`: BattleSim.beasts. The one he rides (right under him) is not counted.
func giants(dt: float, rows: PackedFloat32Array, cam: Camera3D) -> void:
	_step = maxf(_step - dt, 0.0)
	if _step > 0.0: return
	var best := GIANT; var at := Vector3.ZERO
	for i in range(0, rows.size(), 10):
		var p := Vector3(rows[i + 2], rows[i + 3], rows[i + 4]); var d := p.distance_to(cam.position)
		if d > 4.0 and d < best and Vector2(rows[i + 8], rows[i + 9]).length() > .5: best = d; at = p
	if best < GIANT: near(at, cam, .25, GIANT); _step = STRIDE

## After the camera has been turned to where he looks.
func apply(cam: Camera3D, aiming: bool, dt: float) -> void:
	var k := level() * (AIMING if aiming else 1.0)
	cam.rotation.z += (roll + (randf() - .5) * shake * .12) * k
	cam.position += cam.basis * ((push + Vector3(randf() - .5, randf() - .5, 0) * shake * .12) * k)
	shake = move_toward(shake * exp(-7 * dt), 0, dt * .05); push *= exp(-11 * dt); roll *= exp(-9 * dt)
	_worn *= exp(-1.2 * dt); _wait -= dt
