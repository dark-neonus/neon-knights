extends Node
## Pictures of a shield wall with its captain: `line_shot.tscn -- <folder>`
var _b: Battle
var _t := 0.0
var _n := 0
var _next := 0.0 # seconds
func _ready() -> void:
	_b = Battle.new(); _b.bot = self
	_b.options.merge({"map": "L01", "mode": "M01", "army": 600, "race": "human", "enemy_race": "necropolis", "seed": 5}, true)
	var n := PackedInt32Array(); n.resize(16); n[0] = 90; n[1] = 80; n[2] = 80; n[4] = 90; n[12] = 8
	_b.options.counts = [n, n]; _b.options.heroes = [false, false]; add_child(_b)
func play(b: Battle, dt: float) -> void:
	_t += dt
	var p := b.player; p.state = b.sim.player_state(b._acc / Battle.TICK); p.hands.position = Vector3(0, 0, 50)
	var l := b.sim.captains(0)
	Engine.time_scale = 4.0 if l.size() < 2 and _n == 0 else 1.0
	if l.size() < 2: return
	var f := l[1]; var side := Vector3(f.z, 0, -f.x)
	var q := l[0] - f * 40.0 + side * 25.0; q.y = b.sim.height(q.x, q.z) + 34.0
	p.cam.position = q; p.cam.look_at(l[0] + f * 7.0 + Vector3(0, .5, 0)); p.cam.fov = 70
	if _t > _next and _n < 12:
		_next = _t + 4.0; _n += 1
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/line%d.png" % [OS.get_cmdline_user_args()[0], _n])
		if _n == 12: get_tree().quit()
