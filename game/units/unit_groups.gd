class_name UnitGroups
## The order in which soldiers are offered everywhere: groups with headings, the weakest first in each. Only for the eye; the numbers of the kinds stay.

## Kind numbers: 0 is U01. A new kind goes into its line here.
const GROUPS := [
	["People", [15, 14]],
	["Foot", [0, 1, 4, 12, 5]],
	["Bows and crossbows", [2, 3]],
	["Mages", [9, 8]],
	["Riders and flyers", [7, 13]],
	["Giants", [6, 10]],
	["Hero", [11]],
]

## The groups with only the kinds in `kinds`; empty groups are left out.
static func of(kinds: Array) -> Array:
	var out: Array = []
	for g: Array in GROUPS:
		var some: Array = g[1].filter(func(k: int) -> bool: return k in kinds)
		if some: out.push_back([g[0], some])
	return out

## Places for pictures of equal width under their headings, in two rows within `width`: [kinds in order, their left edges and rows, headings as [title, x, row, width], width of a picture].
static func lay(groups: Array, width: float, gap: float, widest: float) -> Dictionary:
	var total := 0
	for g: Array in groups: total += g[1].size()
	var room := total / 2 + 2 # pictures in the first row at most
	var rows: Array = [[]]; var n := 0
	for g: Array in groups:
		if n + g[1].size() > room and rows.size() < 2: rows.push_back([]); n = 0
		rows[-1].push_back(g); n += g[1].size()
	var wide := widest
	for row: Array in rows:
		var count := 0
		for g: Array in row: count += g[1].size()
		wide = minf(wide, (width - gap * (row.size() - 1)) / maxi(count, 1))
	var out := {"kinds": [], "at": [], "heads": [], "wide": wide}
	for r in rows.size():
		var all := -gap
		for g: Array in rows[r]: all += g[1].size() * wide + gap
		var x := (width - all) * .5
		for g: Array in rows[r]:
			out.heads.push_back([g[0], x, r, g[1].size() * wide])
			for k: int in g[1]:
				out.kinds.push_back(k); out.at.push_back(Vector2(x, r)); x += wide
			x += gap
	return out
