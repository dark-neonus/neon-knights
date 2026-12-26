extends RefCounted
## `-- skill <race> <folder>`: the hero uses every active skill in the middle of a battle; one picture of each.
static func run(main: Node, race: String, folder: String) -> void:
	DirAccess.make_dir_recursive_absolute(folder); Settings.load(); Skills.path = "user://hero_test.cfg"; Skills.load(); Skills.ranks.fill(1); Skills.xp = 99999
	var page := preload("res://ui/pages/tree.gd").new(); page.race = race; Skills.slots = [1, 5, 7, 10, 22]; Skills.ranks[25] = 0; Skills.ranks[24] = 0; Skills.ranks[22] = 0; Skills.ranks[0] = 3
	var layer := CanvasLayer.new(); main.add_child(layer); layer.add_child(page); page.set_deferred("over", 7)
	var fit := main.get_viewport().get_visible_rect().size.x / 1920.; page.scale = Vector2.ONE * fit
	await main.get_tree().create_timer(1.).timeout
	main.get_viewport().get_texture().get_image().save_png(folder + "/tree.png"); layer.queue_free()
	Skills.ranks.fill(1); Skills.save()
	var b := Battle.new(); b.options.merge({"race": race, "enemy_race": "human" if race != "human" else "necropolis", "unit": "U12", "army": 300, "skip": 42, "point": 0}, true); main.add_child(b)
	await main.get_tree().create_timer(1.5).timeout
	var keys := Skills.ACTIVE.keys(); var bad := 0
	for n in keys.size():
		var i: int = keys[n]; var p := b.player; var s := b.sim.player_state(1.)
		if not s.alive: b._enter("U12", 0); await main.get_tree().create_timer(.3).timeout; s = b.sim.player_state(1.)
		var front := Vector2(s.pos.x + sin(p.yaw) * 8, s.pos.z + cos(p.yaw) * 8)
		for k in 3: b.sim.spawn(1, k, 5, front, 3.5)
		p.pitch = .35 if i == 24 else -.12
		await main.get_tree().create_timer(.25).timeout
		b.sim.cast(n + 1); await main.get_tree().create_timer(.12).timeout
		var used: bool = b.sim.skill_waits()[n] > 0; bad += int(not used) # early: with cheats the wait is over soon
		await main.get_tree().create_timer(.98 if i in [5, 7, 26, 25, 24] else .1 if i in [10, 13, 21] else .38).timeout
		print("SKILL ", Skills.ALL[i][1], " used" if used else " NOT used")
		main.get_viewport().get_texture().get_image().save_png("%s/%02d_%s.png" % [folder, n, Skills.ALL[i][0]])
		await main.get_tree().create_timer(1.2 if i in [5, 24] else .5).timeout
	print("SKILLS ", race, " ok" if bad == 0 else " FAILED %d" % bad); main.get_tree().quit()
