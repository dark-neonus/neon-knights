class_name BeastView extends Node3D
## Draws the beasts with real bones. Their feet stand on the ground and step when the body leaves them behind; back, head, trunk and tail follow.
## What a beast does comes from the simulation: `sim.beasts`, ten numbers each. The bones are described by `rig` in the meta.json of each people.
enum { IDLE, WALK, ATTACK, HIT = 6, DOWN = 11, DEATH = 12 } # states of sim/mod.rs
const BLOW := 1.08 # seconds until a sweep lands, and in all
const SWEEP := 2.4
const FAR := 130.0 # beyond this only every fourth picture moves them
const TEAMS := [Color(.02, .10, .63), Color(.52, .02, .02)]
var _all := {} # number of the unit -> Beast
var _frame := 0

func draw(sim: BattleSim, libs: Array[UnitLibrary], cam: Camera3D, f: float) -> void:
	var d := sim.beasts_near(f); var dt := minf(get_process_delta_time(), .1); _frame += 1
	for b: Beast in _all.values(): b.seen = false
	for i in range(0, d.size(), 10):
		var id := int(d[i]); var team := int(d[i + 1])
		if not _all.has(id) or _all[id].team != team:
			if _all.has(id): _all[id].root.queue_free()
			var fresh := Beast.new(); fresh.start(libs[team], team, sim); add_child(fresh.root); _all[id] = fresh
		var b: Beast = _all[id]; b.seen = true; b.wait += dt
		var at := Vector3(d[i + 2], d[i + 3], d[i + 4])
		var far := at.distance_to(cam.global_position); var hidden := far > 25.0 and not cam.is_position_in_frustum(at + Vector3(0, 5, 0)) and (at - cam.global_position).normalized().dot(-cam.global_basis.z) < .3
		if (_frame + id) % (8 if hidden else 4 if far > FAR else 2 if far > 60.0 else 1): b.root.position = at; continue
		b.live(at, d[i + 5], int(d[i + 6]), d[i + 7], Vector3(d[i + 8], 0, d[i + 9]), b.wait); b.wait = 0.0
	for id: int in _all.keys():
		if not _all[id].seen: _all[id].root.queue_free(); _all.erase(id)

class Leg:
	var hip: int; var knee: int; var ankle := -1
	var up: Vector3; var low: Vector3 # bones at rest: hip to knee, knee to ankle or tip
	var foot: Vector3 # sole at rest
	var sole: Vector3 # from the sole to the ankle
	var bend: Vector3; var phase: float
	var at: Vector3; var from: Vector3 # where the sole stands, where the step began
	var step := -1.0 # 0 to 1 while it is in the air
	var lifted := 0.0

class Beast:
	var root: Node3D; var bones: Skeleton3D; var sim: BattleSim
	var team := 0; var seen := true; var wait := 0.0
	var legs: Array[Leg] = []
	var rig: Dictionary; var gait: Dictionary
	var spider := false; var trunk: Array = []
	var body: int; var height := 6.0
	var _yaw := 0.0; var _look := 0.0; var _turn := 0.0
	var _cycle := randf(); var _t := randf() * 50.0
	var _lean := Vector2.ZERO # pitch and roll of the ground under it
	var _sink := 0.0; var _swing := Vector2.ZERO; var _speed := 0.0
	var _new := true
	var _turned := {} # bone -> its turn from rest, in the space of the beast
	var _placed := {}

	func start(lib: UnitLibrary, side: int, s: BattleSim) -> void:
		sim = s; team = side
		rig = lib.meta.units[lib.letter + "-U11"].rig; gait = rig.gait
		root = (load("%s%s-U11-rig.glb" % [lib.dir, lib.letter]) as PackedScene).instantiate()
		bones = root.find_children("*", "Skeleton3D", true, false)[0]
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/beast.gdshader"); m.set_shader_parameter("atlas", load(lib.dir + "atlas.png")); m.set_shader_parameter("team", TEAMS[team])
		for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false): n.material_override = m; n.extra_cull_margin = 8.0
		body = bones.find_bone(rig.body); height = _rest(body).y; trunk = rig.trunk; spider = rig.legs.size() > 4
		for l: Dictionary in rig.legs:
			var g := Leg.new(); g.hip = bones.find_bone(l.bones[0]); g.knee = bones.find_bone(l.bones[1])
			g.foot = Vector3(l.foot[0], l.foot[1], l.foot[2]); g.bend = Vector3(l.bend[0], l.bend[1], l.bend[2]).normalized(); g.phase = l.phase
			g.up = _rest(g.knee) - _rest(g.hip); g.low = g.foot - _rest(g.knee)
			if l.bones.size() > 2: g.ankle = bones.find_bone(l.bones[2]); g.low = _rest(g.ankle) - _rest(g.knee); g.sole = _rest(g.ankle) - g.foot
			legs.append(g)

	func _rest(b: int) -> Vector3: return bones.get_bone_global_rest(b).origin
	func _ground(p: Vector3) -> Vector3: return Vector3(p.x, sim.height(p.x, p.z), p.z)

	## Turns a bone, given in the space of the beast, and remembers where that puts it.
	func _put(b: int, turn: Quaternion, shift := Vector3.ZERO) -> void:
		var p := bones.get_bone_parent(b); var above: Quaternion = _turned.get(p, Quaternion.IDENTITY)
		var local := bones.get_bone_rest(b).origin
		if shift != Vector3.ZERO: bones.set_bone_pose_position(b, local + shift)
		elif b == body: bones.set_bone_pose_position(b, local)
		bones.set_bone_pose_rotation(b, above.inverse() * turn)
		_turned[b] = turn; _placed[b] = _placed.get(p, Vector3.ZERO) + above * (local + shift)

	static func _frame_of(way: Vector3, bend: Vector3) -> Basis:
		var y := way.normalized(); var x := y.cross(bend).normalized()
		return Basis(x, y, x.cross(y))

	func live(at: Vector3, yaw: float, state: int, t: float, vel: Vector3, dt: float) -> void:
		_t += dt
		var dead := state >= DEATH; var death := clampf(t / 1.7, 0, 1) if dead else 0.0
		var hit := state >= ATTACK and state < HIT and t < SWEEP
		if _new or root.position.distance_to(at) > 12.0:
			_new = false; _yaw = yaw; _look = yaw; root.position = at; root.rotation.y = yaw
			for l in legs: l.at = _ground(root.transform * l.foot); l.step = -1.0
		var was := _yaw
		_yaw = lerp_angle(_yaw, yaw, 1 - exp(-14 * dt)); _look = lerp_angle(_look, _yaw, 1 - exp(-2.2 * dt))
		_turn = lerpf(_turn, angle_difference(was, _yaw) / maxf(dt, .001), 1 - exp(-5 * dt))
		root.position = at; root.rotation.y = _yaw
		_speed = lerpf(_speed, vel.length() if not dead else 0.0, 1 - exp(-5 * dt))
		_walk(dt, vel, dead)
		_back(dt, state, t, hit, dead, death)
		for l in legs: _bend(l, state, t, hit, dead, death)
		_ends(dt, state, t, hit, dead)

	## Which feet stand and which step. The cycle runs with the way covered, on foot or by turning.
	func _walk(dt: float, vel: Vector3, dead: bool) -> void:
		if dead: return
		var duty: float = gait.duty; var stride: float = gait.stride
		var pace := maxf(_speed, absf(_turn) * 5.0)
		var long := stride * clampf(pace / (stride / (duty * gait.seconds)), .55, 1.5) ** .5
		var late := 0.0 # how far the worst foot is from its place
		for l in legs:
			if l.step < 0.0: late = maxf(late, (_ground(root.transform * l.foot) - l.at).length())
		var rate := pace * duty / long
		if pace < .25: rate = .55 if late > .5 else 0.0 # shifts its feet back under itself
		_cycle += rate * dt
		for l in legs:
			var p := fposmod(_cycle + l.phase, 1.0)
			var home := root.transform * l.foot
			if l.step < 0.0:
				var off := home - l.at; off.y = 0
				if p > duty and rate > 0.0 and (off.length() > .35 or pace > .6) or off.length() > stride * 1.25: l.step = 0.0; l.from = l.at
			if l.step >= 0.0:
				l.step += dt * maxf(rate / (1.0 - duty), 1.1)
				var to := _ground(home + vel.limit_length(_speed) * (duty * .5 / maxf(rate, .3)) + Vector3.UP.cross(home - root.position) * _turn * .4)
				var k := smoothstep(0, 1, l.step); l.at = l.from.lerp(to, k)
				l.lifted = sin(PI * minf(l.step, 1.0)) * float(gait.lift)
				if l.step >= 1.0: l.step = -1.0; l.at = to
			else: l.lifted = 0.0

	## Height and tilt of the body, from its feet and what it does. The men on its back stand still, so it moves little.
	func _back(dt: float, state: int, t: float, hit: bool, dead: bool, death: float) -> void:
		var front := 0.0; var hind := 0.0; var left := 0.0; var right := 0.0; var mean := 0.0; var half := legs.size() / 2.0
		for l in legs:
			var y := l.at.y - root.position.y; mean += y / legs.size()
			if l.foot.z > 0: front += y
			else: hind += y
			if l.foot.x > 0: left += y
			else: right += y
		var want := Vector2(clampf((hind - front) / half * .10, -.07, .07), clampf((left - right) / half * .10, -.06, .06)) if not dead else Vector2.ZERO
		_lean = _lean.lerp(want, 1 - exp(-3 * dt)); _sink = lerpf(_sink, clampf(mean, -.35, .25), 1 - exp(-3 * dt))
		var go := clampf(_speed / 2.0, 0, 1); var beat := _cycle * TAU
		var pitch := _lean.x + .012 * sin(beat * 2.0) * go; var roll := _lean.y + (.010 if spider else .022) * sin(beat) * go; var turn := .02 * sin(beat) * go
		var down := _sink - .10 - .06 * absf(sin(beat * 2.0)) * go + .04 * sin(_t * 1.1); var ahead := 0.0
		if hit: # draws back, then throws its weight forward
			var a := _blow(t); ahead = (a.y * .7 - a.x * .45); down -= .15 * a.x + .1 * a.y
			match state - ATTACK:
				0: turn += .10 * a.y - .09 * a.x
				1: turn -= .10 * a.y - .09 * a.x
				_: pitch += -.05 * a.x + .06 * a.y
		elif state >= HIT and state < DOWN: pitch -= .07 * sin(minf(t * 7.0, PI)); down -= .2 * sin(minf(t * 5.0, PI))
		elif state == DOWN: var k := sin(clampf(t / 2.2, 0, 1) * PI); down -= 1.3 * k; pitch += .09 * k; roll += .10 * k
		if dead:
			var fall := death * death * (1.0 + .06 * sin(minf(death * 9.0, 9.0)) * (1.0 - death)); var side := 1.0 if state % 2 else -1.0
			if spider: down = lerpf(down, -height + 1.9, fall); pitch += .10 * fall; roll += .16 * side * fall
			else: down = lerpf(down, -height + 2.7, fall); roll += side * 1.42 * fall; pitch += .12 * sin(death * PI)
		_put(body, Basis(Vector3.UP, turn).rotated(Vector3.RIGHT, pitch).rotated(Vector3.BACK, roll).get_rotation_quaternion(), Vector3(0, down, ahead))

	## Weight of drawing back (x) and of the blow (y) in the course of a sweep.
	static func _blow(t: float) -> Vector2:
		return Vector2(smoothstep(0, .7, t) * (1 - smoothstep(.78, BLOW, t)), smoothstep(.80, BLOW + .04, t) * (1 - smoothstep(1.35, 2.3, t)))

	## Bends hip and knee so that the sole gets where it belongs.
	func _bend(l: Leg, state: int, t: float, hit: bool, dead: bool, death: float) -> void:
		var turn: Quaternion = _turned[body]; var hip: Vector3 = _placed[body] + turn * bones.get_bone_rest(l.hip).origin
		var p := root.transform.affine_inverse() * (l.at + Vector3(0, l.lifted, 0)); var bend := l.bend; var toe := .45 * l.lifted / float(gait.lift)
		if hit:
			var a := _blow(t); var kind := state - ATTACK; var mine := signf(l.foot.x)
			if spider and l.foot.z > 6.0: p += Vector3(-mine * 1.2 * a.y, 5.5 * a.x + .4 * a.y, 1.0 * a.x + 3.6 * a.y) # stabs with its first pair
			elif not spider and l.foot.z > 0:
				if kind == 3 and mine > 0: p += Vector3(0, 2.6 * a.x, 1.0 * a.x + .8 * a.y); toe -= .5 * a.x # stamps
				elif trunk.is_empty() and kind < 2 and mine == (1.0 if kind == 0 else -1.0): # the bear strikes with a paw
					p += Vector3(mine * 1.4 * a.x - mine * 2.8 * a.y, 2.9 * a.x + 2.2 * a.y * (1 - smoothstep(1.2, 1.7, t)), .8 * a.x + 2.0 * a.y); toe -= .8 * maxf(a.x, a.y)
		if dead:
			var k := smoothstep(.1, .95, death)
			if spider: # curls up its legs over itself
				p = p.lerp(_placed[body] + Vector3(l.foot.x * .30, 2.2, 1.4 + (l.foot.z - 1.4) * .34), k)
			else:
				p = p.lerp(_placed[body] + turn * (l.foot * Vector3(1, .0, 1.15) - _rest(body) + Vector3(0, .7 + .3 * l.phase, 0)), k)
				p.y = maxf(p.y, .25); bend = l.bend.lerp(turn * l.bend, k)
		var to := p + (l.sole if l.ankle >= 0 else Vector3.ZERO)
		var a1 := l.up.length(); var a2 := l.low.length(); var way := to - hip; var d := clampf(way.length(), absf(a1 - a2) + .05, (a1 + a2) * .9985); way = way.normalized()
		var x := (a1 * a1 - a2 * a2 + d * d) / (2 * d); var h := sqrt(maxf(a1 * a1 - x * x, 0.0))
		var out := (bend - way * bend.dot(way)).normalized(); var up := way * x + out * h; var low := way * d - up
		_put(l.hip, (_frame_of(up, bend) * _frame_of(l.up, l.bend).inverse()).get_rotation_quaternion())
		_put(l.knee, (_frame_of(low, bend) * _frame_of(l.low, l.bend).inverse()).get_rotation_quaternion())
		if l.ankle >= 0: _put(l.ankle, turn if dead else Quaternion(Vector3.RIGHT, toe) * Quaternion(Vector3.UP, 0.0))

	## Head, trunk, ears, tail, jaw, fangs and abdomen.
	func _ends(dt: float, state: int, t: float, hit: bool, dead: bool) -> void:
		var base: Quaternion = _turned[body]; var go := clampf(_speed / 2.0, 0, 1); var beat := _cycle * TAU; var calm := 0.0 if dead else 1.0
		var lag := clampf(angle_difference(_yaw, _look) * -.8, -.5, .5)
		var yaw := lag + (.10 * sin(_t * .37) + .05 * sin(_t * .83)) * calm; var pitch := (.05 * sin(beat * 2.0 + .8) * go + .03 * sin(_t * .9)) * calm; var gape := .04 + .04 * sin(_t * 1.3)
		if hit:
			var a := _blow(t)
			match state - ATTACK:
				0: yaw += -.65 * a.x + .85 * a.y; pitch += .35 * a.x + .55 * a.y
				1: yaw += .65 * a.x - .85 * a.y; pitch += .35 * a.x + .55 * a.y
				2: pitch += .75 * a.x - .60 * a.y
				3: pitch += -.45 * a.x + .45 * a.y
			gape += .55 * maxf(a.x, a.y)
		elif state >= HIT and state < DEATH: pitch -= .35 * sin(minf(t * 4.0, PI)); gape += .4 * sin(minf(t * 4.0, PI))
		if dead: pitch += .25 * smoothstep(.5, 1.6, t); gape = .25
		# The free ends swing after the head: a damped pendulum.
		var pull := Vector2(-yaw * 1.6 - _turn * .9, pitch * -.8 - .06 * _speed)
		_swing = _swing.lerp(pull, 1 - exp(-2.6 * dt))
		if rig.head:
			var q := base * Quaternion(Vector3.UP, yaw) * Quaternion(Vector3.RIGHT, pitch); _put(bones.find_bone(rig.head), q)
			var last := q
			for i in trunk.size():
				var k := (i + 1.0) / trunk.size()
				var bow := _swing.x * .28 + .10 * k * sin(_t * 1.15 - i * .75) * calm; var curl := _swing.y * .15 + (.06 * k * sin(_t * .8 - i * .6) + .05 * go * sin(beat * 2.0 - i * .8)) * calm
				if hit:
					var a := _blow(t); var side: float = [1.0, -1.0, 0.0, 0.0][state - ATTACK]
					bow += side * (-.25 * a.x + .30 * a.y); curl += -.42 * maxf(a.x * .8, a.y) # stretched out ahead for the blow
				if dead: curl = -.12
				last = last * Quaternion(Vector3.UP, 0.0) * Quaternion(Vector3.BACK, bow) * Quaternion(Vector3.RIGHT, curl); _put(bones.find_bone(trunk[i]), last)
			for i in rig.ears.size():
				var s := 1.0 if i == 0 else -1.0; var flap := (.16 + .16 * sin(_t * 1.7 + i * .5) + .08 * go * sin(beat * 2.0)) * calm + (.5 * _blow(t).x if hit else 0.0)
				_put(bones.find_bone(rig.ears[i]), q * Quaternion(Vector3.UP, -s * flap))
			if rig.jaw: _put(bones.find_bone(rig.jaw), q * Quaternion(Vector3.RIGHT, gape))
		for i in rig.fangs.size(): _put(bones.find_bone(rig.fangs[i]), base * Quaternion(Vector3.UP, (1.0 if i == 0 else -1.0) * (.12 * sin(_t * 3.1) + gape * .8)) * Quaternion(Vector3.RIGHT, -gape * .6))
		if rig.abdomen: _put(bones.find_bone(rig.abdomen), base * Quaternion(Vector3.UP, clampf(_turn * -.06, -.05, .05)) * Quaternion(Vector3.RIGHT, .02 * sin(_t * 1.4) * calm + (-.05 * _blow(t).x if hit else 0.0)))
		if rig.tail: _put(bones.find_bone(rig.tail), base * Quaternion(Vector3.BACK, (.35 * sin(_t * 1.3) * (.5 + .5 * sin(_t * .31)) + .15 * go * sin(beat)) * calm) * Quaternion(Vector3.RIGHT, .1))
