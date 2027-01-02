extends RefCounted
## The last seconds of a battle for a report of a bug: the player and his eyes ten times a second, every soldier once a second, all events.
## Kept in memory only and forgotten as it grows old; profile/bugs.gd writes it down when the player reports something. docs/BUGS.md tells what is in it.

const KEPT := 13. # seconds, a little more than the copies of the battle reach back
const PLAYER_EVERY := .1
const MEN_EVERY := 1.

var _b: Battle
var _clock := 0. # of the pictures, so that it goes on evenly whatever the battle does
var _rows: Array = [] # [clock, kind, data], the oldest first
var _wait := 0.
var _men := 0.
var _frames := PackedFloat32Array()


func _init(b: Battle) -> void: _b = b


## Once a picture, with the events of this picture.
func frame(dt: float, heard: PackedFloat32Array) -> void:
	_clock += dt; _wait -= dt; _men -= dt
	_frames.append(snappedf(dt * 1000., .1))
	if heard.size(): _rows.append([_clock, "events", heard])
	if _wait <= 0.:
		_wait = PLAYER_EVERY
		var c := _b.player.cam
		_rows.append([_clock, "me", [_b._match.get("time", 0.), _b.player.state, _b.player.yaw, _b.player.pitch, c.global_transform, c.fov, _frames, _b.spent.duplicate()]])
		_frames = PackedFloat32Array()
	if _men <= 0.: _men = MEN_EVERY; _rows.append([_clock, "men", _b.sim.footprint()])
	if _rows[0][0] < _clock - KEPT - 1.: # not with every picture
		var n := _rows.bsearch_custom(_clock - KEPT, func(r: Variant, t: Variant) -> bool: return r[0] < t if r is Array else r < t[0])
		_rows = _rows.slice(n)


## Where he looked at a second of the battle.
func look_at(t: float) -> Vector2:
	var best := Vector2(_b.player.yaw, _b.player.pitch); var off := INF
	for r: Array in _rows:
		if r[1] == "me" and absf(r[2][0] - t) < off: off = absf(r[2][0] - t); best = Vector2(r[2][2], r[2][3])
	return best


## What is kept now, for `text` on another thread.
func rows() -> Array: return _rows.duplicate()


## Lines of JSON, `s` seconds before the report.
static func text(kept: Array) -> String:
	var out := PackedStringArray()
	if kept.is_empty(): return ""
	var now: float = kept[-1][0]
	for r: Array in kept:
		var d := {"s": snappedf(r[0] - now, .001), "k": r[1]}
		match r[1]:
			"men": d.men = Marshalls.raw_to_base64(r[2])
			"events": d.all = Array(r[2]).map(func(v: float) -> float: return snappedf(v, .01)) # six numbers each: kind (enum of battle.gd), x, y, z, a, b
			"me":
				var m: Array = r[2]; var eyes: Transform3D = m[4]
				d.merge({"t": m[0], "yaw": m[2], "pitch": m[3], "eyes": _list(eyes.origin), "ahead": _list(-eyes.basis.z), "fov": m[5], "frames_ms": Array(m[6]), "spent_us": Array(m[7])})
				var state := {}
				for key: String in m[1]:
					var v: Variant = m[1][key]
					state[key] = _list(v) if v is Vector3 or v is Vector2 else Array(v) if v is PackedFloat32Array else v
				d.state = state
		out.append(JSON.stringify(d))
	return "\n".join(out) + "\n"


static func _list(v: Variant) -> Array:
	return [snappedf(v.x, .001), snappedf(v.y, .001), snappedf(v.z, .001)] if v is Vector3 else [snappedf(v.x, .001), snappedf(v.y, .001)]
