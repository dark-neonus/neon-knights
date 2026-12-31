class_name CampBreak extends Node3D
## Tents, banners and the other goods of the camps: they fall to one strong blow (a blast, a stone, a hammer's wave, a giant's sweep).
var _sim: BattleSim
var _things: Array[Dictionary] = [] # {node, r, solid}

func _init(sim: BattleSim) -> void:
	_sim = sim

func add(node: Node3D, solid: float) -> void:
	_things.append({node = node, r = maxf(solid, .6), solid = solid})

func blow(at: Vector3, radius: float) -> void:
	for i in range(_things.size() - 1, -1, -1):
		var t: Dictionary = _things[i]
		var node: Node3D = t.node
		var p := node.global_position
		if Vector2(p.x - at.x, p.z - at.z).length() > radius * .7 + t.r or absf(p.y - at.y) > 8.0: continue
		_things.remove_at(i)
		node.visible = false
		if t.solid > 0: _sim.remove_obstacle(p.x, p.z)
		var heap := Heap.make(Vector2.ONE * maxf(t.r * 1.4, 1.2), .3, "E") # cloth and timber
		add_child(heap); heap.global_position = p
		var d := CPUParticles3D.new(); d.mesh = CastleView._puff(); d.one_shot = true; d.explosiveness = .9; d.amount = 10; d.lifetime = 1.6
		d.direction = Vector3.UP; d.spread = 80; d.initial_velocity_max = 3.0; d.gravity = Vector3(0, -1, 0); d.color = Color(.55, .48, .4, .7)
		add_child(d); d.global_position = p + Vector3(0, 1, 0); d.finished.connect(d.queue_free); d.emitting = true
