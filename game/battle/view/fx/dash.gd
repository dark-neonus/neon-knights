extends Node3D
## How a dash looks: every flyer leaves wind and a trail; the three kings cut the air before them, and the vampire king shows his other face.
const Arcs := preload("res://battle/view/fx/dash_arcs.gd")
const BLADES := {"human": Color(1., .86, .55), "elf": Color(.55, 1., .6), "necropolis": Color(.85, .06, .05)}
const TRAIL := {"human": Color(1, .85, .5), "elf": Color(.6, 1, .35), "necropolis": Color(.55, .04, .1)}
const CUTS := 26. # a second
const FAR := 120.
var fx: Effects
var arcs := Arcs.new() # in the world
var own := Arcs.new(true) # before the eyes of a flyer who sees through his own
var _due := {} # who: share of the next cut
var _maws: Array[Node3D] = []
var _maw := 0
var _cuts := 0.

func _init() -> void:
	add_child(arcs)
	for i in 2: var m := _face(); m.visible = false; add_child(m); _maws.append(m)

## Once a frame before the dashers are told.
func begin() -> void:
	_maw = 0
	for m in _maws: m.visible = false

## One flyer in a dash: where he is, where he goes, whether he is a king, how large he is drawn.
func flyer(who: int, at: Vector3, way: Vector3, people: String, king: bool, dt: float, eye: Vector3) -> void:
	if at.distance_to(eye) > FAR: return
	var side := way.cross(Vector3.UP).normalized() if absf(way.y) < .98 else Vector3.RIGHT; var up := side.cross(way); var face := Basis(-side, up, way)
	var mid := at + Vector3(0, 1.5, 0); var S := fx.Specks; var hue: Color = TRAIL[people]
	for i in 2: # wind past him, and what he leaves behind
		var off := side * randf_range(-1.8, 1.8) + up * randf_range(-1.4, 1.6)
		arcs.add(Arcs.WIND, Transform3D(face, mid + off), Color(.75, .8, .9), .22, -2.5)
	var mine := who < 0 # the eyes ride behind him and would fly into anything left in the air
	if not mine: fx.specks.add(S.WISP, mid - way * .8 + fx._any(.5), way * 2., hue, .4, .5, 1.0, 2., 0., .3)
	if not king:
		if randf() < dt * 20.: fx.specks.add(S.SMOKE, mid - way, -way * 4., Color(.6, .6, .62), .5, .5, 1.6, 2., 0., .22)
		return
	var due: float = _due.get(who, 1.) + dt * CUTS
	while due >= 1.:
		due -= 1.
		var roll := Basis(way, randf_range(-1.4, 1.4) + (PI if randf() < .5 else 0.)); var size := randf_range(1.5, 2.3)
		var t := Transform3D(roll * face * Basis.from_scale(Vector3.ONE * size), mid + way * randf_range(1.3, 2.4) + fx._any(.5))
		arcs.add(Arcs.CLAW if people == "necropolis" else Arcs.BLADE, t, BLADES[people] * (.6 if people == "necropolis" else .45), .16, .25)
		if randf() < .3: fx.specks.add(S.SPARK, t.origin, way * 9. + fx._any(5.), BLADES[people], .25, .02, .01, 2., -3., 2.5)
	_due[who] = due
	if people != "necropolis": return
	# Darkness round him, bats, burning eyes and open jaws.
	if not mine: fx.specks.add(S.SMOKE, mid + fx._any(.7) - way * .3, way * 6. + fx._any(1.5), Color(.012, .004, .008), .35, .9, 1.8, 3., 0., .65)
	for i in 2:
		var a := randf() * TAU; var r := randf_range(1.4, 2.8); var p := mid + (side * cos(a) + up * sin(a)) * r - way * randf()
		fx.specks.add(S.SHARD, p, way * 7. + fx._any(4.), Color(.02, .008, .012), .3, randf_range(.16, .3), .05, .5, 0., 0.)
	if _maw >= _maws.size(): return
	var m := _maws[_maw]; _maw += 1; m.visible = true
	var flat := Vector3(way.x, 0, way.z).normalized()
	if flat == Vector3.ZERO: flat = Vector3.BACK
	var head := at + Vector3(0, 2.45, 0) + flat * .55
	m.transform = Transform3D(Basis(Vector3.UP.cross(flat), Vector3.UP, flat), head)
	for x: float in [-.13, .13]:
		var e := head + Vector3.UP.cross(flat) * x + Vector3(0, .12, 0) + flat * .12
		fx.specks.add(S.GLOW, e, way * 26., Color(1, .03, .0), .05, .34, .2, .01, 0., 3.5)

## Through his own eyes: wind rushes past, and the blades cut the air before him.
func through_eyes(people: String, king: bool, dt: float) -> void:
	for i in 3: # lines that come at the eyes from the edge of the view
		var a := randf() * TAU; var r := randf_range(.55, 1.3)
		own.add(Arcs.WIND, Transform3D(Basis.from_scale(Vector3.ONE * .8), Vector3(cos(a) * r * 1.3, sin(a) * r, -2.2)), Color(.7, .75, .85), .2, 2.2)
	_cuts += dt * (22. if king else 10.)
	while _cuts >= 1.:
		_cuts -= 1.
		var roll := Basis(Vector3.BACK, randf_range(-1.3, 1.3) + (PI if randf() < .5 else 0.)); var t := Transform3D(roll * Basis(Vector3.UP, PI) * Basis.from_scale(Vector3.ONE * randf_range(.35, .6)), Vector3(randf_range(-.3, .3), randf_range(-.28, .08), -1.25))
		own.add(Arcs.CLAW if people == "necropolis" else Arcs.BLADE, t, BLADES[people] * (.8 if people == "necropolis" else .5), .15, .12)

## Open jaws with fangs, dark red inside.
func _face() -> Node3D:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tri := func(a: Vector3, b: Vector3, c: Vector3, col: Color) -> void:
		for v: Vector3 in [a, b, c]: st.set_color(col); st.add_vertex(v)
	var red := Color(.30, .008, .01); var lip := Color(.05, .01, .012); var bone := Color(.85, .80, .68)
	tri.call(Vector3(-.17, 0, .08), Vector3(.17, 0, .08), Vector3(0, -.30, .06), red)
	tri.call(Vector3(-.19, .02, .09), Vector3(0, -.33, .09), Vector3(-.13, -.16, .12), lip)
	tri.call(Vector3(.19, .02, .09), Vector3(0, -.33, .09), Vector3(.13, -.16, .12), lip)
	for s: float in [-1., 1.]:
		tri.call(Vector3(s * .12, .01, .12), Vector3(s * .06, .01, .12), Vector3(s * .085, -.15, .14), bone)
		tri.call(Vector3(s * .09, -.20, .12), Vector3(s * .04, -.24, .12), Vector3(s * .06, -.11, .14), bone)
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.vertex_color_use_as_albedo = true; m.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(m)
	var n := MeshInstance3D.new(); n.mesh = st.commit(); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return n
