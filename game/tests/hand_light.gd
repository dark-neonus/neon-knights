extends Node
## A fireball in the hand and a spell by night: scripts/turn.sh godot --path game res://tests/hand_light.tscn -- <folder> [people]
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var people := a[1] if a.size() > 1 else "human"
	Settings.load(); Skills.path = "user://hero_test.cfg"; Skills.load(); Skills.ranks.fill(1)
	var b := Battle.new(); b.options.merge({"race": people, "enemy_race": "elf", "unit": "U12", "army": 300, "skip": 20, "point": 0, "weather": "W01", "hour": 0.5}, true); add_child(b)
	var wait := func(t: float) -> void: await get_tree().create_timer(t).timeout
	await wait.call(1.5); b.sim.cheat(true)
	var p := b.player; var s := b.sim.player_state(1.); var front := Vector2(s.pos.x + sin(p.yaw) * 5, s.pos.z + cos(p.yaw) * 5)
	b.sim.spawn(0, 0, 4, front, 2.5); p.pitch = -.12
	for shot: Array in [["sword", 0, 0], ["fireball", 3, 0], ["held", 3, 0], ["spell", 0, 11], ["horse", 0, -1]]:
		p.take(shot[1]); await wait.call(1.4)
		if shot[0] == "held": p.press(true); await wait.call(.9)
		if shot[2] < 0: p.order(0, Vector2(0, .1), 16, false); b.sim.player_input(Vector2(0, .1), p.yaw, p.pitch, 16, 0.); await wait.call(.8)
		if shot[2] > 0: b.sim.cast(shot[2]); await wait.call(.45)
		print(shot[0], " ", b.sim.casters(1.), " ", p.state.get("ready"), " ", p.state.get("wait"))
		get_viewport().get_texture().get_image().save_png("%s/hand_%s.png" % [a[0], shot[0]])
	print("casters ", b.sim.casters(1.)); get_tree().quit()
