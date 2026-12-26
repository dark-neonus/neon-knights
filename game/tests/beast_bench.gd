extends Node
## What the near beasts cost: many of both sides close together, milliseconds of BeastView.draw and frames per second. `<beasts per side> <picture>`
var _battle: Battle
var _times: PackedFloat32Array = []
var _clock := 0.0
var _frames := 0

func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var n := PackedInt32Array(); n.resize(16); n[Battle.BEAST] = int(OS.get_cmdline_user_args()[0])
	_battle = Battle.new(); _battle.bot = self
	_battle.options.merge({"map": "L04", "mode": "M06", "race": "human", "enemy_race": "necropolis", "seed": 5, "counts": [n, n]}, true)
	add_child(_battle); _battle.sim.clash(2, .5); _battle.sim.cheat(true)
	for i in 60: _battle.sim.step()

func play(b: Battle, dt: float) -> void:
	b.player.state = b.sim.player_state(b._acc / Battle.TICK); b.player.hands.position = Vector3(0, 0, 50)
	var flag: Vector3 = b.sim.places().flags[2]; var e: Vector4 = b.sim.thick(flag.x, flag.z)
	b.player.cam.position = Vector3(e.x - 30, e.y + 22, e.z + 40); b.player.cam.look_at(Vector3(e.x, e.y + 5, e.z)); _clock += dt
	if _clock < 5.0: return
	_times.append(b.army.spent.y / 1000.0); _frames += 1
	if _clock > 11.0:
		var sum := 0.0
		for q in _times: sum += q
		print("BEASTS %d near, %.2f ms a picture for their bones, %.1f FPS" % [b.army._beasts._all.size(), sum / _times.size(), _frames / (_clock - 5.0)])
		get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[1]); get_tree().quit()
