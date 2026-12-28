class_name UnitGroups
## The order in which soldiers are offered everywhere: groups with headings, the weakest first in each. Only for the eye; the numbers of the kinds stay.

## Kind numbers: 0 is U01; 16 is the captain in the saddle, so the pikemen (U17) are 17. A new kind goes into its line here.
const PIKEMAN := 17
const GROUPS := [
	["People", [15, 14]],
	["Foot", [0, 1, PIKEMAN, 4, 12, 5]],
	["Bows and crossbows", [2, 3]],
	["Mages", [9, 8, 18]],
	["Riders and flyers", [7, 13]],
	["Giants", [6, 10]],
	["Hero", [11]],
]

## The model and picture number of a kind, and back.
static func id(kind: int) -> String: return "U17" if kind == PIKEMAN else "U%02d" % (kind + 1)
static func kind_of(unit: String) -> int: return PIKEMAN if unit == "U17" else int(unit.right(2)) - 1

## Picture of a kind in a panel; who has none yet shows the peasant.
static func face(people: String, kind: int) -> String:
	var file := "res://ui/art/skins/%s/unit_%s.jpg" % [people, id(kind)]
	return file if ResourceLoader.exists(file) or kind < 18 else "res://ui/art/skins/%s/unit_U15.jpg" % people

## The groups with only the kinds in `kinds`; empty groups are left out.
static func of(kinds: Array) -> Array:
	var out: Array = []
	for g: Array in GROUPS:
		var some: Array = g[1].filter(func(k: int) -> bool: return k in kinds)
		if some: out.push_back([g[0], some])
	return out

## Places for pictures of equal width in panels, one for each group, in `most` rows that all fill `width`; `gap` between panels, `pad` inside their sides, `inner` between pictures:
## [kinds in order, their left edges and rows, panels as [title, x, row, width], width of a picture].
static func lay(groups: Array, width: float, gap: float, widest: float, most := 2, pad := 6., inner := 3.) -> Dictionary:
	var total := 0
	for g: Array in groups: total += g[1].size()
	var room := total / most + 2 # pictures in the first row at most
	var rows: Array = [[]]; var n := 0
	for g: Array in groups:
		if n + g[1].size() > room and rows.size() < most: rows.push_back([]); n = 0
		rows[-1].push_back(g); n += g[1].size()
	var wide := widest
	var taken := func(row: Array, w: float) -> float: # by a row with pictures of width w
		var sum := gap * (row.size() - 1)
		for g: Array in row: sum += g[1].size() * w + (g[1].size() - 1) * inner + 2. * pad
		return sum
	for row: Array in rows:
		var count := 0
		for g: Array in row: count += g[1].size()
		wide = minf(wide, (width - taken.call(row, 0.)) / maxi(count, 1))
	var out := {"kinds": [], "at": [], "heads": [], "wide": wide}
	for r in rows.size():
		var spare: float = (width - taken.call(rows[r], wide)) / maxi(rows[r].size(), 1) # shared by the panels of the row
		var x := 0.
		for g: Array in rows[r]:
			var high: float = g[1].size() * (wide + inner) - inner
			var panel := high + 2. * pad + spare
			out.heads.push_back([g[0], x, r, panel])
			var at := x + (panel - high) * .5
			for k: int in g[1]:
				out.kinds.push_back(k); out.at.push_back(Vector2(at, r)); at += wide + inner
			x += panel + gap
	return out
