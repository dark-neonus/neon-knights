extends Node
## Pictures of two armies that form lines and clash, from above behind our side: `line_shot.tscn -- <folder> [seconds between pictures] [pictures]`
var _b: Battle
var _n := 0
var _next := -1.0
var _t := 0.0
var _at := Vector3.ZERO
var _f := Vector3.FORWARD
func _ready() -> void:
	_b = Battle.new(); _b.bot = self
	_b.options.merge({"map": OS.get_cmdline_user_args()[3] if OS.get_cmdline_user_args().size() > 3 else "L02", "mode": "M01", "army": 700, "race": "human", "enemy_race": "necropolis", "seed": 5}, true)
	var n := PackedInt32Array(); n.resize(16); n[0] = 100; n[1] = 80; n[2] = 80; n[4] = 90; n[7] = 40; n[12] = 10
	_b.options.counts = [n, n]; _b.options.heroes = [false, false]; add_child(_b)
func play(b: Battle, dt: float) -> void:
	_t += dt
	var a := OS.get_cmdline_user_args(); var gap := float(a[1]) if a.size() > 1 else 3.0; var most := int(a[2]) if a.size() > 2 else 8
	var p := b.player; p.state = b.sim.player_state(b._acc / Battle.TICK); p.hands.position = Vector3(0, 0, 50)
	var l := b.sim.captains(0) # place and direction of each captain in a line
	Engine.time_scale = 1.0 if _next >= 0 else 3.0
	if _next < 0:
		for i in range(0, l.size(), 2): # a group in line with the enemy before it, and friends beside it
			var e: Vector4 = b.sim.nearest_enemy(l[i].x, l[i].z, 34)
			if e.w > 0 and range(0, l.size(), 2).filter(func(j: int) -> bool: return l[i].distance_to(l[j]) < 50).size() > 1: _next = _t; _at = l[i]; _f = l[i + 1]; break
		if _next < 0: return
	var side := Vector3(_f.z, 0, -_f.x)
	var q := _at - _f * 9.0 + side * 24.0; q.y = b.sim.height(q.x, q.z) + 9.0
	p.cam.position = q; p.cam.look_at(_at + _f * 12.0); p.cam.fov = 70
	if _t > _next and _n < most:
		_next = _t + gap; _n += 1; var k := _n
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/line%d.png" % [a[0], k])
		if k == most: get_tree().quit()
