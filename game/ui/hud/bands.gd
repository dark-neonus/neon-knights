extends RefCounted
## The groups of our soldiers on the map: an outline around each and its short name. Groups that touch share one outline.
## The groups come from BattleSim.bands(): name, men, at, hull, all in metres.

const Kit := preload("res://ui/kit/kit.gd")
const TONE := Color(.66, .84, 1.)
const ROW := 3 # names side by side before a new row begins
const LEAST := 11. # dots from the men to the outline: on a map of a great land it stands further off, and groups join sooner
const ROOM := 6. # metres of the same that the hulls have already

var _lots: Array = [] # {outline, box, names, men, at}
var _groups: Array = []
var _wide := 0. # metres a dot for which they were joined


func take(groups: Array) -> void: _groups = groups; _wide = 0.


## Joins the groups for a map of so many metres a dot; nothing to do while neither has changed.
func join(metres: float, k: float) -> void:
	if metres == _wide: return
	_wide = metres; _lots.clear()
	var more := LEAST * k * metres - ROOM
	for g: Dictionary in _groups:
		var hull: PackedVector2Array = g.hull
		if more > 0.: hull = Geometry2D.offset_polygon(hull, more)[0]
		var lot := {"outline": hull, "box": _box(hull), "names": [g.name], "men": g.men, "at": g.at}
		var k := 0
		while k < _lots.size():
			var o: Dictionary = _lots[k]
			var one := _one(lot.outline, o.outline) if lot.box.intersects(o.box) else PackedVector2Array()
			if one.is_empty(): k += 1; continue
			var men: int = lot.men + o.men
			lot = {"outline": one, "box": _box(one), "names": o.names + lot.names, "men": men, "at": (lot.at * lot.men + o.at * o.men) / men}
			_lots.remove_at(k); k = 0 # the greater one may touch those before
		_lots.append(lot)


## Both outlines as one, empty if they do not touch.
static func _one(a: PackedVector2Array, b: PackedVector2Array) -> PackedVector2Array:
	var rims := Geometry2D.merge_polygons(a, b).filter(func(p: PackedVector2Array) -> bool: return not Geometry2D.is_polygon_clockwise(p)) # clockwise: a hole
	return rims[0] if rims.size() == 1 else PackedVector2Array()


static func _box(p: PackedVector2Array) -> Rect2:
	var r := Rect2(p[0], Vector2.ZERO)
	for v in p: r = r.expand(v)
	return r


func draw(on: Control, place: Callable, inner: Rect2, k: float) -> void:
	var rim := PackedVector2Array([inner.position, Vector2(inner.end.x, inner.position.y), inner.end, Vector2(inner.position.x, inner.end.y)])
	for l: Dictionary in _lots:
		var p := PackedVector2Array()
		for v: Vector2 in l.outline: p.append(place.call(v))
		if not _box(p).intersects(inner): continue
		for part in Geometry2D.intersect_polygons(p, rim):
			if part.size() > 2 and not Geometry2D.triangulate_polygon(part).is_empty(): on.draw_colored_polygon(part, Color(TONE, .13))
		p.append(p[0])
		for line in Geometry2D.intersect_polyline_with_polygon(p, rim):
			if line.size() > 1: on.draw_polyline(line, Color(.03, .05, .09, .55), 3. * k, true); on.draw_polyline(line, Color(TONE, .9), 1.3 * k, true)


## Names in the middle of their groups; `taken`: places on the map where something else stands.
func write(on: Control, place: Callable, inner: Rect2, k: float, taken: Array) -> void:
	var tall := int(12.5 * k)
	for l: Dictionary in _lots:
		var at: Vector2 = place.call(l.at)
		if not inner.has_point(at): continue
		var rows := PackedStringArray()
		for i in range(0, l.names.size(), ROW): rows.append(" ".join(PackedStringArray(l.names.slice(i, i + ROW))))
		var wide := 0.
		for r in rows: wide = maxf(wide, Kit.bold.get_string_size(r, HORIZONTAL_ALIGNMENT_LEFT, -1, tall).x)
		var size := Vector2(wide, tall * rows.size())
		at = at.clamp(inner.position + size * .5, inner.end - size * .5)
		var box := Rect2(at - size * .5, size)
		for step: float in [0., 1., -1., 2., -2., 3., -3., 4., -4.]: # beside what already stands there
			box.position = at - size * .5 + Vector2(0, step * tall * .8)
			if not taken.any(func(t: Rect2) -> bool: return t.intersects(box)): break
		taken.append(box)
		for i in rows.size(): Kit.text(on, Kit.bold, Vector2(box.get_center().x, box.position.y + tall * (i + .85)), rows[i], tall, Color("eaf5ff"), Kit.CENTER, int(4 * k))
