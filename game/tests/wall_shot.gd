extends Node
## A wall of pikemen seen from the front: `wall_shot.tscn -- <picture>`
var _b: Battle
var _t := 0.0
var _done := false
func _ready() -> void:
	_b = Battle.new(); _b.bot = self
	_b.options.merge({"map": "L01", "mode": "M01", "army": 260, "race": "human", "enemy_race": "necropolis", "seed": 5}, true)
	var n := PackedInt32Array(); n.resize(18); n[17] = 200; n[12] = 8
	var e := PackedInt32Array(); e.resize(18); e[0] = 150; e[2] = 100; e[12] = 8
	_b.options.counts = [n, e]; _b.options.heroes = [false, false]; add_child(_b)
func play(b: Battle, dt: float) -> void:
	_t += dt
	if _done: return
	var p := b.player; p.state = b.sim.player_state(b._acc / Battle.TICK); p.hands.position = Vector3(0, 0, 50)
	Engine.time_scale = 3.0
	var l := b.sim.captains(0)
	for i in range(0, l.size(), 2):
		if _done: break
		var e: Vector4 = b.sim.nearest_enemy(l[i].x, l[i].z, 60)
		var flat := range(-2, 3).all(func(k: int) -> bool: var w: Vector3 = l[i] + Vector3(l[i + 1].z, 0, -l[i + 1].x) * k * 3.0 + l[i + 1] * 6.0; return absf(b.sim.height(w.x, w.z) - b.sim.height(l[i].x, l[i].z)) < 0.5)
		if flat and e.w > 0 and Vector2(e.x - l[i].x, e.z - l[i].z).length() > 14 or _t > 24:
			print("SHOT at ", _t)
			_done = true; Engine.time_scale = 1.0
			var at: Vector3 = l[i]; var f: Vector3 = l[i + 1]
			var q := at + f * 9.0 + Vector3(f.z, 0, -f.x) * 3.0; q.y = b.sim.height(q.x, q.z) + 2.6
			var to := at + f * 2.0; to.y = b.sim.height(to.x, to.z) + 1.0
			# a moment for the ranks to close and the shields to come up
			for k in 20:
				p.cam.position = q; p.cam.look_at(to); p.cam.fov = 60
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
			get_tree().quit()
			return
