extends Node3D
## The winged hero, seen from behind: the flyer of his people if there is a model of it, else he himself with great wings.
const CODE := """
shader_type spatial;
render_mode cull_disabled;
uniform float beat; uniform float fold; uniform vec3 light : source_color; uniform vec3 dark : source_color; uniform vec3 shine : source_color; uniform bool skin;
varying float out_;
void vertex() { // COLOR.r: how far out, COLOR.g: along the feather
	out_ = COLOR.r; float s = sign(VERTEX.x); float a = beat * (0.35 + 0.65 * out_) + (fold * -0.5); float x = abs(VERTEX.x);
	VERTEX.xy = vec2(s * (x * cos(a) - VERTEX.y * sin(a)), x * sin(a) + VERTEX.y * cos(a)); VERTEX.z -= fold * out_ * 1.5; VERTEX.x *= 1.0 - fold * 0.45;
}
void fragment() {
	float k = COLOR.g; vec3 c = mix(light, dark, smoothstep(0.25, 1.0, k + 0.15 * sin(k * 30.0) * (skin ? 0.0 : 1.0)));
	if (skin) c = mix(dark, light, pow(abs(fract(UV.x * 5.0) - 0.5) * 2.0, 6.0));
	ALBEDO = c * (0.65 + 0.35 * abs(UV.y * 2.0 - 1.0)); ROUGHNESS = 0.75; BACKLIGHT = c * 0.5; EMISSION = shine * pow(1.0 - abs(UV.y * 2.0 - 1.0), 8.0) * 0.35;
}
"""
const LOOK := {"human": [Color(.95, .93, .86), Color(.72, .56, .28), Color(1, .85, .5)], "elf": [Color(.42, .27, .12), Color(.12, .07, .03), Color(.5, .8, .2)], "necropolis": [Color(.30, .03, .05), Color(.045, .015, .03), Color(.6, .05, .1)]}
const KING_GROWS := 1.35 # the vampire king in a dash, as in crowd.rs
const DASH_FAST := 2.6 # the clip of the dash, played this much faster: a storm of blows
var _grow := 1.
var on := false
var dash := 0.
var fx: Effects
var body := MultiMeshInstance3D.new()
var wings := MeshInstance3D.new()
var own := false # a model of the flyer exists
var _clips := []
var _lib: UnitLibrary
var _t := 0.
var _beat := 0.
var _bank := 0.
var _tilt := 0.
var _far := 0.
var _room := 1. # share of the way back that the eyes have before something solid
var _race := "human"


func setup(lib: UnitLibrary, race: String, effects: Effects) -> void:
	_lib = lib; _race = race; fx = effects; var id := lib.letter + "-U14"; own = lib.meta.units.has(id)
	if not own: id = lib.letter + "-U12"
	var states: Array = lib.meta.units[id].get("states", UnitLibrary.STATES.get(id, []))
	for i in 3: _clips.append(lib.meta.clips[states[i] if own else states[0]])
	var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_custom_data = true; m.mesh = lib.mesh(id, 0); m.instance_count = 1; body.multimesh = m; body.material_override = lib.material
	body.custom_aabb = AABB(Vector3.ONE * -8, Vector3.ONE * 16); add_child(body); add_child(wings); visible = false
	wings.visible = not own
	if own: return
	var mat := ShaderMaterial.new(); mat.shader = Shader.new(); mat.shader.code = CODE; mat.set_shader_parameter("light", LOOK[race][0]); mat.set_shader_parameter("dark", LOOK[race][1]); mat.set_shader_parameter("shine", LOOK[race][2]); mat.set_shader_parameter("skin", race == "necropolis")
	wings.mesh = _bat() if race == "necropolis" else _feathers(); wings.material_override = mat


## Three layers of feathers on an arm that bends twice.
func _feathers() -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var arm := Curve3D.new()
	for p: Vector3 in [Vector3(.12, 0, 0), Vector3(1.1, .55, .12), Vector3(2.2, .50, .02), Vector3(3.5, .05, -.35)]: arm.add_point(p, Vector3(-.4, -.02, 0), Vector3(.4, .02, 0))
	for s: float in [-1., 1.]:
		for layer in 3:
			var n: int = [22, 18, 14][layer]
			for i in n:
				var u := (i + .5) / n; var p := arm.sample_baked(u * arm.get_baked_length()) + Vector3(0, -.015 * layer - .03, 0); var l: float = lerpf(.75, 1.75, u * u * (1.2 - .2 * u)) * [1., .62, .34][layer]
				var turn := lerpf(.05, 1.15, u * u); var d := Vector3(sin(turn), -.10, -cos(turn)) * l; var w := Vector3(cos(turn), 0, sin(turn)) * (.13 if layer == 0 else .15)
				for k in 5: # a tongue that narrows to a round end
					var a := k / 5.; var b := (k + 1) / 5.; var wa := sqrt(1. - pow(a, 4.)); var wb := sqrt(maxf(0., 1. - pow(b, 4.))); var bend := func(v: float) -> Vector3: return Vector3(0, -.10 * v * v * l, 0)
					for q: Array in [[a, -wa], [a, wa], [b, wb], [a, -wa], [b, wb], [b, -wb]]:
						var v: Vector3 = p + d * q[0] + w * q[1] + bend.call(q[0]); st.set_color(Color(u, q[0] * [1., .8, .5][layer], 0)); st.set_uv(Vector2(q[0], q[1] * .5 + .5)); st.add_vertex(Vector3(v.x * s, v.y, v.z))
	st.generate_normals(); return st.commit()


func _bat() -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var wrist := Vector3(1.5, .75, .25)
	var ends := [Vector3(3.9, .1, -.5), Vector3(3.3, -.1, -1.7), Vector3(2.2, -.2, -2.2), Vector3(1.1, -.25, -2.0), Vector3(.12, -.2, -1.1)]
	for s: float in [-1., 1.]:
		var tri := func(a: Vector3, b: Vector3, c: Vector3, ua: Vector2, ub: Vector2, uc: Vector2) -> void:
			for q: Array in [[a, ua], [b, ub], [c, uc]]: st.set_color(Color(clampf(q[0].x / 3.9, 0, 1), .5, 0)); st.set_uv(q[1]); st.add_vertex(Vector3(q[0].x * s, q[0].y, q[0].z))
		for i in 4: # skin hangs in arcs between the fingers
			var before := Vector3(ends[i]); var tip := wrist
			for k in range(1, 9):
				var u := k / 8.; var e: Vector3 = ends[i].lerp(ends[i + 1], u); e = e.lerp(wrist, .24 * sin(u * PI)); tri.call(tip, before, e, Vector2((i + .1) / 5., .5), Vector2((i + (k - 1) / 8.) / 5., 0), Vector2((i + u) / 5., 1)); before = e
		tri.call(Vector3(.1, .1, .05), wrist, ends[4], Vector2(.1, .5), Vector2(.1, .5), Vector2(.1, .5))
		var bones := [[Vector3(.08, .1, .05), wrist, .07]]
		for i in 4: bones.append([wrist, ends[i], .035])
		for b: Array in bones:
			var side: Vector3 = (b[1] - b[0]).cross(Vector3.UP).normalized() * b[2]; var up: Vector3 = Vector3.UP * b[2]
			for w: Array in [[side, up], [up, -side], [-side, -up], [-up, side]]: tri.call(b[0] + w[0], b[0] + w[1], b[1], Vector2(0, 0), Vector2(0, 1), Vector2(0, .5))
	st.generate_normals(); return st.commit()


## After the player has moved his eyes: they follow the winged body from behind.
func ride(p: Node3D, dt: float) -> void:
	_far = move_toward(_far, 1. if on else 0., dt * (7.5 if on else 14.)); visible = on or _far > .3
	if _far <= 0.: return
	p.hands.visible = false; var s: Dictionary = p.state; var at: Vector3 = s.pos; var v: Vector2 = s.vel; var speed := v.length(); _t += dt
	var ahead := Vector3(sin(p.yaw), 0, cos(p.yaw)); var go := Vector3(v.x, 0, v.y); var soft := 1 - exp(-6 * dt)
	_tilt = lerpf(_tilt, 1.15 + p.pitch * -.6 if dash > 0 else clampf(go.dot(ahead) * .045, -.25, .85), soft); _bank = lerpf(_bank, clampf(go.dot(Vector3(ahead.z, 0, -ahead.x)) * .05, -.5, .5), soft)
	_beat += dt * (3.2 if dash > 0 else 5.5 + (2.5 if speed < 3 else 0.))
	position = at + Vector3(0, sin(_t * 2.1) * .12, 0); basis = Basis(Vector3.UP, p.yaw) * Basis(Vector3.RIGHT, _tilt * (.2 if own else 1.)) * Basis(Vector3.FORWARD, _bank)
	var c: Dictionary = _clips[2 if dash > 0 else 1 if speed > 3 else 0]; var frame := 12. + fmod(_t * UnitLibrary.FPS * DASH_FAST, 10.) if own and dash > 0 else fmod(_t * UnitLibrary.FPS, c.frames); var big: float = (1. if own else 1.5) * _grow
	_grow = move_toward(_grow, KING_GROWS if dash > 0 and _race == "necropolis" else 1., dt * 3.)
	body.multimesh.set_instance_transform(0, Transform3D(Basis.from_scale(Vector3.ONE * big), Vector3(0, -1.2 if _tilt > .3 and not own else 0., 0) * absf(sin(_tilt)))); body.multimesh.set_instance_custom_data(0, Color(c.start + floorf(frame), 0, 0, 0))
	if not own:
		wings.position = Vector3(0, 2.0 - 1.2 * absf(sin(_tilt)), -.28); var m: ShaderMaterial = wings.material_override; m.set_shader_parameter("beat", .12 if dash > 0 else sin(_beat) * .55 + .18); m.set_shader_parameter("fold", 1. if dash > 0 else 0.)
	var look := Vector3(sin(p.yaw) * cos(p.pitch), sin(p.pitch), cos(p.yaw) * cos(p.pitch)); var mid := at + Vector3(0, 2.4, 0); var want := mid - look * 7.2 * _far + Vector3(0, .9 * _far, 0)
	var hit: float = p.sim.camera_room(mid, want) # never inside rock or walls: in at once, out again slowly
	_room = hit if hit < _room else lerpf(_room, hit, 1. - exp(-5. * dt)); want = mid.lerp(want, _room)
	if on and _room * 7.2 * _far < 1.5 and _far >= 1.: visible = false # so close that the eyes are in his body
	p.cam.position = p.cam.position.lerp(want, _far) if not on else want if _far >= 1 else p.cam.position.lerp(want, _far)
	if dash > 0: p.cam.fov = lerpf(p.cam.fov, p.fov * 1.22, 1 - exp(-10 * dt))
	if dash > 0 or randf() < .12:
		var hue: Color = [Color(1, .85, .5), Color(.6, 1, .35), Color(.8, .1, .2)][["human", "elf", "necropolis"].find(_race)]; var tail := at + Vector3(0, 1.6, 0) + fx._any(1.6)
		if dash > 0: fx.specks.add(fx.Specks.WISP, tail + fx._any(.8), go * .15, hue, .4, .3, .8, 1., 0., .45) # faint: the eyes fly through it
		fx.specks.add(fx.Specks.LEAF if _race != "necropolis" else fx.Specks.WISP, tail, go * .3, LOOK[_race][0], 1.4, .10, .10, 1.4, -1.2, .1)
