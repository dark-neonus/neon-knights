extends RefCounted
## `-- skill <race> <folder> [first] [last]`: the hero uses every active skill in the middle of a battle; a picture of each, of the tree, the spell wheel and blood.
static func run(main: Node, race: String, folder: String) -> void:
	var args := OS.get_cmdline_user_args(); var first := int(args[3]) if args.size() > 3 else 0; var last := int(args[4]) if args.size() > 4 else 99
	DirAccess.make_dir_recursive_absolute(folder); Settings.load(); Skills.path = "user://hero_test.cfg"; Skills.load(); Skills.ranks.fill(1); Skills.xp = 99999
	var shoot := func(file: String) -> void: main.get_viewport().get_texture().get_image().save_jpg("%s/%s.jpg" % [folder, file], .9)
	Skills.slots = [29, 10, 11, 16, 30, 23, 12, 17]
	if first == 0:
		var page := preload("res://ui/pages/tree.gd").new(); page.race = race; Skills.ranks[13] = 0; Skills.ranks[27] = 0; Skills.ranks[25] = 0; Skills.ranks[0] = 3
		var layer := CanvasLayer.new(); main.add_child(layer); layer.add_child(page); page.set_deferred("over", 19)
		page.scale = Vector2.ONE * main.get_viewport().get_visible_rect().size.x / 1920.
		await main.get_tree().create_timer(1.).timeout
		shoot.call("tree"); layer.queue_free()
	Skills.ranks.fill(1); Skills.save()
	var b := Battle.new(); b.options.merge({"race": race, "enemy_race": "human" if race != "human" else "necropolis", "unit": "U12", "army": 300, "skip": 42, "point": 0}, true); main.add_child(b)
	await main.get_tree().create_timer(1.5).timeout
	b.sim.cheat(true) # the test is of the pictures, the price is tested in Rust
	var wait := func(t: float) -> void: await main.get_tree().create_timer(t).timeout
	var keys := Skills.ACTIVE.keys(); var bad := 0
	for n in range(first, mini(last + 1, keys.size())):
		var i: int = keys[n]; var p := b.player; var s := b.sim.player_state(1.)
		if not s.alive: b._enter("U12", 0); await wait.call(.3); s = b.sim.player_state(1.)
		var front := Vector2(s.pos.x + sin(p.yaw) * 9, s.pos.z + cos(p.yaw) * 9)
		for k in 3: b.sim.spawn(1, k, 5, front, 3.5)
		p.pitch = .02 if i == 28 else -.16
		await wait.call(.25)
		b.sim.cast(n + 1); await wait.call(.1)
		var used: bool = b.sim.skill_waits()[n] > 0; bad += int(not used) # early: with cheats the wait is over soon
		await wait.call({3: .98, 12: 1.5, 13: 1.2, 17: 1.4, 18: .7, 26: 1.6, 6: .9, 4: .55, 10: .04, 11: .16, 24: .08, 19: .9, 20: .8, 25: .7}.get(i, .32))
		print("SKILL ", Skills.ALL[i][1], " used" if used else " NOT used")
		shoot.call("%02d_%s" % [n, Skills.ALL[i][0]])
		if i == 28: # up, a look, the dash, and down
			p.order(0, Vector2(0, 1), 5, false)
			for k in 40: b.sim.player_input(Vector2(sin(p.yaw), cos(p.yaw)), p.yaw, p.pitch, 5, 0.); await main.get_tree().process_frame
			shoot.call("%02d_wings_up" % n); p.pitch = -.35; p.press(true); await wait.call(.28); shoot.call("%02d_wings_dash" % n); await wait.call(.6)
			b.sim.cast(n + 1); await wait.call(.5); bad += int(b.sim.magic_state()[4] > 0)
		await wait.call(1.4 if i == 3 else .6)
	if last >= 18: # the spell wheel, held open and used
		Skills.ranks.fill(0); for k: int in [29, 30, 10, 11, 16, 17]: Skills.ranks[k] = 1
		b.sim.cheat(false); var key := InputEventKey.new(); key.physical_keycode = KEY_Q; key.pressed = true; b.hud.book.input(key)
		var move := InputEventMouseMotion.new(); move.relative = Vector2(60, -14); b.hud.book.input(move); await main.get_tree().create_timer(.6, true, false, true).timeout; bad += int(Engine.time_scale > .2); shoot.call("book"); Skills.ranks.fill(1); b.hud.book._wide.clear(); b.hud.book.queue_redraw(); b.hud.book._moving = true; await main.get_tree().create_timer(.5, true, false, true).timeout; shoot.call("many"); Skills.ranks.fill(0); for k: int in [29, 30, 10, 11, 16, 17]: Skills.ranks[k] = 1; bad += int(b.hud.book.pick < 0)
		var had: float = b.sim.magic_state()[0]; var i: int = b.hud.book.pick; var lmb := InputEventMouseButton.new(); lmb.button_index = MOUSE_BUTTON_LEFT; lmb.pressed = true; b.hud.book.input(lmb); bad += int(Engine.time_scale != 1.); await wait.call(.15)
		var cost: int = Skills.ACTIVE[i][1]; print("BOOK ", Skills.ALL[i][1], ", mana ", had, " to ", b.sim.magic_state()[0]); bad += int(b.sim.magic_state()[0] > had - cost + 13)
		await wait.call(3.); var plain := PackedByteArray(); plain.resize(Skills.ranks.size()); b.sim.learn(plain); b.player.yaw += PI # plain steel and clean ground, so that the blood is seen
		b.sim.cheat(true)
		for k in 14: # blows with the sword
			var s := b.sim.player_state(1.)
			if not s.alive: break
			if k % 5 == 0: b.sim.spawn(1, 0, 6, Vector2(s.pos.x + sin(b.player.yaw) * 2.5, s.pos.z + cos(b.player.yaw) * 2.5), 1.6)
			b.player.pitch = -.3; b.sim.player_input(Vector2.ZERO, b.player.yaw, -.3, 0, 1.); await wait.call(.22)
			if k in [6, 13]: shoot.call("blood_%d" % k)
	if last >= 18: # a click casts at the point looked at before, a refused one keeps the wheel open, letting go casts nothing; Y takes off and lands
		var q := InputEventKey.new(); q.physical_keycode = KEY_Q; q.pressed = true; var release: InputEventKey = q.duplicate(); release.pressed = false
		var click := InputEventMouseButton.new(); click.button_index = MOUSE_BUTTON_LEFT; click.pressed = true; var m := InputEventMouseMotion.new(); m.relative = Vector2(0, -300)
		var frames := func(t: float) -> void: await main.get_tree().create_timer(t, true, false, true).timeout
		if not b.sim.player_state(1.).alive: b._enter("U12", 0); await wait.call(.3)
		b.sim.cheat(true); b.sim.cheat(false); await wait.call(.3)
		var book: Control = b.hud.book; var had: float = b.sim.magic_state()[0]
		book.input(q); book.input(m); await frames.call(.4); book.input(release); await wait.call(.3)
		var none: bool = Engine.time_scale == 1. and book.open == 0. and b.sim.magic_state()[0] >= had; print("RELEASE casts nothing ", none); bad += int(not none)
		b.sim.cheat(true); await wait.call(.3)
		book.input(q); book.input(m); await frames.call(.4); book.mana = 0.; b.sim.cheat(false); book._try(16)
		book.cannot = true; book.input(click); await frames.call(.1)
		var kept: bool = book.open > .5 and Engine.time_scale < .5; print("REFUSED keeps it open ", kept); bad += int(not kept)
		book.input(release); b.sim.cheat(true); await wait.call(2.)
		b.player.pitch = -.2; await wait.call(.2); book.input(q); var marked: Variant = book._mark; book.input(m); await frames.call(.4); b.player.yaw += 1.2; book.pick = 29; book.input(click)
		var cast: bool = book.open == 0. and Engine.time_scale == 1. and marked != null; await wait.call(.3)
		print("CLICK casts ", cast, " at ", marked, " healing wait ", b.sim.skill_waits()[Skills.order(29)]); bad += int(not cast or b.sim.skill_waits()[Skills.order(29)] <= 0.)
		b.sim.cheat(true)
		if not b.sim.player_state(1.).alive: b._enter("U12", 0); await wait.call(.3)
		var y := InputEventKey.new(); y.physical_keycode = KEY_Y; y.pressed = true
		for up in [true, false]:
			await wait.call(2.); b.player.state = b.sim.player_state(1.); b.player.active = true; b.player._unhandled_input(y); await wait.call(.4)
			var flies: bool = b.sim.magic_state()[4] > 0; print("Y flies ", flies); bad += int(flies != up)
	if b.player.wings == null: bad += 1 # a view that did not load must not pass
	print("SKILLS ", race, " ok" if bad == 0 else " FAILED %d" % bad); main.get_tree().quit()
