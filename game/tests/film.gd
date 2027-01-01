extends "res://tests/bot.gd"
## The film camera: plays one shot described in a JSON file. Use scripts/film.sh, which records it. Fields, all but "options" may be left out:
##   options  battle options as after `-- bot` (map, mode, race, enemy_race, weather, hour, army, unit, seed, skip, point, heroes, day_cycle ...)
##   lead     seconds before the shot begins (not in the film), length  seconds of the shot
##   hud      true: interface shown ("marks": true for the signs over the enemies as well); hands  true: weapon in hand shown (only with "view": "eyes")
##   view     "eyes": through the player; "free": along "path"
##   act      "bot": plays by itself (runs to flags and fights); "still": only what "do" says; "charge": runs at the nearest enemy and strikes
##   anchor   what the numbers in "path" are measured from, fixed when the shot begins: "flag0".., "base0", "base1", "fight" (thickest fight), "player", "hero0", "hero1", "beast0", "beast1", "castle0", "cave0", or [x, z].
##            y counts from the ground under the anchor, or from the ground under the camera with "ground": true. "follow": true: the anchor is looked up in every picture. "turn": degrees the path is turned about the anchor.
##   path     [[second, eye x, y, z, look x, y, z, angle of view], ...], smooth between them; look counts from the anchor
##   do       [[second, name, ...], ...]: take n | press | release | cast skill(1..) | cast_at skill dx dz | horse | jump | dash bool | yaw degrees | turn degrees | pitch degrees | walk x y keys | put dx y dz (from the anchor) | aim (at the nearest enemy) |
##            aim_hero (keeps looking at the enemy's hero) | aim_off | spawn team kind count dx dz spread | clash flag share | on_wall dx dz | ignite dx dz patches | focus bool | hour h | slow factor | hit_wall piece damage | fell [ids] | say text team | call name [args] (any function of BattleSim)
##   gates    [{...}]: stone gates of the story, see film_gate.gd
##   lamps    [[x, y, z, to x, y, z, red, green, blue, strength (, anything: casts no shadow)], ...]: lamps of a photographer, from the anchor, turned like the path
##   stills   [second, ...]: pictures <out>.1.png ... (for posters and screenshots)
##   skills   true: the hero knows every skill; safe  true (default): the player cannot die
var shot := {}
var out := ""
var _time := 0.0
var _begun := false
var _done := {}
var _walk := Vector2.ZERO
var _keys := 0
var _once := 0
var _aim := ""
var _turn := 0.0
var _anchor := Vector3.ZERO
var _still := 0
var _blind := 0 # pictures drawn although the window was covered

func _init(file: String, to: String) -> void:
	super(1e9, to.get_base_dir()); out = to; Settings.quality = 2; Castles.detail = 6.0
	shot = JSON.parse_string(FileAccess.get_file_as_string(file))
	if shot.get("skills", false): Skills.path = "user://film_skills.cfg"; Skills.load(); Skills.ranks.fill(1)

func given() -> Dictionary:
	var o: Dictionary = shot.get("options", {})
	for k: String in o: if o[k] is float and o[k] == floorf(o[k]) and k != "hour" and k != "balance": o[k] = int(o[k])
	return o

func _find(b: Battle, name: Variant) -> Vector3:
	var s := b.sim; var at := Vector2.ZERO
	if name is Array: at = Vector2(name[0], name[1])
	else:
		var n := int(str(name).right(1)); var kind: String = str(name).rstrip("0123456789"); var v: Variant
		match kind:
			"flag": v = s.places().flags[n]
			"base": v = s.places().bases[n]
			"player": return b.player.state.pos
			"hero": var h := s.hero_at(n); return Vector3(h.x, h.y, h.z)
			"beast": return s.beast_at(n)
			"castle": v = s.castles()[n].centre
			"cave": var c: PackedFloat32Array = s.wild(false).caves[n]; v = Vector3(c[0], 0, c[1])
			"fight": var f: Vector3 = _flat(s.places().flags[mini(2, s.places().flags.size() - 1)]); var e := s.thick(f.x, f.z); return Vector3(e.x, e.y, e.z)
		var p := _flat(v); at = Vector2(p.x, p.z)
	return Vector3(at.x, s.height(at.x, at.y), at.y)

func _flat(v: Variant) -> Vector3: return v if v is Vector3 else Vector3(v.x, 0, v.y) if v is Vector2 else Vector3.ZERO

func _process_camera(b: Battle, t: float) -> void:
	var path: Array = shot.get("path", []); var cam := b.player.cam
	if path.is_empty(): return
	if shot.get("follow", false): _anchor = _find(b, shot.get("anchor", "fight"))
	var i := 0
	while i < path.size() - 2 and t >= path[i + 1][0]: i += 1
	var j := mini(i + 1, path.size() - 1); var w := clampf((t - path[i][0]) / maxf(path[j][0] - path[i][0], .001), 0, 1)
	var before: Array = path[maxi(i - 1, 0)]; var after: Array = path[mini(j + 1, path.size() - 1)]; var v: Array[float] = []
	for k in range(1, 8): v.append(cubic_interpolate(path[i][k] if k < path[i].size() else 60., path[j][k] if k < path[j].size() else 60., before[k] if k < before.size() else 60., after[k] if k < after.size() else 60., w))
	if path.size() == 2: w = smoothstep(0, 1, w)
	var turn := Basis(Vector3.UP, deg_to_rad(shot.get("turn", 0.)))
	var eye := _anchor + turn * Vector3(v[0], v[1], v[2]); var look := _anchor + turn * Vector3(v[3], v[4], v[5])
	if shot.get("ground", false): eye.y = b.sim.height(eye.x, eye.z) + v[1]
	eye.y = maxf(eye.y, b.sim.height(eye.x, eye.z) + .35)
	cam.look_at_from_position(eye, look); cam.fov = v[6]

func _act(b: Battle, d: Array) -> void:
	var p := b.player; var s := b.sim; var pos: Vector3 = p.state.pos
	match d[1]:
		"take": p.take(int(d[2]))
		"press": p.press(true)
		"release": p.press(false)
		"cast": s.cast(int(d[2]))
		"cast_at": var at := _anchor + Vector3(d[3], 0, d[4]); at.y = s.height(at.x, at.z); s.cast_at(int(d[2]), at)
		"horse": _once |= 16
		"jump": _once |= 4
		"dash": p._dash = d[2]
		"yaw": p.yaw = deg_to_rad(d[2])
		"turn": _turn = deg_to_rad(d[2]) # degrees a second
		"pitch": p.pitch = deg_to_rad(d[2])
		"walk": _walk = Vector2(d[2], d[3]); _keys = int(d[4]) if d.size() > 4 else 0
		"put": s.put_player(_anchor.x + d[2], s.height(_anchor.x + d[2], _anchor.z + d[4]) + d[3], _anchor.z + d[4])
		"aim": _aim = "enemy"
		"aim_hero": _aim = "hero"
		"aim_off": _aim = ""
		"spawn": s.spawn(int(d[2]), int(d[3]), int(d[4]), Vector2(_anchor.x + d[5], _anchor.z + d[6]), d[7])
		"on_wall": # onto the wall walk nearest to dx dz from the anchor, looking away from the anchor
			var w := s.walks(); var to := Vector2(_anchor.x + d[2], _anchor.z + d[3]); var best := INF; var at := Vector3.ZERO
			for i in range(0, w.size(), 9):
				var m := (Vector3(w[i], w[i + 1], w[i + 2]) + Vector3(w[i + 3], w[i + 4], w[i + 5])) / 2.0
				if w[i + 7] > 0.0 and w[i + 1] > s.height(m.x, m.z) + 12.0 and to.distance_to(Vector2(m.x, m.z)) < best: best = to.distance_to(Vector2(m.x, m.z)); at = m
			b.player.yaw = atan2(at.x - _anchor.x, at.z - _anchor.z); s.put_player(at.x, at.y + .1, at.z); print("film: on the wall at ", at)
		"clash": s.clash(int(d[2]), d[3])
		"ignite": s.ignite(Vector3(_anchor.x + d[2], s.height(_anchor.x + d[2], _anchor.z + d[3]), _anchor.z + d[3]), int(d[4]))
		"focus": Settings.focus = d[2]
		"hour": b.world.hour = d[2]
		"slow": Engine.time_scale = d[2]
		"hit_wall": s.hit_wall(int(d[2]), d[3])
		"fell": # every piece of these kinds
			var k := 0
			for q: Dictionary in s.castle_pieces():
				if q.id in d[2]: s.hit_wall(k, 1e9)
				k += 1
		"blast": b.effects.blast(Vector3(_anchor.x + d[2], s.height(_anchor.x + d[2], _anchor.z + d[4]) + d[3], _anchor.z + d[4]), d[5]) # only the look of a fireball's hit
		"say": b.hud.announce(d[2], int(d[3]))
		"call": s.callv(d[2], d[3] if d.size() > 3 else [])
		_: push_error("film: unknown " + str(d[1]))

func _play_still(b: Battle, dt: float) -> void:
	var p := b.player; var pos: Vector3 = p.state.pos
	var to := Vector4.ZERO
	if _aim == "hero": to = b.sim.hero_at(1)
	elif _aim == "enemy" or shot.get("act", "still") == "charge": to = b.sim.nearest_enemy(pos.x, pos.z, 200)
	var walk := _walk; var keys := _keys | _once; _once = 0; p.yaw += _turn * dt
	if to.w > 0:
		var d := Vector2(to.x - pos.x, to.z - pos.z); var far := d.length()
		p.yaw = lerp_angle(p.yaw, atan2(d.x, d.y), 1 - exp(-7 * dt)); p.pitch = lerpf(p.pitch, clampf((to.y - .2 - pos.y) / maxf(far, 1) + (far * .0016 if p.state.ranged else 0.), -1.2, .6), 1 - exp(-7 * dt))
		if shot.get("act", "still") == "charge":
			walk = Vector2(0, 1.0 if far > 1.9 else 0.); keys |= 1
			if far < 3.2 or p.state.ranged and far < 70:
				if not p._held and p.state.ready: p.press(true); _hold = randf_range(.1, .5)
				_hold -= dt
				if _hold < 0 and p._held: p.press(false)
	p.order(dt, walk, keys, false)

func play(b: Battle, dt: float) -> void:
	if not DisplayServer.window_can_draw(): _blind += 1; RenderingServer.force_draw(false) # behind another window nothing would be drawn
	var p := b.player; var lead: float = shot.get("lead", 1.5); _time += dt / Engine.time_scale; var t := _time - lead
	p.state = b.sim.player_state(b._acc / Battle.TICK)
	var eyes: bool = shot.get("view", "free") == "eyes"
	if _time <= dt * 1.5: _setup(b, eyes)
	if not eyes: b._down = -1.0; b.respawn.visible = false
	if not _begun and t >= 0:
		_begun = true; _anchor = _find(b, shot.get("anchor", "player" if eyes else "fight"))
		print("film: begins at frame %d" % Engine.get_process_frames()); print("film: anchor %s player %s" % [_anchor, p.state.pos])
	if _begun:
		for i in shot.get("do", []).size():
			if not _done.has(i) and t >= shot.do[i][0]: _done[i] = true; _act(b, shot.do[i])
	if shot.get("act", "still") == "bot" and eyes: _shots = 99; seconds = 1e9; super(b, dt)
	elif p.state.alive: _play_still(b, dt)
	elif eyes: p._fall(dt)
	if not eyes: p.hands.position = Vector3(0, 0, 50); _process_camera(b, maxf(t, 0))
	var stills: Array = shot.get("stills", [])
	if _still < stills.size() and t >= stills[_still]: _still += 1; _picture(b, _still)
	if t > float(shot.get("length", 5.0)) + .1: print("film: done, %d covered" % _blind); b.get_tree().quit()

func _setup(b: Battle, eyes: bool) -> void:
	Settings.fps = false; Settings.frames = 2
	b.get_viewport().msaa_3d = Viewport.MSAA_4X; RenderingServer.directional_shadow_atlas_set_size(4096, false) # nobody waits for these pictures
	b.world._env.ssao_enabled = true; RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_HIGH, false, .5, 2, 50, 300); b.world.sun.directional_shadow_max_distance = 260
	for t: Array in b.world._trees: t[0].visibility_range_begin *= 3.; t[0].visibility_range_end *= 3.
	if shot.get("safe", true): b.sim.cheat(true)
	Settings.marks = shot.get("marks", false)
	if not shot.get("hud", false): b.hud.visible = false; b.hud.get_parent().visible = false; Settings.marks = false
	if eyes and not shot.get("hands", true): b.player.hands.position = Vector3(0, 0, 50)
	for g: Dictionary in shot.get("gates", []): var gate: Node3D = load("res://tests/film_gate.gd").new(); b.add_child(gate); gate.build(b, _find(b, shot.get("anchor", "fight")), g) # a stone gate: its own fields stand in film_gate.gd
	if not eyes: var a := _find(b, shot.get("anchor", "fight")); _anchor = a
	for l: Array in shot.get("lamps", []):
		var spot := SpotLight3D.new(); var turn := Basis(Vector3.UP, deg_to_rad(shot.get("turn", 0.))); b.add_child(spot)
		spot.light_color = Color(l[6], l[7], l[8]); spot.light_energy = l[9]; spot.spot_range = 14; spot.spot_angle = 17; spot.spot_attenuation = .6; spot.shadow_enabled = l.size() < 11
		spot.look_at_from_position(_anchor + turn * Vector3(l[0], l[1], l[2]), _anchor + turn * Vector3(l[3], l[4], l[5]))

func _picture(b: Battle, n: int) -> void:
	await RenderingServer.frame_post_draw
	b.get_viewport().get_texture().get_image().save_png("%s.%d.png" % [out, n])
