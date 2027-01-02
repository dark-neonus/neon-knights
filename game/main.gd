extends Node
## Menu, battle, results. For tests: `-- play` skips the menu, `-- bot <seconds> <folder>` plays by itself and takes pictures.
var _scene: Node

func _ready() -> void:
	randomize()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] == "play": _battle({})
	elif args.size() > 0 and args[0] == "bot":
		var b: RefCounted = load("res://tests/bot.gd").new(float(args[1]), args[2])
		_battle(b.options(args.slice(3)), b)
	elif args.size() > 0 and args[0] == "hero":
		var h: RefCounted = load("res://tests/hero_test.gd").new(60.0, args[1])
		_battle(h.options(args.slice(2)), h)
	elif args.size() > 1 and args[0] == "state": # goes on from the file of a bug report, to play it
		var o := Saves.fetch(args[1])
		if o: _battle(o)
		else: push_error("Not a saved battle: " + args[1]); get_tree().quit(1)
	elif args.size() > 0 and args[0] == "film": var f: RefCounted = load("res://tests/film.gd").new(args[1], args[2]); _battle(f.given(), f)
	elif args.size() > 0 and args[0] == "siege": var s: Node = load("res://tests/siege_test.gd").new(); add_child(s); s.run(args.slice(1))
	elif args.size() > 0 and args[0] == "keep": var k: Node = load("res://tests/keep_test.gd").new(); add_child(k); k.run(args.slice(1))
	elif args.size() > 0 and args[0] == "beast": var g: Node = load("res://tests/beast_test.gd").new(); add_child(g); g.run(args.slice(1))
	elif args.size() > 0 and args[0] == "folk": var g: Node = load("res://tests/folk_test.gd").new(); add_child(g); g.run(args.slice(1))
	elif args.size() > 0 and args[0] == "engine": var g: Node = load("res://tests/engine_test.gd").new(); add_child(g); g.run(args.slice(1))
	elif args.size() > 0 and args[0] == "fire": var g: Node = load("res://tests/fire_test.gd").new(); add_child(g); g.run(args.slice(1))
	elif args.size() > 0 and args[0] == "skill": load("res://tests/skill_test.gd").run(self, args[1], args[2])
	elif args.size() > 0 and args[0] == "bridges": var c: Node = load("res://tests/bridge_test.gd").new(); add_child(c); c.run(args.slice(1))
	elif args.size() > 0 and args[0] == "climb": var c: Node = load("res://tests/climb_test.gd").new(); add_child(c); c.run(args.slice(1))
	elif args.size() > 0 and args[0] == "walk": var w: Node = load("res://tests/walk_test.gd").new(); add_child(w); w.run(args.slice(1))
	elif args.size() > 0 and args[0] == "previews": var p: Node = load("res://tests/preview_shots.gd").new(); add_child(p); p.run(args.slice(1))
	else:
		_menu()
		if args.size() > 0 and args[0] == "flow": load("res://tests/flow_test.gd").new().run(self, args[1])

func _swap(n: Node) -> void:
	if _scene: _scene.queue_free()
	_scene = n; add_child(n)

func _menu() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var m: Node = (load("res://ui/pages/menu.tscn") as PackedScene).instantiate()
	m.start.connect(func(o: Dictionary): _battle(o)); m.load_file.connect(_load); _swap(m)

## Goes on with a saved battle.
func _load(file: String) -> void:
	var o := Saves.read(file)
	if o: _battle(o)
	else: OS.alert("This save cannot be read: " + file, "Neon Knights")

func _battle(o: Dictionary, bot: RefCounted = null) -> void:
	var b := Battle.new(); b.options.merge(o, true); b.bot = bot
	b.left.connect(_menu); b.load_file.connect(_load)
	b.over.connect(func(r: Dictionary):
		var s: Node = (load("res://ui/pages/results.tscn") as PackedScene).instantiate()
		s.again.connect(func(): var fresh := o.duplicate(); fresh.erase("saved"); _battle(fresh)); s.menu.connect(_menu); _swap(s); s.open(r))
	_swap(b)
