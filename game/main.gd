extends Node
## Menu, battle, results. For tests: `-- play` skips the menu, `-- bot <seconds> <folder>` plays by itself and takes pictures.
var _scene: Node

func _ready() -> void:
	randomize()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] == "play": _battle({})
	elif args.size() > 0 and args[0] == "bot":
		var b: RefCounted = load("res://battle/bot.gd").new(float(args[1]), args[2])
		_battle(b.options(args.slice(3)), b)
	else:
		_menu()
		if args.size() > 0 and args[0] == "flow": load("res://battle/flow_test.gd").new().run(self, args[1])

func _swap(n: Node) -> void:
	if _scene: _scene.queue_free()
	_scene = n; add_child(n)

func _menu() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var m: Node = (load("res://ui/menu.tscn") as PackedScene).instantiate()
	m.start.connect(func(o: Dictionary): _battle(o)); _swap(m)

func _battle(o: Dictionary, bot: RefCounted = null) -> void:
	var b := Battle.new(); b.options.merge(o, true); b.bot = bot
	b.left.connect(_menu)
	b.over.connect(func(r: Dictionary):
		var s: Node = (load("res://ui/results.tscn") as PackedScene).instantiate()
		s.again.connect(func(): _battle(o)); s.menu.connect(_menu); _swap(s); s.open(r))
	_swap(b)
