class_name Hands extends Node3D
## First-person arms and weapons, moved by code. Child of the camera.
# Poses of the right hand: position, then rotation in degrees (weapon points along +Y of the hand).
const POSES := {
	"idle": [Vector3(.27, -.27, -.52), Vector3(-34, 14, 12)],
	"wind0": [Vector3(.50, -.10, -.46), Vector3(18, -10, -48)], "hit0": [Vector3(-.12, -.20, -.80), Vector3(-82, 30, 62)], "end0": [Vector3(-.44, -.44, -.58), Vector3(-70, 60, 96)],
	"wind1": [Vector3(-.22, -.12, -.50), Vector3(4, 30, 62)], "hit1": [Vector3(.18, -.20, -.82), Vector3(-84, -20, -50)], "end1": [Vector3(.60, -.40, -.52), Vector3(-66, -50, -88)],
	"wind2": [Vector3(.24, .20, -.42), Vector3(38, 0, 6)], "hit2": [Vector3(.10, -.12, -.86), Vector3(-78, 4, 8)], "end2": [Vector3(.04, -.55, -.66), Vector3(-122, 6, 10)],
	"wind3": [Vector3(.36, -.24, -.30), Vector3(-78, 8, 0)], "hit3": [Vector3(.08, -.18, -1.10), Vector3(-90, 4, 0)], "end3": [Vector3(.16, -.26, -.86), Vector3(-84, 6, 0)],
	"wind4": [Vector3(.30, .10, -.66), Vector3(38, 0, -10)], "hit4": [Vector3(.06, -.34, -.78), Vector3(-112, 2, 4)], "end4": [Vector3(.06, -.42, -.74), Vector3(-116, 2, 4)],
	"palm": [Vector3(.24, -.20, -.52), Vector3(24, 62, 4)], "wind5": [Vector3(.30, -.13, -.50), Vector3(58, 34, -8)], "hit5": [Vector3(.10, -.10, -.80), Vector3(52, -62, 10)], "end5": [Vector3(.12, -.22, -.78), Vector3(24, -50, 24)],
	"block": [Vector3(.10, -.20, -.52), Vector3(-6, 10, 66)], "run": [Vector3(.33, -.36, -.46), Vector3(-16, 24, -16)],
	"fist": [Vector3(.21, -.25, -.46), Vector3(-8, 8, 24)], "wind6": [Vector3(.27, -.20, -.34), Vector3(-4, 4, 34)], "hit6": [Vector3(.05, -.13, -.86), Vector3(-6, 6, 62)], "end6": [Vector3(.14, -.20, -.62), Vector3(-8, 6, 40)], "guard": [Vector3(.13, -.12, -.44), Vector3(8, 6, 10)],
	"spear": [Vector3(.36, -.30, -.42), Vector3(-76, 6, 0)], "spear_run": [Vector3(.42, -.42, -.40), Vector3(-40, 10, -8)],
}
const SHIELD := {"idle": [Vector3(-.50, -.52, -.62), Vector3(-6, 24, 6)], "block": [Vector3(-.13, -.22, -.60), Vector3(0, 4, 0)], "run": [Vector3(-.60, -.62, -.52), Vector3(10, 36, 14)]}
# The pikeman's shield is as tall as a man: low at the side on the march, up only to block.
const TALL := {"idle": [Vector3(-.82, -1.14, -.66), Vector3(-4, 50, 10)], "block": [Vector3(-.30, -.74, -.68), Vector3(0, 10, 0)], "run": [Vector3(-.90, -1.22, -.56), Vector3(12, 60, 18)]}
const GEAR := {17: ["W15", "W16"], 0: ["W01", ""], 1: ["W02", "W06"], 2: ["W03", ""], 3: ["W04", ""], 4: ["W05", "W07"], 5: ["W08", ""], 6: ["W09", ""], 7: ["W10", ""], 8: ["W11", ""], 9: ["W12", ""], 18: ["W17", ""], 11: ["W18", ""], 21: ["W03", ""], 31: ["W14", ""], 41: ["", ""], 13: ["W05", ""], 14: ["", ""], 24: ["W13", ""]} # the hero: 11 sword, 21 bow, 31 hammer, 41 fireball
const OLD := ["W13", "W14", "X-W01"] # the hoe, the hammers and the arrow are painted from the old picture, all other weapons from that of the kit
const STAND_IN := {"W04": "W03", "W08": "W05", "W09": "W14", "W10": "W05", "W11": "", "W12": "", "W17": "W12", "W18": "W05"} # while a weapon has no model of its own
## Squeezed into the front of the depth range, so that soldiers never cut through the weapon.
## The atlas tile says what a surface is made of; grain and small bumps are added by position. COLOR.r: shade, COLOR.g: worn edges (assets_src/units/first_person.py).
const SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D beasts : source_color, filter_linear_mipmap_anisotropic; // see soldier.gdshader
uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform vec3 team : source_color;
uniform float gore = 0.0; // blood on the steel
uniform vec4 ember = vec4(0.0); // the Ember of a gate in the weapon: colour and strength
instance uniform float blade = 0.0; // 1: this is a weapon, not an arm
uniform vec4 fire = vec4(0.0); // fire in this hand: place and strength
uniform vec3 fire_light : source_color = vec3(1.0, 0.4, 0.1);
varying vec3 at;
varying vec3 facing;
varying vec3 side;
void vertex() {
	at = VERTEX; side = abs(NORMAL); facing = NORMAL;
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0); POSITION.z = mix(POSITION.w, POSITION.z, 0.25);
}
float noise(vec3 s) { vec3 w = side * side; return dot(vec3(texture(grain, at.zy * s.zy).r, texture(grain, at.xz * s.xz).r, texture(grain, at.xy * s.xy).r), w / (w.x + w.y + w.z)); }
void fragment() {
	vec4 t = UV.y > 1.0 ? textureLod(beasts, vec2(UV.x, (UV.y - 1.0) / 2.0), 0.0) : texture(atlas, UV);
	vec2 p = UV * 8.0 - 4.0; // tiles of 256 pixels in the lower right quarter
	int id = p.y < 0.0 ? 4 : p.x < 0.0 ? 16 : int(p.y) * 4 + int(p.x);
	bool metal = id == 0 || id == 1 || id == 7 || id == 11;
	// scale of the grain, its strength in colour, height of the bumps, roughness, worn edge
	vec3 scale = vec3(9.0); float tint = 0.25; float bump = 0.0005; float rough = 0.80; float worn = 0.35;
	if (metal) { scale = vec3(14.0, 1.6, 14.0); tint = 0.22; bump = 0.00010; rough = 0.46; worn = 0.55; }
	else if (id == 2) { scale = vec3(11.0); tint = 0.38; bump = 0.0009; rough = 0.72; worn = 0.55; }
	else if (id == 3 || id == 9) { scale = vec3(16.0, 1.1, 16.0); tint = 0.60; bump = 0.0009; rough = 0.82; worn = 0.45; }
	else if (id == 16) { scale = vec3(13.0); tint = 0.10; bump = 0.00035; rough = 0.62; worn = 0.0; }
	else if (id == 8) { scale = vec3(7.0, 3.0, 7.0); tint = 0.40; bump = 0.0007; rough = 0.75; worn = 0.25; }
	float n = noise(scale);
	float big = noise(vec3(1.7));
	float k = max(UV2.x, (1.0 - t.a) / 0.8);
	vec3 c = mix(t.rgb, team * (0.4 + 1.3 * dot(t.rgb, vec3(0.33))), k);
	c *= (1.0 + tint * (n - 0.5) * 2.0) * (0.86 + 0.28 * big);
	c = mix(c, c * 1.5 + 0.03, clamp(COLOR.g * (0.6 + 0.8 * n), 0.0, 1.0) * worn);
	if (id == 16) c = mix(c, c * vec3(1.10, 0.86, 0.80), smoothstep(0.35, 0.75, big) * 0.6);
	float shade = mix(0.28, 1.0, smoothstep(0.05, 0.95, COLOR.r));
	c *= mix(vec3(shade), vec3(1.0), 0.25 * vec3(1.0, 0.8, 0.7));
	// Bumps from the change of the grain between neighbouring pixels.
	vec3 dx = dFdx(VERTEX); vec3 dy = dFdy(VERTEX);
	vec3 r1 = cross(dy, NORMAL); vec3 r2 = cross(NORMAL, dx); float det = dot(dx, r1);
	vec3 slope = sign(det) * (dFdx(n) * r1 + dFdy(n) * r2) * bump;
	NORMAL = normalize(abs(det) * NORMAL - slope);
	if (metal && gore > 0.0) c = mix(c, vec3(0.16, 0.004, 0.005), smoothstep(1.0 - gore * 0.46, 1.10 - gore * 0.46, noise(vec3(5.0)) * 0.7 + n * 0.3) * 0.92);
	ALBEDO = c; AO = shade; AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = clamp(rough + 0.25 * (n - 0.5) - 0.10 * COLOR.g * float(metal), 0.2, 1.0);
	METALLIC = metal ? 0.30 : 0.0; SPECULAR = metal ? 0.5 : 0.3;
	EMISSION = t.rgb * UV2.y * 0.45;
	if (ember.a * blade > 0.0) {
		float run = noise(vec3(4.0, 4.0 + 0.3 * sin(TIME * 0.5), 4.0));
		float vein = 1.0 - smoothstep(0.0, 0.07, abs(run - 0.5 - 0.05 * sin(TIME * 1.3)));
		EMISSION += ember.rgb * ember.a * (0.13 + 0.04 * sin(TIME * 3.0) + 1.9 * vein + 0.4 * COLOR.g);
	}
	if (fire.w > 0.0) { // it lights the skin that looks at it, and shines through where the flesh is thin
		vec3 d = fire.xyz - at; float l = length(d);
		float lit = max(dot(normalize(facing), d / l), 0.0) + 0.10;
		EMISSION += (c + 0.05) * fire_light * fire.w * lit * 5.0 / (1.0 + l * l * 900.0);
	}
}
"""
var right := Node3D.new()
var left := Node3D.new()
var arrow: Node3D
var _string: Array[MeshInstance3D] = [] # two halves of the bowstring
var _tips: Array[Vector3] = []
var _arms: Array[Node3D] = []
var kind := 0
var charge := 0.0
var loaded := true # an arrow lies on the string
var _combo := 0
var _strike := -1.0 # time since release
var _freeze := 0.0
var _sway := Vector2.ZERO
var _bob := 0.0
var _kick := Vector3.ZERO
var _mats := {} # one material per race folder, one more for its units on the kit
var _kit := {} # race folder -> units of its meta.json
var race := "human"
var item := 0 # what the hero holds
var dashing := false # in a dash through the air he cuts and claws as fast as he can
var _storm := 0.
var _lent := false # the left hand is out only for the dash
var _flame: Fireball
var _palm: MeshInstance3D # the hand that can open, and how far it is open
var _open := 0.0
const HOLD := [Vector3(.002, .002, -.008), Vector3(.052, .012, .022)] # where the fire is in the fist, and over the open palm

func _ready() -> void:
	add_child(right); add_child(left)
	var shader := Shader.new(); shader.code = SHADER
	var f := FastNoiseLite.new(); f.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; f.frequency = .03; f.fractal_octaves = 4
	var grain := NoiseTexture2D.new(); grain.width = 256; grain.height = 256; grain.seamless = true; grain.generate_mipmaps = true; grain.noise = f
	for r: Array in UnitLibrary.RACES.values():
		var m := ShaderMaterial.new(); m.shader = shader; m.set_shader_parameter("grain", grain)
		m.set_shader_parameter("atlas", load("res://assets/%s/units/atlas.png" % r[0])); m.set_shader_parameter("beasts", load("res://assets/%s/units/beasts.png" % r[0])); m.set_shader_parameter("team", Color(.064, .116, .250))
		_mats[r[0]] = m
		var dir := "res://assets/%s/units/" % r[0]
		if ResourceLoader.exists(dir + "kit.png"):
			var own: ShaderMaterial = m.duplicate(); own.set_shader_parameter("beasts", load(dir + "kit.png")); _mats[r[0] + "/kit"] = own
			_kit[r[0]] = JSON.parse_string(FileAccess.get_file_as_string(dir + "meta.json")).units

func equip(k: int) -> void:
	var own: Array = GEAR.get(k, []) if k == 18 else []
	if k == 18: k = 9 # the summoner has the hands and movements of the frost mage
	kind = k; charge = 0.0; _strike = -1.0; _arms.clear()
	for n in right.get_children() + left.get_children(): n.queue_free()
	arrow = null; _string.clear(); _tips.clear()
	var gear: Array = GEAR[k + item * 10 if k == 11 else 14 + item * 10 if k in Player.FOLK else UnitData.LIKE[k]].duplicate()
	if own: gear = own.duplicate()
	if gear[0] == "W14" and race == "human": gear[0] = "W09" # the king swings the great hammer of the paladins, not a mallet
	_spear = k in [1, 17] or k == 13 and race == "elf"; if _spear and k == 13: gear[0] = "W02"
	_fists = k in Player.FOLK and item == 0
	if STAND_IN.has(gear[0]) and not _exists(gear[0]): gear[0] = "" if k != 11 and _exists(UnitGroups.id(k) + "-arms") else STAND_IN[gear[0]] # tree folk and ghosts fight with bare hands
	_level = gear[0] == "W04"; var bow := _is_bow()
	# Models look along +Z, the camera along -Z.
	var r := Node3D.new(); r.rotation.y = PI; right.add_child(r)
	var l := Node3D.new(); l.rotation.y = PI; left.add_child(l)
	var arms: Node3D = _model(UnitGroups.id(k) + "-arms" if k != 13 and _exists(UnitGroups.id(k) + "-arms") else UnitData.ARMS[k] + "-arms")
	for part in ["hand_r", "arm_r", "hand_l", "arm_l"]:
		var n: Node3D = arms.find_child(part, true, false)
		n.get_parent().remove_child(n); n.owner = null; (r if part.ends_with("r") else l).add_child(n)
		if part.begins_with("arm"): _arms.append(n)
	arms.queue_free()
	_flame = null; _palm = null; _open = 0.0
	if gear[0] == "" and k in [8, 11]:
		_flame = Fireball.new(.05, false, true); _flame.race = race; r.add_child(_flame)
		var id := "U%02d-palm" % (k + 1)
		if _exists(id):
			r.get_node("hand_r").free(); var hand := _model(id); r.add_child(hand)
			_palm = hand.find_children("*", "MeshInstance3D", true, false)[0]
			_palm.material_override = _palm.material_override.duplicate(); _palm.material_override.set_shader_parameter("fire_light", Fireball.HUES[race][3])
	var weapon: Node3D = _model(gear[0]) if gear[0] else Node3D.new(); (l if bow else r).add_child(weapon)
	if bow:
		var cord := CylinderMesh.new(); cord.top_radius = .0016; cord.bottom_radius = .0016; cord.height = 1.0; cord.radial_segments = 6; cord.rings = 0
		var pale := StandardMaterial3D.new(); pale.albedo_color = Color(.80, .74, .60); pale.roughness = .9
		for n in ["string_top", "string_bottom"]:
			var tip: Node3D = weapon.find_child(n, true, false); _tips.append(tip.position * Vector3(-1, 1, -1))
			var c := MeshInstance3D.new(); c.mesh = cord; c.material_override = pale; c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			left.add_child(c); _string.append(c)
	if gear[1] != "":
		var s := _model(gear[1]); s.position = Vector3(0, .04, .09); l.add_child(s)
	if bow: arrow = _model("X-W01"); left.add_child(arrow)
	left.visible = bow or gear[1] != "" or _fists

var _spear := false
var _fists := false
var _level := false # a crossbow, held level
func _exists(id: String) -> bool: return ResourceLoader.exists(Assets.arms("%s-%s" % [UnitLibrary.RACES[race][1], id]))
func _is_bow() -> bool: return kind == 2 or kind == 3 and not _level or kind == 11 and item == 1

## Which pair of movements the weapon in hand uses.
func _move(n: int) -> int: return 3 if _spear else 6 + n % 2 if _fists else 2 if kind in Player.FOLK else 5 if _flame else 2 if kind == 6 else 5 if kind in [8, 9] else n if kind != 11 or item == 0 else item + 2

func _model(id: String) -> Node3D:
	var r: Array = UnitLibrary.RACES[race]; var path := Assets.arms("%s-%s" % [r[1], id]) if not id.begins_with("X-") else ""
	if not ResourceLoader.exists(path): r = UnitLibrary.RACES.human; path = Assets.arms(id if id.begins_with("X-") else "H-" + id)
	var n: Node3D = (load(path) as PackedScene).instantiate()
	var of := "%s-%s" % [r[1], id.trim_suffix("-arms").trim_suffix("-palm")]
	var mat: ShaderMaterial = _mats[r[0] + "/kit" if id.begins_with("W") and id not in OLD or _kit.get(r[0], {}).get(of, {}).get("kit", false) else r[0]]
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.set_instance_shader_parameter("blade", 0.0 if id.ends_with("-arms") or id.ends_with("-palm") else 1.0)
		mi.material_override = mat; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

func release(third := false) -> void:
	_strike = 0.0; _combo = _move((_combo + 1) % 4)
	if third and _combo < 2: _combo = 2 # the third blow of a chain comes from above

func hit(time := .06) -> void: _freeze = time
## Which way the sword sweeps: 1 to the left, -1 to the right, 0 down or ahead.
func swing_side() -> float: return [1.0, -1.0][_combo] if _combo < 2 else 0.0
func kick(v: Vector3) -> void: _kick += v
func look(d: Vector2) -> void: _sway = (_sway + d * .0006).limit_length(.06)

func update(dt: float, speed: float, running: bool, blocking: bool) -> void:
	if _freeze > 0.0: _freeze -= dt; return
	_sway = _sway.lerp(Vector2.ZERO, 1 - exp(-9 * dt)); _kick = _kick.lerp(Vector3.ZERO, 1 - exp(-10 * dt))
	_bob += dt * speed * 1.75
	var bob := Vector3(sin(_bob) * .012, -absf(cos(_bob)) * .016, 0) * minf(speed / 3.0, 1.6) + Vector3(0, sin(Time.get_ticks_msec() * .0016) * .004, 0)
	position = bob + Vector3(-_sway.x, _sway.y, 0) + _kick
	var rest: Array = POSES[("spear_run" if running else "spear") if _spear else "fist" if _fists and not running else "run" if running else "palm" if _flame else "idle"]
	if _flame: _burn(dt)
	if _lent and not dashing: left.visible = false; _lent = false
	if dashing and not _is_bow(): _slash(dt)
	elif _level:
		if _strike >= 0.0: _strike += dt; _strike = -1.0 if _strike > .3 else _strike
		_go(right, [Vector3(.02, -.17, -.42), Vector3.ZERO] if charge > 0.0 else [Vector3(.20, -.30, -.40), Vector3(-24 if running else -4, 16, 0)] if loaded else [Vector3(.16, -.46, -.36), Vector3(-38, 10, 14)], 14.0, dt)
	elif _is_bow(): _bow(dt, running)
	elif _fists: _box(dt, rest, blocking)
	else:
		var goal := rest; var rate := 12.0; var c := str(_move((_combo + 1) % 4))
		if _strike >= 0.0:
			_strike += dt; c = str(_combo)
			var fast := 1.5 if c == "4" else 1.0
			if _strike < .15: goal = POSES["hit" + c]; rate = 26.0 * fast
			elif _strike < .30 / fast: goal = POSES["end" + c]; rate = 20.0
			elif _strike > .55 / fast: _strike = -1.0
		elif charge > 0.0:
			goal = POSES["wind" + c]; rate = 16.0
			if kind == 6: goal = [goal[0] + Vector3(.14, -.30, -.12), goal[1]] # the great forearms of the bear and the abomination must not fill the view
		elif blocking and not left.visible: goal = POSES.block; rate = 18.0
		_go(right, goal, rate, dt)
		if charge > .95 and _strike < 0: right.position += Vector3(randf() - .5, randf() - .5, 0) * .004
	if left.visible and not _is_bow() and not _fists and not (dashing and race == "necropolis"): _go(left, (TALL if kind == 17 else SHIELD)["block" if blocking else "run" if running else "idle"], 16.0, dt)
	# The forearm always comes from the shoulder, however the wrist turns.
	for i in _arms.size():
		var arm := _arms[i]; var side := 1.0 if i == 0 else -1.0
		var z := (Vector3(.30 * side, -.52, .12) - global_transform.affine_inverse() * arm.global_position).normalized()
		var x := Vector3.UP.cross(z).normalized()
		arm.global_basis = global_basis * Basis(x, z.cross(x), z)

## The storm of a dash: blows from alternate sides, five a second; bare hands claw with both.
func _slash(dt: float) -> void:
	_storm += dt * 9.; var n := int(_storm) % 2; var f := fmod(_storm, 1.)
	var pose: Array = POSES[("wind" if f < .3 else "hit" if f < .65 else "end") + str(n)]
	_go(right, pose, 38.0, dt)
	if race != "necropolis" and not _fists: return
	if not left.visible and left.get_child_count() > 0: left.visible = true; _lent = true
	var m: Array = POSES[("wind" if f > .5 else "hit" if f > .2 else "end") + str(1 - n)]
	_go(left, [m[0] * Vector3(-1, 1, 1), m[1] * Vector3(1, -1, -1)], 38.0, dt)

## A small fire in the closed fist, seen between the fingers. It grows with the charge until the hand opens around it, and leaves with the throw.
func _burn(dt: float) -> void:
	var away := _strike >= 0.0
	_open = lerpf(_open, 1.0 if away and _strike < .32 else smoothstep(.45, .95, charge), 1 - exp((-22 if away else -9) * dt))
	var flicker := 1.0 + .12 * sin(Time.get_ticks_msec() * .021) + .08 * sin(Time.get_ticks_msec() * .047)
	_flame.visible = loaded and not away
	_flame.scale = Vector3.ONE * lerpf(.52 + .34 * charge, 1.05, _open); _flame.tongue(_open)
	_flame.position = HOLD[0].lerp(HOLD[1], _open); _flame.glow((.12 + .7 * charge) * flicker)
	if _palm:
		_palm.set_blend_shape_value(0, 1 - absf(_open * 2 - 1)); _palm.set_blend_shape_value(1, maxf(_open * 2 - 1, 0))
		_palm.material_override.set_shader_parameter("fire", Vector4(_flame.position.x, _flame.position.y, _flame.position.z, (.55 + 1.1 * charge) * flicker if _flame.visible else 0.0))

## The Ember of a gate: veins of light in the weapon, and a glow about it.
var _glow: OmniLight3D
var _ember := -1.0
func ember(c: Color, k: float) -> void:
	if k == 0.0 and _ember == 0.0: return
	_ember = k
	if not _glow: _glow = OmniLight3D.new(); _glow.omni_range = 7.0; _glow.position = Vector3(.2, .1, -.9); add_child(_glow)
	_glow.visible = k > 0.0; _glow.light_color = c; _glow.light_energy = .5 * k * (1.0 + .1 * sin(Time.get_ticks_msec() * .006))
	for m: ShaderMaterial in _mats.values(): m.set_shader_parameter("ember", Color(c, k))
	if _palm: _palm.material_override.set_shader_parameter("ember", Color(c, k))

## Bare hands: a blow with the right one, then with the left.
func _box(dt: float, rest: Array, guard: bool) -> void:
	if _strike >= 0.0: _strike += dt; _strike = -1.0 if _strike > .34 else _strike
	var next := _combo if _strike >= 0.0 else _move((_combo + 1) % 4)
	for i in 2:
		var pose := rest; var rate := 13.0
		if _strike >= 0.0 and next == 6 + i: pose = POSES["hit6" if _strike < .13 else "end6"]; rate = 30.0 if _strike < .13 else 16.0
		elif _strike < 0.0 and charge > 0.0 and next == 6 + i: pose = POSES.wind6; rate = 18.0
		elif guard or charge > 0.0 or _strike >= 0.0: pose = POSES.guard
		_go(left if i else right, [pose[0] * Vector3(-1, 1, 1), pose[1] * Vector3(1, -1, -1)] if i else pose, rate, dt)

func _bow(dt: float, running: bool) -> void:
	if _strike >= 0.0:
		_strike += dt
		if _strike > .35: _strike = -1.0
	var up := charge > 0.0 or _strike >= 0.0
	_go(left, [Vector3(-.10, -.13, -.76), Vector3(0, 0, -14)] if up else [Vector3(-.36, -.42, -.58), Vector3(-20, 20, -50 if running else -34)], 14.0, dt)
	# The string is drawn back to the hand, and snaps to its rest when released.
	var rest := (_tips[0] + _tips[1]) / 2; var nock := rest + Vector3(.012, .015 - rest.y, charge * .27)
	for i in 2:
		var d := nock - _tips[i]; var y := d.normalized(); var x := y.cross(Vector3.BACK).normalized()
		_string[i].transform = Transform3D(Basis(x, d, x.cross(y)), (nock + _tips[i]) / 2)
	arrow.visible = _strike < 0.0 and loaded
	arrow.transform = Transform3D(Basis.from_euler(Vector3(-PI / 2, 0, 0)), nock - Vector3(0, 0, .42))
	_go(right, [left.transform * (nock + Vector3(.015, -.01, .035)), Vector3(0, 0, -14)] if up else [Vector3(.42, -.52, -.5), Vector3.ZERO], 30.0 if up else 12.0, dt)

func _go(n: Node3D, pose: Array, rate: float, dt: float) -> void:
	var k := 1 - exp(-rate * dt); var d: Vector3 = pose[1]
	n.position = n.position.lerp(pose[0], k)
	n.quaternion = n.quaternion.slerp(Quaternion.from_euler(Vector3(deg_to_rad(d.x), deg_to_rad(d.y), deg_to_rad(d.z))), k)
