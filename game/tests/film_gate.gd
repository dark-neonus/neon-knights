extends StoneGate
## A stone gate for the film camera. A shot gives "gates": [{...}], each entry:
##   x, z    metres from the shot's anchor     yaw   degrees; at 0 the ring faces +z (and -z)     size    height above the ground in metres (16)
##   shut    [from, to]: seconds in which it dies
##   color [r, g, b] of the Ember     open    0 dark .. 1 burning (0)     from, to   seconds in which it goes from dark to "open" ("lead" included)
## Humans [1,.45,.1], elves [.55,1,.75], undead [.2,1,.35], the new one [.55,.2,1]. Since 0.10.0 every field has gates of its own.
var _g := {}

func build(b: Battle, anchor: Vector3, g: Dictionary) -> void:
	_g = g
	var x: float = anchor.x + float(g.get("x", 0.0)); var z: float = anchor.z + float(g.get("z", 0.0)); var c: Array = g.get("color", [1.0, .45, .1])
	position = Vector3(x, b.sim.height(x, z), z); rotation.y = deg_to_rad(float(g.get("yaw", 0.0)))
	raise(b.sim.height, float(g.get("size", 16.0)), Color(c[0], c[1], c[2]), 41 + int(absf(x) * 7.0 + absf(z)))

func _level(_dt: float) -> float:
	var open: float = float(_g.get("open", 0.0))
	if _g.has("from"): open *= smoothstep(float(_g.from), float(_g.get("to", float(_g.from) + 2.0)), _t)
	if _g.has("shut"): open *= 1.0 - smoothstep(float(_g.shut[0]), float(_g.shut[1]), _t)
	return open
