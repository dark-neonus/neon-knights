extends Node3D
## The gates that stand on a field (sim/ember.rs): those at the bases always burn, the one by the middle flag for whoever holds that.
const SIZE := 14.0
var _all: Array[Dictionary] = [] # node, flag, team
var _pool := Vector2i(-1, -1)
var _colours: Array[Color] = []

func build(sim: BattleSim, races: Array) -> void:
	_colours = [StoneGate.EMBER[races[0]], StoneGate.EMBER[races[1]]]
	if races[0] == races[1]: _colours[1] = Color(1, .12, .16) # two armies of one people
	for g: Dictionary in sim.rings():
		var node := StoneGate.new(); add_child(node)
		node.position = g.pos; node.rotation.y = g.yaw
		node.raise(sim.height, SIZE, _colours[g.team] if g.team < 2 else _colours[0], 41 + int(g.team))
		node.want = .8 if g.team < 2 else 0.0
		_all.append({"node": node, "flag": g.flag, "team": g.team, "owner": -1})

## Ten times a second.
func update(state: Dictionary) -> void:
	for g: Dictionary in _all:
		var node: StoneGate = g.node
		if g.team < 2:
			if _pool[g.team] > state.pool[g.team]: node.pulse = 1.0
			if state.pool[g.team] <= 0 and _pool[g.team] >= 0: node.want = .12 # nobody comes any more
		elif g.flag < state.flags.size():
			var f: Dictionary = state.flags[g.flag]
			if f.owner >= 0 and f.owner != g.owner: node.paint(_colours[f.owner]); node.pulse = 1.0
			g.owner = f.owner; node.want = absf(f.progress) if f.owner >= 0 else 0.0
	_pool = state.pool

func colour(team: int) -> Color: return _colours[team]
