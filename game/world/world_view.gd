class_name WorldView extends Node3D
## Draws a battlefield from the simulation's height map: ground, water, plants, camps, sky and weather.
const CELL := 4.0
const WATER_EDGE := 1.5
## Kind: [asset, share in woods, share in the open, smallest and largest size, trunk radius]
const TREES := [["X-P01", .34, .5, 1.1, 1.8, .32], ["X-P02", .22, .35, 1.05, 1.7, .36], ["X-P03", .28, .1, 1.15, 2.0, .30], ["X-P04", .16, .05, 1.2, 2.1, .28]]
const RANGES := [[32., 95.], [50., 150.], [80., 230.]] # near and middle detail of trees per quality
var sun: DirectionalLight3D
var quality := 1
var _sim: BattleSim
var _size := 512.0
var _opts := {}
var _kit := WorldProps.new()
var _env := Environment.new()
var _ground: Array[ShaderMaterial] = [] # materials that need the maps
var _maps := {}
var _mask: PackedByteArray # RGB: path, woods, camp
var _mask_n := 512
var _trees: Array = [] # [node, level]
var _wide: Array = [] # [node of many groups of distant trees, side of one group]
var _shadows: Array[MultiMeshInstance3D] = []
var _grass: Array[MultiMeshInstance3D] = []
var _water: MeshInstance3D
var _fall: MultiMeshInstance3D
var litter: Array[Node3D] = [] # small stones and plants round the boulders
var _sun_energy := 1.0
var _bolt := 8.0
var _rock: ShaderMaterial
var classic := false
var blend_time := 5.0
var _id := "W01"
var _now := {} # the look on show, between _from and _to
var _from := {}
var _to := {}
var _blend := 1.0
var _pass := LookPass.new()
var _extras: Array[Node3D] = [] # shown only with the new look
var _old_falls: Array[MultiMeshInstance3D] = []
var _halo := ShaderMaterial.new()
var _smoke := ShaderMaterial.new()
var _mists := [] # red ones, over graves
var _floor := 0.0 # height where ground mist lies
var _ahead := 215.0 # sun in front of our camp
var _lamps: Array[OmniLight3D] = []
const LAMP_WIDE := 36.0 # metres a camp fire lights
const LAMP_FALL := .75 # soft: readable far out, no burnt middle
const LAMP_POWER := 2.4
const SOFT_SUN := 0.0 # angular size of the sun in degrees at quality 2; 0 = off: cost not measured, .7 gives soft edges
const BOUNCE := .55 # share of sunlight that the ground throws back into the shadows, times its colour
var _snow := 0.0
var _shapes := {} # per plant id, see `_shape_of`
var _castles := Castles.new()
var _keeps: Array = [] # places of the castles
var wild := {} # bridges, caves, watchtowers, waterfalls
var heights: PackedFloat32Array
var _wild := WildView.new()
var day_cycle := false
var hour := 9.0 # of the day, 0 to 24
static var firelight := 0.0 # how strong fires show in this weather and hour, 0 by a clear day, about 2 in the darkest night
var _tick := 0.0
var _lit := {} # the look at this hour
var _mirrors: Array[ShaderMaterial] = [] # ground that shows the sky
const CLOUD_SIDE := 256
const CLOUD_METRES := 900.0 # one repeat of the cloud picture on the ground
const CLOUD_DAY := .45 # share of the sun's light a cloud takes by day
const CLOUD_NIGHT := .88 # and of the moon's
var WIND := Vector2(7, 3).normalized() # the way grass bends and clouds go
var _cloud_noise: PackedByteArray
var _cloud_order: PackedByteArray # the same, sorted, to know where an edge lies
var _clouds: PackedByteArray
var _cloud_tex: ImageTexture
var _cloud_at := Vector2.ZERO
var _sky_at := Vector2.ZERO
var _sim_tick := 0.0
## Colours of each map, see world.gdshaderinc: green valley, chalk island, red canyon, dark moor.
const LANDS := {
	"L01": {},
	"L02": {grass_low = Color(.058, .092, .030), grass_high = Color(.135, .160, .052), grass_dry = Color(.300, .262, .110), earth_low = Color(.135, .105, .070), earth_high = Color(.300, .240, .160), rock_low = Color(.200, .185, .160), rock_high = Color(.560, .525, .450)},
	"L03": {grass_low = Color(.092, .090, .034), grass_high = Color(.190, .162, .060), grass_dry = Color(.340, .245, .098), earth_low = Color(.165, .092, .048), earth_high = Color(.360, .222, .120), rock_low = Color(.150, .072, .044), rock_high = Color(.480, .285, .165)},
	"L04": {grass_low = Color(.046, .066, .030), grass_high = Color(.092, .112, .046), grass_dry = Color(.205, .172, .080), earth_low = Color(.078, .062, .050), earth_high = Color(.185, .145, .105), rock_low = Color(.058, .060, .068), rock_high = Color(.215, .210, .205)},
	"L05": {grass_low = Color(.062, .078, .040), grass_high = Color(.120, .130, .062), grass_dry = Color(.245, .212, .112), earth_low = Color(.092, .080, .066), earth_high = Color(.215, .185, .140), rock_low = Color(.092, .094, .104), rock_high = Color(.345, .340, .332)},
	"L06": {grass_low = Color(.044, .082, .038), grass_high = Color(.096, .140, .058), grass_dry = Color(.215, .205, .096), rock_low = Color(.110, .112, .100), rock_high = Color(.370, .360, .310)},
	"L07": {grass_low = Color(.058, .068, .040), grass_high = Color(.110, .112, .060), grass_dry = Color(.220, .175, .095), earth_low = Color(.105, .076, .058), earth_high = Color(.250, .180, .130), rock_low = Color(.085, .070, .068), rock_high = Color(.300, .245, .215)},
	"L08": {grass_low = Color(.030, .052, .034), grass_high = Color(.074, .100, .048), grass_dry = Color(.160, .148, .074), earth_low = Color(.048, .040, .032), earth_high = Color(.120, .100, .072)},
	"L09": {grass_low = Color(.105, .112, .032), grass_high = Color(.215, .190, .056), grass_dry = Color(.390, .300, .105), earth_low = Color(.140, .100, .060), earth_high = Color(.310, .230, .140)},
	"L10": {grass_low = Color(.026, .044, .022), grass_high = Color(.060, .080, .034), grass_dry = Color(.120, .110, .052), earth_low = Color(.046, .036, .026), earth_high = Color(.130, .100, .066), rock_low = Color(.070, .076, .062), rock_high = Color(.250, .255, .220)},
}

func build(sim: BattleSim, opts: Dictionary) -> void:
	_sim = sim; _opts = opts; day_cycle = opts.get("day_cycle", false); hour = opts.get("hour", -1.0)
	if hour < 0: hour = 9.0 if day_cycle else WeatherPresets.default_hour(opts.get("weather", "W01"))
	_size = sim.map_size()
	var places: Dictionary = sim.places()
	_mask_n = 2048 if _size > 2500 else 1024 if _size > 700 else int(_size) * 2
	_mask.resize(_mask_n * _mask_n * 4)
	_keeps = sim.castles()
	_noise(); wild = sim.wild(false); _maps.ground_tex = load("res://assets/shared/props/X-P20_ground.webp")
	_maps.near_tex = load("res://assets/shared/props/X-P21_near.webp"); _maps.near_side = load("res://assets/shared/props/X-P21_near_n.webp")
	var way: Vector3 = places.bases[1] - places.bases[0]
	_ahead = fposmod(rad_to_deg(atan2(way.x, way.z)) - 7.0, 360.0)
	for f: Vector3 in places.flags: _floor += f.y / places.flags.size()
	for k in 2:
		var m: ShaderMaterial = [_halo, _smoke][k]; m.shader = load("res://shaders/glow.gdshader"); m.render_priority = 2 - k
		m.set_shader_parameter("noise_map", _maps.noise_map); m.set_shader_parameter("smoke", float(k))
	var h := sim.heights(); var w := int(_size / CELL) + 1; heights = h
	var facts := Image.create_from_data(w, w, false, Image.FORMAT_RGBAF, (wild.ground as PackedFloat32Array).to_byte_array()); facts.convert(Image.FORMAT_RGBAH)
	_maps.ground_map = ImageTexture.create_from_image(facts)
	_maps.height_map = ImageTexture.create_from_image(Image.create_from_data(w, w, false, Image.FORMAT_RF, h.to_byte_array()))
	var land: Dictionary = LANDS.get(String(opts.get("map", "L01")).left(3), {}); var foot := {height_map = _maps.height_map, noise_map = _maps.noise_map, map_size = _size}
	for k: Array in [["soil", "earth_low", Color(.110, .074, .044)], ["moss", "grass_low", Color(.060, .098, .026)]]:
		var c: Color = land.get(k[1], k[2]); foot[k[0]] = Vector3(c.r, c.g, c.b)
	CastleView.stand_on(foot)
	_paths(h, places)
	for k: Dictionary in _keeps: # bare ground in the streets of men
		if k.race != 0: continue
		var r := _mask_n / _size; var c := Vector2(k.centre.x, k.centre.z); var a: Vector2 = (c - Vector2.ONE * k.half) * r; var b: Vector2 = (c + Vector2.ONE * k.half) * r
		for z in range(int(a.y), int(b.y)):
			for x in range(int(a.x), int(b.x)): _mask[(z * _mask_n + x) * 4 + 2] = 225
	for s: Dictionary in sim.sites(): _stamp(Vector2(s.pos.x, s.pos.z), s.radius + 1.0, 0, .6) # trodden ground without trees
	for b: Vector3 in places.bases: _stamp(Vector2(b.x, b.z), 30, 2, .92)
	for f: Vector3 in places.flags: _stamp(Vector2(f.x, f.z), 13, 2, .85)
	_plants(places)
	for team in 2:
		if not _in_castle(Vector2(places.bases[team].x, places.bases[team].z), 0): _camp(team, places.bases[team], places.bases[1 - team])
	if _keeps: _castle(places)
	for f: Vector3 in places.flags: _watch_fires(f)
	_maps.path_map = ImageTexture.create_from_image(Image.create_from_data(_mask_n, _mask_n, false, Image.FORMAT_RGBA8, _mask))
	sim.set_roads(_mask, _mask_n) # quicker to walk and ride on, see land/roads.rs
	add_child(_wild); _wild.build(self, sim)
	_terrain(); _grasses(); _sky()
	for m in _kit.materials: _elf_land(m)
	set_quality(opts.get("quality", 1))
	_id = opts.get("weather", "W01"); set_weather(_id)
	if opts.get("classic", false): set_classic(true)

signal struck # lightning, seen just now
## The look of this hour.
func look() -> Dictionary: return _lit if _lit else _now

## Is the sun down, by the hour of the day?
func is_night() -> bool: return WeatherPresets.night_at(hour) > .5

## How dark it is, for the simulation and for lamps: 0 a bright day, 1 the darkest night.
func dark() -> float:
	var w: Dictionary = _lit if _lit else _now
	if w.is_empty(): return 0.0
	var gloom := 1.0 - clampf((_now.sun_energy - .3) / 1.4, 0.0, 1.0); var n: float = w.night
	return clampf(n * lerpf(.75, 1.0, smoothstep(.72, 1.0, _now.cover)) + (1.0 - n) * .3 * gloom, 0.0, 1.0)

## The picture of the clouds for this weather: white is full shadow. The simulation gets the same bytes.
func _cloud_picture(w: Dictionary) -> void:
	if not _cloud_noise:
		var f := FastNoiseLite.new(); f.seed = 11; f.frequency = 4.0 / CLOUD_SIDE; f.fractal_octaves = 4
		var img := f.get_seamless_image(CLOUD_SIDE, CLOUD_SIDE, false, false, .2); img.convert(Image.FORMAT_L8); _cloud_noise = img.get_data()
		var sorted := Array(_cloud_noise); sorted.sort(); _cloud_order = PackedByteArray(sorted)
	var share: float = w.patch if w.patch >= 0.0 else clampf(w.cover - .45, 0.0, .5)
	var even := smoothstep(.85, 1.0, w.cover) # overcast: one even shade
	var edge: float = _cloud_order[int((1.0 - share) * (_cloud_order.size() - 1))]
	_clouds.resize(_cloud_noise.size())
	for i in _clouds.size():
		var v := smoothstep(edge - 14.0, edge + 14.0, float(_cloud_noise[i])) if share > 0.0 else 0.0
		_clouds[i] = int(255.0 * lerpf(v, .6, even))
	var tex := ImageTexture.create_from_image(Image.create_from_data(CLOUD_SIDE, CLOUD_SIDE, false, Image.FORMAT_L8, _clouds))
	_cloud_tex = tex; RenderingServer.global_shader_parameter_set("cloud_map", tex)
	_sim_tick = 0.0

## Clouds go with the wind, in the sky, on the land and in the simulation.
func _drift(dt: float) -> void:
	var w: Dictionary = _lit if _lit else _now
	if w.is_empty() or _clouds.is_empty(): return
	_cloud_at = (_cloud_at + WIND * maxf(w.wind * 1.4, 5.0) * dt).posmod(CLOUD_METRES)
	_sky_at += WIND * (.035 + w.wind * .0055) * dt; RenderingServer.global_shader_parameter_set("sky_wind", _sky_at) # seen to move even in a light wind
	var strength := lerpf(CLOUD_DAY, CLOUD_NIGHT, w.night)
	RenderingServer.global_shader_parameter_set("world_clouds", Vector4(_cloud_at.x, _cloud_at.y, 1.0 / CLOUD_METRES, strength))
	_sim_tick -= dt
	if _sim_tick <= 0.0 and _sim.has_method("set_clouds"): _sim_tick = 1.0; _sim.call("set_clouds", _clouds, CLOUD_SIDE, CLOUD_METRES, _cloud_at, strength)

## How far from the eye the ground is drawn in fine detail.
func set_near(reach: float) -> void:
	for m in _ground: m.set_shader_parameter("near_reach", reach)

func set_quality(q: int) -> void:
	set_near([14., 36., 50.][clampi(q, 0, 2)])
	quality = clampi(q, 0, 2)
	for t in _trees:
		var n: GeometryInstance3D = t[0]; var r: Array = RANGES[quality].map(func(x: float) -> float: return x + (0. if _size < 700 else (18. if _size < 1500 else 30.)))
		n.visibility_range_begin = 0. if t[1] == 0 else r[t[1] - 1]
		n.visibility_range_end = r[t[1]] if t[1] < 2 else 0.
	for w in _wide: # only where every tree of it is past the second level
		var n: MultiMeshInstance3D = w[0]; var half := n.multimesh.get_aabb().size * .5
		n.visibility_range_begin = RANGES[quality][1] + 30.0 + Vector2(half.x, half.z).length() + w[1] * .75
	for n in _shadows: n.visibility_range_end = [70., 120., 170.][quality]
	for g in _grass: g.multimesh.visible_instance_count = int(g.multimesh.instance_count * [.3, .65, 1.][quality])
	_env.ssao_enabled = quality == 2 and classic
	_pass.level = quality
	sun.light_angular_distance = SOFT_SUN if quality == 2 else 0.0
	for m in _ground: m.set_shader_parameter("glints", 1.0 if quality > 0 else 0.0)
	_bounce()
	_env.glow_enabled = quality > 0 and classic
	sun.directional_shadow_mode = [DirectionalLight3D.SHADOW_ORTHOGONAL, DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS][quality]
	sun.directional_shadow_max_distance = [60., 110., 170.][quality]

## How far rain has turned the ground to mud, 0 to 1.
func set_mud(k: float) -> void:
	for m in _ground: m.set_shader_parameter("mud", k)

## No clouds over the menu and the gallery, which share the shaders.
func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("world_clouds", Vector4(0, 0, .001, 0)); CastleView.stand_on({})

## Changes the weather, within `blend_time` seconds if the world is already on show.
func set_weather(id: String) -> void:
	_id = id
	if classic: _classic_weather(id); return
	var to := WeatherPresets.by_day(id, _opts.get("sky", ""))
	_to = to; _cloud_picture(to)
	if _now.is_empty() or not is_inside_tree() or blend_time <= 0: _now = to; _blend = 1.0; _look(_now)
	else: _from = _now; _blend = 0.0
	if _fall: _old_falls.append(_fall); _fall = null
	if to.has("fall"): _weather_cards(to.fall)
	if _blend >= 1.0:
		for n in _old_falls: n.queue_free()
		_old_falls.clear()
		if _fall: _fall.material_override.set_shader_parameter("opacity", 1.0)

## Swaps between the new look and the one before it.
func set_classic(on: bool) -> void:
	if on == classic: return
	classic = on
	for m in _kit.materials + _ground + [_env.sky.sky_material]: _swap_shader(m)
	_env.fog_enabled = on; _env.adjustment_enabled = on; _env.glow_enabled = on and quality > 0
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC if on else Environment.TONE_MAPPER_LINEAR
	_pass.enabled = not on
	for n in _extras: n.visible = not on
	for n in _old_falls: n.queue_free()
	_old_falls.clear()
	if _fall: _fall.queue_free(); _fall = null
	for l in _lamps: l.light_color = Color(1, .58, .24); l.omni_range = 17; l.omni_attenuation = 1.3; l.light_specular = .5
	_now = {}; _env.background_energy_multiplier = 1.0
	set_weather(_id)

func _swap_shader(m: ShaderMaterial) -> void:
	if not m.shader.resource_path.get_file() in ["terrain.gdshader", "water.gdshader", "grass.gdshader", "foliage.gdshader", "prop.gdshader", "sky.gdshader"]: return
	var f := m.shader.resource_path.get_file()
	m.shader = load("res://shaders/%s%s" % ["classic/" if classic else "", f])

## Shows a weather, at its hour if days and nights pass. `lights`: only what the sun changes.
## Sun or moon and the light of the sky.
func _shine(w: Dictionary) -> void:
	sun.rotation_degrees = Vector3(-w.sun_height, w.sun_yaw if w.sun_yaw >= 0 else 215.0, 0)
	if w.ahead > 0: sun.rotation_degrees.y = lerpf(215.0, _ahead, w.ahead)
	sun.light_color = w.sun; _sun_energy = w.sun_energy; sun.light_energy = _sun_energy
	_env.ambient_light_energy = w.ambient

func _look(w: Dictionary, lights := false) -> void:
	w = WeatherPresets.at_hour(w, hour); _lit = w
	firelight = w.lamps
	_shine(w)
	var to_sun := sun.basis.z
	var three := func(c: Color) -> Vector3: return Vector3(c.r, c.g, c.b)
	var fog := LookPass.undo(w.fog, w.contrast)
	var thin := clampf(700.0 / _size, .45, 1.0) if w.sight > .25 else 1.0 # where men see little, the fog on screen ends there on every map
	var air := Vector4(w.air.x * thin, w.air.y, w.most, w.fog_sky); var mist := Vector4(w.mist.x * thin, w.mist.y, _floor, w.gust)
	var glow: Vector3 = three.call(w.sun_fog)
	var above: Vector3 = three.call(w.horizon.lerp(w.zenith, .45)).lerp(three.call(w.cloud_dark.lerp(w.cloud_light, .35)), .75 * w.cover)
	_pass.leaves = w.autumn
	_castles.weather(w.wet, w.snow); _castles.night(w.lamps)
	_snow = w.snow; _bounce()
	_pass.values = PackedFloat32Array([air.x, air.y, air.z, air.w, mist.x, mist.y, mist.z, mist.w, fog.x, fog.y, fog.z, w.mist_noise,
		to_sun.x, to_sun.y, to_sun.z, above.x, glow.x, glow.y, glow.z, 9.0, w.saturation * 1.12, w.contrast, w.vignette, w.grain,
		w.cool.r, w.cool.g, w.cool.b, above.y, w.warm.r, w.warm.g, w.warm.b, above.z])
	var sky := {zenith = three.call(w.zenith), horizon = three.call(w.horizon), cloud_light = three.call(w.cloud_light), cloud_dark = three.call(w.cloud_dark),
		cover = w.cover, crisp = w.crisp, sun_glow = three.call(w.glow), sun_dir = to_sun, rise = w.rise}
	for k in sky: _env.sky.sky_material.set_shader_parameter(k, sky[k])
	_env.sky.sky_material.set_shader_parameter("disc", Vector4(w.disc.r, w.disc.g, w.disc.b, w.disc.a))
	for k in ["moon", "stars", "aurora"]: _env.sky.sky_material.set_shader_parameter(k, w[k])
	for m in ([] if lights else _kit.materials + _ground):
		for k in ["wet", "snow", "puddles", "splash", "drift", "drift_tint", "tips", "sparkle", "trunk_dark", "autumn"]: m.set_shader_parameter(k, w[k])
		m.set_shader_parameter("rain", w.splash); m.set_shader_parameter("cloud_shade", 0.0) # clouds shade the sun itself now (cloud.gdshaderinc)
	for m in _mirrors:
		for k in sky: m.set_shader_parameter(k, sky[k])
	for m: ShaderMaterial in _mists + [_halo, _smoke] + ([_fall.material_override] if _fall else []) + _old_falls.map(func(n: Node) -> Material: return n.material_override):
		m.set_shader_parameter("air", air); m.set_shader_parameter("mist", mist); m.set_shader_parameter("fog_colour", fog); m.set_shader_parameter("fog_above", above)
	_share(air, mist, fog, above)
	if _fall and _to.has("fall"): # flakes and drops have no light of their own
		var c: Color = _to.fall.colour; var k := lerpf(1.0, .35, w.night * (1.0 - w.night_own))
		if _to.fall.get("dust", false): c.a *= 1.0 - clampf(w.night * 1.5, 0.0, 1.0) # seen only in the light of the day
		if _to.get("own", {}).has("fall"): c = c.lerp(_to.own.fall.colour, w.night) # the night look's own flakes and drops
		_fall.material_override.set_shader_parameter("colour", Color(c.r * k, c.g * k, c.b * k, c.a))
	_halo.set_shader_parameter("strength", w.halo); _smoke.set_shader_parameter("strength", w.smoke)
	_smoke.set_shader_parameter("colour", three.call(w.horizon) * 1.25)
	for l in _lamps: l.visible = w.lamps > .01; l.light_color = Color(1, .56, .20); l.omni_range = LAMP_WIDE; l.omni_attenuation = LAMP_FALL; l.light_specular = .3

## The colour of the ground lights the shadows from below; on snow they turn bluish (cloud.gdshaderinc).
func _bounce() -> void:
	var c := Vector3(.20, .19, .09).lerp(Vector3(.22, .36, .72), clampf(_snow, 0.0, 1.0)) * (BOUNCE if quality > 0 else 0.0)
	RenderingServer.global_shader_parameter_set("ground_bounce", c)

## Fires that belong to the battle undo the fog by these.
func _share(air: Vector4, mist: Vector4, fog: Vector3, above: Vector3) -> void:
	for k: Array in [["world_air", air], ["world_mist", mist], ["world_fog", fog], ["world_above", above]]: RenderingServer.global_shader_parameter_set(k[0], k[1])

func _process(dt: float) -> void:
	var eye := get_viewport().get_camera_3d()
	if _fall and eye and heights: # no rain under the roof of a cave
		var at := eye.global_position
		_fall.visible = not (Rect2(0, 0, _size, _size).has_point(Vector2(at.x, at.z)) and _under_hill(at))
	if not classic:
		if _blend < 1.0:
			_blend = minf(_blend + dt / blend_time, 1.0)
			_now = WeatherPresets.mixed(_from, _to, smoothstep(0, 1, _blend)); _look(_now)
			for n in _old_falls: n.material_override.set_shader_parameter("opacity", maxf(1 - _blend * 2, 0))
			if _fall: _fall.material_override.set_shader_parameter("opacity", _blend)
			if _blend >= 1.0:
				for n in _old_falls: n.queue_free()
				_old_falls.clear()
		_drift(dt)
		if day_cycle:
			hour = fposmod(hour + dt * 24.0 / WeatherPresets.DAY, 24.0); _tick -= dt
			if _tick <= 0.0 and _blend >= 1.0: _tick = .1; _look(_now, true)
			elif _blend >= 1.0: _lit = WeatherPresets.at_hour(_now, hour); _shine(_lit) # shadows and light move with every frame
		var t := Time.get_ticks_msec() * .001
		for i in _lamps.size(): _lamps[i].light_energy = _lit.lamps * (LAMP_POWER + .18 * sin(t * 11.0 + i * 1.7) * sin(t * 6.3 + i * 4.1) + .06 * sin(t * 23.0 + i))
	if not (WeatherClassic.of(_id).has("storm") if classic else _to.get("storm", false)):
		sun.light_energy = _sun_energy; _env.background_energy_multiplier = 1.0
		return
	# Lightning in a storm.
	_bolt -= dt
	var f := 0.0
	if _bolt < 0: f = maxf(0, sin(_bolt * 34.0)) * (1.0 + _bolt / .45)
	if _bolt < -.45: _bolt = randf_range(9, 24); struck.emit()
	var far: bool = _to.get("far", false) # a storm on the horizon lights the whole land
	sun.light_energy = _sun_energy + (3.2 if far else 2.2) * f
	_env.background_energy_multiplier = 1.0 + (1.6 * f if far else 0.0)
	_env.background_energy_multiplier = 1.0 + 1.3 * f

func _classic_weather(id: String) -> void:
	var w: Dictionary = WeatherClassic.of(id)
	_share(Vector4.ZERO, Vector4(0, 1, 0, 0), Vector3.ZERO, Vector3.ZERO)
	var yaw := 215.0
	sun.rotation_degrees = Vector3(-w.sun[2], yaw, 0)
	sun.light_color = w.sun[0]; sun.light_energy = w.sun[1]; _sun_energy = w.sun[1]
	_env.ambient_light_energy = w.ambient
	_env.fog_light_color = w.fog[0]; _env.fog_density = w.fog[1] * clampf(700.0 / _size, .45, 1.0)
	_env.fog_sun_scatter = .15 if id == "W01" else 0.0
	_env.fog_sky_affect = clampf(w.fog[1] * 28, .2, .85)
	var sky := _env.sky.sky_material as ShaderMaterial
	var look := {zenith = w.zenith, horizon = w.horizon, cloud_light = w.cloud[0], cloud_dark = w.cloud[1], cover = w.cover, sun_glow = w.glow}
	for k in look:
		var c: Variant = look[k]
		sky.set_shader_parameter(k, Vector3(c.r, c.g, c.b) if c is Color else c)
	for m in _kit.materials + _ground:
		m.set_shader_parameter("wet", w.get("wet", 0.0)); m.set_shader_parameter("snow", w.get("snow", 0.0))
		m.set_shader_parameter("cloud_shade", w.shade); m.set_shader_parameter("rain", w.get("wet", 0.0) if w.has("fall") else 0.0); m.set_shader_parameter("autumn", w.get("autumn", 0.0))
		m.set_shader_parameter("sky_tint", Vector3(w.horizon.r, w.horizon.g, w.horizon.b) * .85)
	var grade: Array = w.get("grade", [1.12, 1.10])
	_env.adjustment_saturation = grade[0]; _env.adjustment_contrast = grade[1]
	for l in _lamps: l.visible = w.has("lamps"); l.light_energy = 3.2 * w.get("lamps", 0.0)
	firelight = w.get("lamps", 0.0)
	if _fall: _fall.queue_free(); _fall = null
	if w.has("fall"): _weather_cards(w.fall)

# --- Ground ---

func _noise() -> void:
	var out: Array[PackedByteArray] = []
	for k in 3:
		var f := FastNoiseLite.new(); f.seed = 11 + k; f.fractal_octaves = [5, 4, 3][k]; f.frequency = [.010, .016, .022][k]
		if k == 1: f.domain_warp_enabled = true; f.domain_warp_amplitude = 26; f.domain_warp_frequency = .012
		var img := f.get_seamless_image(256, 256); img.convert(Image.FORMAT_L8)
		out.append(img.get_data())
	var all := PackedByteArray(); all.resize(256 * 256 * 3)
	for i in 256 * 256:
		for k in 3: all[i * 3 + k] = out[k][i]
	var image := Image.create_from_data(256, 256, false, Image.FORMAT_RGB8, all)
	image.generate_mipmaps()
	_maps.noise_map = ImageTexture.create_from_image(image)
	var f := FastNoiseLite.new(); f.seed = 5; f.frequency = .03; f.fractal_octaves = 3
	var bumps := f.get_seamless_image(256, 256); bumps.convert(Image.FORMAT_RGBA8); bumps.bump_map_to_normal_map(5.0); bumps.generate_mipmaps()
	_maps.ripple_map = ImageTexture.create_from_image(bumps)

func _stamp(p: Vector2, r: float, channel: int, strength := 1.0) -> void:
	var k := _mask_n / _size
	var c := p * k; var pr := r * k
	for z in range(maxi(int(c.y - pr), 0), mini(int(c.y + pr) + 2, _mask_n)):
		for x in range(maxi(int(c.x - pr), 0), mini(int(c.x + pr) + 2, _mask_n)):
			var v := int(255 * strength * clampf(1.6 * (1 - Vector2(x + .5, z + .5).distance_to(c) / pr), 0, 1))
			var i := (z * _mask_n + x) * 4 + channel
			if v > _mask[i]: _mask[i] = v

func _masked(p: Vector2, channel: int) -> float:
	var x := clampi(int(p.x / _size * _mask_n), 0, _mask_n - 1); var z := clampi(int(p.y / _size * _mask_n), 0, _mask_n - 1)
	return _mask[(z * _mask_n + x) * 4 + channel] / 255.0

## Dirt roads from both bases to every flag. Later roads join earlier ones.
func _paths(h: PackedFloat32Array, places: Dictionary) -> void:
	var n := int(_size / CELL); var w := n + 1
	var g := AStarGrid2D.new(); g.region = Rect2i(0, 0, n, n); g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	g.update()
	for z in n:
		for x in n:
			var i := z * w + x
			var a := h[i]; var b := h[i + 1]; var c := h[i + w]; var d := h[i + w + 1]
			var lo := minf(minf(a, b), minf(c, d)); var up := maxf(maxf(a, b), maxf(c, d)) - lo
			var at := Vector2i(x, z)
			if _in_castle(Vector2(x + .5, z + .5) * CELL, 50) and _sim.blocked((x + .5) * CELL, (z + .5) * CELL) or up > 4.2 or lo < -1.1 or x < 3 or z < 3 or x > n - 4 or z > n - 4: g.set_point_solid(at)
			else: g.set_point_weight_scale(at, 1.5 + up * 2.0 + (4.0 if lo < .4 else 0.0))
	if not wild.get("paths", []).is_empty(): # the winding paths of a forest, not straight ones
		for line: PackedFloat32Array in wild.paths:
			for i in range(2, line.size(), 2):
				for t in [0., .5]: _stamp(Vector2(line[i - 2], line[i - 1]).lerp(Vector2(line[i], line[i + 1]), t), FOREST_ROAD, 0)
		return
	var ways := [] # from, to
	for f: Vector3 in places.flags:
		for b: Vector3 in places.bases:
			if Vector2(f.x - b.x, f.z - b.z).length() >= 60: ways.append([Vector2(b.x, b.z), Vector2(f.x, f.z)])
	# Every bridge is open to the roads, and a road leads from each of its ends to the nearest base or flag.
	for v: PackedFloat32Array in wild.bridges:
		for z in range(int(v[2] / CELL), int(v[3] / CELL)):
			for x in range(int(v[0] / CELL) - 1, int(v[1] / CELL) + 1): g.set_point_solid(Vector2i(x, z), false); g.set_point_weight_scale(Vector2i(x, z), 1.0)
		var mid: float = (v[2] + v[3]) / 2
		ways.append([Vector2(v[0] - 4, mid), Vector2(v[1] + 4, mid)])
		for end: Vector2 in [Vector2(v[0] - 4, mid), Vector2(v[1] + 4, mid)]:
			var near := Vector2.INF
			for p: Vector3 in places.flags + places.bases:
				if Vector2(p.x, p.z).distance_to(end) < near.distance_to(end): near = Vector2(p.x, p.z)
			ways.append([end, near])
	for way: Array in ways:
		var from: Vector2 = way[0]; var to: Vector2 = way[1]
		var ids := g.get_id_path(Vector2i(from / CELL), Vector2i(to / CELL))
		var line := PackedVector2Array()
		for id in ids:
			line.append((Vector2(id) + Vector2(.5, .5)) * CELL)
			if not g.is_point_solid(id): g.set_point_weight_scale(id, 1.0)
		for k in 6:
			var s := line.duplicate()
			for i in range(1, line.size() - 1): s[i] = (line[i - 1] + line[i] * 2 + line[i + 1]) / 4
			line = s
		for i in range(1, line.size()):
			for t in [0., .5]: _stamp(line[i - 1].lerp(line[i], t), 5.2 if _size < 700 else 6.5, 0)

func _ground_material(shader: String, values := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % shader)
	for k in _maps: m.set_shader_parameter(k, _maps[k])
	for k in values: m.set_shader_parameter(k, values[k])
	m.set_shader_parameter("map_size", _size)
	var land: Dictionary = LANDS.get(String(_opts.get("map", "L01")).left(3), {})
	for k in land: m.set_shader_parameter(k, Vector3(land[k].r, land[k].g, land[k].b))
	var dead := _keeps.filter(func(c: Dictionary) -> bool: return c.race == 2)
	for k in dead.size(): m.set_shader_parameter(["dead_a", "dead_b"][k], Vector3(dead[k].centre.x, dead[k].centre.z, REACH))
	_elf_land(m)
	_ground.append(m)
	if shader in ["terrain", "water"]: _mirrors.append(m)
	return m

func _elf_land(m: ShaderMaterial) -> void:
	var elf := _keeps.filter(func(c: Dictionary) -> bool: return c.race == 1)
	for k in elf.size(): m.set_shader_parameter(["elf_a", "elf_b"][k], Vector3(elf[k].centre.x, elf[k].centre.z, REACH))

## Flat square of cells with a skirt around it (UV.x = 1).
func _grid(side: float, cell: float, skirt_deep := 1.0) -> ArrayMesh:
	var n := int(side / cell); var w := n + 3
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var idx := PackedInt32Array()
	for z in w:
		for x in w:
			var skirt := x == 0 or z == 0 or x == w - 1 or z == w - 1
			v.append(Vector3(clampi(x - 1, 0, n) * cell - side / 2, 0, clampi(z - 1, 0, n) * cell - side / 2)); uv.append(Vector2(skirt_deep if skirt else 0.0, 0))
	for z in w - 1:
		for x in w - 1:
			var i := z * w + x
			idx.append_array([i, i + 1, i + w, i + 1, i + w + 1, i + w])
	return _kit._raw(v, uv, idx)

func _terrain() -> void:
	var mat := _ground_material("terrain"); _holes = _ground_material("terrain")
	if String(_opts.get("map", "L01")).left(3) in ["L02", "L03"]:
		for m in [mat, _holes]: m.set_shader_parameter("snow_line", 9999.0) # warm lands
	if wild.caves.size() > 0: # only pieces with a cave pay for the hole
		var cut := Shader.new(); cut.code = (_holes.shader as Shader).code.replace("shader_type spatial;", "shader_type spatial;\n#define CAVES").replace("#include \"", "#include \"res://shaders/"); _holes.shader = cut
		var a: Array[Vector4] = []; var b: Array[Vector4] = []
		for v: PackedFloat32Array in wild.caves: a.append(Vector4(v[0], v[1], v[2], v[3])); b.append(Vector4(v[4], v[5], v[6], v[7]))
		_holes.set_shader_parameter("cave_a", a); _holes.set_shader_parameter("cave_b", b); _holes.set_shader_parameter("cave_c", Vector4(a.size(), wild.caves[0][8], wild.caves[0][9], 0))
	var inner := ceilf(_size / 256.0) * 256.0; var lo := (_size - inner) / 2
	var side := 64.0 if _size < 700 else 128.0
	var cells := [[2., 0., side + 40], [4., side + 40, 260.], [8., 260., 0.]]
	for c in cells:
		var mesh := _grid(side, c[0])
		for z in int(inner / side):
			for x in int(inner / side):
				_chunk(mesh, mat, lo + (x + .5) * side, lo + (z + .5) * side, side, c[1], c[2])
	var outer := _grid(256, 16, 12.0); var border := _grid(256, 4 if _size < 700 else 8, 12.0); var k := int(inner / 256)
	for z in range(-3, k + 3):
		for x in range(-3, k + 3):
			if x < 0 or z < 0 or x >= k or z >= k: _chunk(border if x >= -1 and z >= -1 and x <= k and z <= k else outer, mat, lo + (x + .5) * 256, lo + (z + .5) * 256, 256, 0, 0)
	_water = MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2.ONE * (_size + 7000)
	_water.mesh = pm; _water.material_override = _ground_material("water")
	if _wild.feet:
		var feet := _wild.feet.duplicate(); feet[0].w = mini(feet.size(), 8); _water.material_override.set_shader_parameter("falls_at", feet.slice(0, 8))
	_water.position = Vector3(_size / 2, 0, _size / 2); _water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_water)

var _holes: ShaderMaterial

func _chunk(mesh: Mesh, mat: Material, x: float, z: float, side: float, from: float, to: float) -> void:
	var m := MeshInstance3D.new(); m.mesh = mesh; m.material_override = mat; m.position = Vector3(x, 0, z)
	for v: PackedFloat32Array in wild.caves:
		if Vector2(x - v[0], z - v[1]).length() < v[4] + side * .71 + 10: m.material_override = _holes
	var top := 0.0; var low := 0.0
	var fine := 9 if side < 200 else 5
	for i in fine:
		for j in fine:
			var y := _sim.height(x + (i / (fine - 1.0) - .5) * side, z + (j / (fine - 1.0) - .5) * side)
			top = maxf(top, y); low = minf(low, y)
	var out := x < 0 or z < 0 or x > _size or z > _size
	m.custom_aabb = AABB(Vector3(-side / 2, low - 6, -side / 2), Vector3(side, top - low + (260 if out else 30), side))
	m.visibility_range_begin = from; m.visibility_range_end = to
	if from > 0 or out: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)

func _grasses() -> void:
	# span, instances, height, hole, width, flowers
	for r in [[34., 13000, .95, 0., 1.0, 0.], [110., 24000, 1.15, 13., 2.1, 0.], [60., 2200, 1.25, 0., 1.4, 1.], [52., 11000, 2.9, 0., 1.15, 0., 1.], [150., 12000, 2.9, 22., 3.4, 0., 1.]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
		mm.mesh = _kit.blossom() if r[5] > 0 else _kit.tuft(); mm.instance_count = r[1]
		var rng := RandomNumberGenerator.new(); rng.seed = 3
		for i in mm.instance_count:
			var s := rng.randf_range(.8, 1.25) * float(r[4])
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3(s, rng.randf_range(.75, 1.25), s)), Vector3(rng.randf() * r[0], 0, rng.randf() * r[0])))
			mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
		var n := _spread(mm); n.material_override = _ground_material("grass", {span = r[0], height = r[2], hole = r[3], flower = r[5], tall = 1.0 if r.size() > 6 else 0.0})
		_grass.append(n)

## A MultiMesh that follows the camera in its shader and is never culled.
func _spread(mm: MultiMesh) -> MultiMeshInstance3D:
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(Vector3(-4000, -500, -4000), Vector3(9000, 1500, 9000))
	add_child(n)
	return n

func _sky() -> void:
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/sky.gdshader")
	mat.set_shader_parameter("noise_map", _maps.noise_map)
	_env.background_mode = Environment.BG_SKY; _env.sky = Sky.new(); _env.sky.sky_material = mat; _env.sky.radiance_size = Sky.RADIANCE_SIZE_64
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR; _env.tonemap_white = 4.0 # the tone curve is in look_pass.gd
	_env.fog_enabled = false; _env.fog_aerial_perspective = .35;
	_env.glow_intensity = .5; _env.glow_bloom = .03
	_env.ssao_radius = 1.4; _env.ssao_intensity = 1.6
	_env.adjustment_enabled = false; _env.adjustment_saturation = 1.12; _env.adjustment_contrast = 1.10
	var w := WorldEnvironment.new(); w.environment = _env; add_child(w)
	_pass.noise = _maps.noise_map; w.compositor = Compositor.new(); w.compositor.compositor_effects = [_pass]
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true; sun.shadow_blur = 1.2; sun.light_angular_distance = 0
	add_child(sun)

func _weather_cards(f: Dictionary) -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
	mm.mesh = _kit._raw([Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO], [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)], [0, 1, 2, 0, 2, 3])
	mm.instance_count = f.count
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D(Basis(), Vector3(randf(), randf(), randf()) * f.box))
		mm.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	mm.visible_instance_count = int(mm.instance_count * [.4, .8, 1.][quality])
	_fall = _spread(mm)
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%sweather.gdshader" % ("classic/" if classic else ""))
	for k in f: m.set_shader_parameter(k, f[k])
	m.set_shader_parameter("opacity", 0.0)
	_fall.material_override = m
	if not classic: _look(_now)

# --- Plants and stones ---

func _under_hill(at: Vector3) -> bool:
	return heights[int(at.z / CELL) * (int(_size / CELL) + 1) + int(at.x / CELL)] > at.y + 2.0

## Is the floor here that of a cave, a bridge or a tower, not the hill's?
func _built(p: Vector2, floor_y: float) -> bool:
	var w := int(_size / CELL) + 1; var q := (p / CELL).clamp(Vector2.ZERO, Vector2.ONE * (w - 1.001)); var i := Vector2i(q); var f := q - Vector2(i); var k := i.y * w + i.x
	return absf(lerpf(lerpf(heights[k], heights[k + 1], f.x), lerpf(heights[k + w], heights[k + w + 1], f.x), f.y) - floor_y) > .6

const FOREST_ROAD := 3.6 # half width of a path in a forest
const WOODS := {"L05": .35, "L06": .6, "L07": .2, "L08": .45, "L09": .02} # how much of the usual wood grows there

func _plants(places: Dictionary) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = int(_opts.get("seed", 1)) + 17
	var woods := FastNoiseLite.new(); woods.seed = rng.seed; woods.frequency = .009; woods.fractal_octaves = 3
	var land := String(_opts.get("map", "L01")).left(3)
	var mirror: bool = not land in ["L03", "L05", "L06"] # these maps are equal for both teams, so cover must be too
	var open: Array = [] # places to keep free: x, z, radius
	for b: Vector3 in places.bases: open.append([Vector2(b.x, b.z), 46.0 if _size < 700 else 105.0])
	for f: Vector3 in places.flags: open.append([Vector2(f.x, f.z), 34.0])
	var put := {} # asset -> [Transform3D]
	var gap := 4.9 if _size < 700 else (7.0 if _size < 1500 else 9.0)
	var mid := Vector2.ONE * _size / 2
	var n := int(_size / gap)
	if not wild.get("trees", PackedFloat32Array()).is_empty(): # a forest has its own places for all of it
		Forest.plant(self, _sim, put); Forest.ruins(self, _sim); n = 0
	for iz in n:
		for ix in n:
			var p := Vector2(ix + rng.randf(), iz + rng.randf()) * gap
			if mirror and p.y > mid.y: continue
			var y := _sim.height(p.x, p.y)
			if y < .5: continue
			var near := false
			for o in open: near = near or p.distance_to(o[0]) < o[1]
			if near or _masked(p, 0) > 0 or _in_castle(p, 5) or _built(p, y): continue
			var slope := Vector2(_sim.height(p.x + 2, p.y) - _sim.height(p.x - 2, p.y), _sim.height(p.x, p.y + 2) - _sim.height(p.x, p.y - 2)).length() / 4
			var r := (p - mid).abs() / mid
			var edge := smoothstep(.70, .86, pow(pow(r.x, 4) + pow(r.y, 4), .25))
			if _opts.get("map", "") == "L02": edge *= .0
			var dense: float = smoothstep(.02, .22, woods.get_noise_2dv(p) + edge * .5 - .05) * smoothstep(1.8, 3.4, y) * WOODS.get(land, 1.0)
			var t := rng.randf(); var what := ""; var size := rng.randf(); var solid := 0.0
			if _in_castle(p, 14 if slope > .75 else 26): # only rocks on the crag
				if slope > .75 and slope < 1.7 and t < .30: what = "X-P07"; size = lerpf(.9, 2.6, size); solid = 1.25 * size
			elif slope > .75:
				if t < .10: what = "X-P07"; size = lerpf(.7, 1.7, size * size); solid = 1.25 * size
			elif t < dense * .85:
				var pick := rng.randf(); var pines := smoothstep(10, 26, y) * .5
				for k in TREES:
					pick -= k[1] * (1 - pines if k[0] < "X-P03" else 1 + pines * 1.2)
					if pick <= 0 or k == TREES[-1]:
						what = k[0]; size = lerpf(k[3], k[4], size); solid = k[5] * size
						break
				_stamp(p, 6.5, 1, .8)
			elif y < WATER_EDGE:
				if t < .10: what = "X-P08"; size = lerpf(.25, .7, size); solid = .8 * size if size > .5 else 0.0
			elif t < dense * .85 + .012 and y > 2:
				what = "X-P01" if rng.randf() < .6 else "X-P02"; size = lerpf(1.3, 1.9, size); solid = .34 * size
			elif t < dense + .035: what = "X-P06"; size = lerpf(.7, 1.5, size)
			elif t < dense * 1.1 + .055 and dense > .1: what = "X-P09"; size = lerpf(.7, 1.3, size)
			elif t > .990: what = "X-P07" if rng.randf() < .5 else "X-P08"; size = lerpf(.35, 1.15, size * size); solid = 1.25 * size if size > .5 else 0.0
			if what == "": continue
			var all := [p, mid * 2 - p] if mirror else [p]
			var yaw := rng.randf() * TAU
			for k in all.size():
				var q: Vector2 = all[k]
				if k == 1 and what in ["X-P01", "X-P02", "X-P03", "X-P04"]: _stamp(q, 6.5, 1, .8)
				if k == 1 and (_masked(q, 0) > .3 or _in_castle(q, 14)): continue
				var b := Basis(Vector3.UP, yaw + PI * k).scaled(Vector3(size, size, size))
				var kind := what
				if _is_dead(q, 1.0):
					if kind in ["X-P06", "X-P09"] or (kind in ["X-P01", "X-P02", "X-P03", "X-P04"] and (int(q.x * 7) + int(q.y * 5)) % 3 == 0): continue
					if kind in ["X-P01", "X-P02", "X-P03", "X-P04"]: kind = DEAD
				if not put.has(kind): put[kind] = []
				put[kind].append(Transform3D(b, Vector3(q.x, _sim.height(q.x, q.y) - .05 - slope * .3, q.y)))
				if solid > 0: _sim.add_obstacle(q.x, q.y, solid)
				if what in ["X-P01", "X-P02", "X-P03", "X-P04", "X-P06"]: _cover(kind, put[kind][-1])
				if what in ["X-P01", "X-P02", "X-P03", "X-P04"]: _stamp(q, 2.6 * size, 3, .95)
				elif solid > .5: _stamp(q, 1.5 * solid, 3, .7)
	for kind in put: _scatter(kind, put[kind])
	_litter(put)
	_far_woods(rng, woods)

## Broken stones and low plants in the lee of every boulder, to look at only: nobody stumbles over them.
func _litter(put: Dictionary) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 23
	var bits := {"X-P08": [], "X-P09": []}
	for id: String in ["X-P07", "X-P08"]:
		for t: Transform3D in put.get(id, []):
			var size := t.basis.get_scale().x
			if size < .55: continue
			var lee := rng.randf() * TAU # most of it lies on one side
			for i in rng.randi_range(3, 7):
				var stone := i < 4; var a := lee + rng.randfn(0.0, .8); var far := size * rng.randf_range(1.3, 1.7) + absf(rng.randfn(0.0, .9))
				var p := Vector2(t.origin.x + cos(a) * far, t.origin.z + sin(a) * far)
				if p.x < 2 or p.y < 2 or p.x > _size - 2 or p.y > _size - 2: continue
				var y := _sim.height(p.x, p.y)
				if y < (.3 if stone else 2.2) or _masked(p, 0) > .2 or _in_castle(p, 3) or _built(p, y) or not stone and _is_dead(p, 1.0): continue
				var s := rng.randf_range(.13, .42) * minf(size, 1.3) if stone else rng.randf_range(.6, 1.1)
				bits["X-P08" if stone else "X-P09"].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * (.8 if stone else 1.0), s)), Vector3(p.x, y - .04, p.y)))
	for id: String in bits: _scatter(id, bits[id], false, false, 70.0)

## The trunk and crown of a plant for the arrows, where they are drawn.
func _cover(id: String, t: Transform3D, only_leaves := false) -> void:
	if not _sim.has_method("add_cover"): return
	if not _shapes.has(id): _shapes[id] = _shape_of(id)
	var size := t.basis.get_scale().x
	for s: Array in _shapes[id]:
		if only_leaves and not s[3]: continue
		_sim.add_cover(t * (s[0] as Vector3), s[1] * size, s[2] * size, s[3])

## Rounds of a plant in its own measure: [middle, radius, half height, is it leaves]. The trunk is cut at three heights, a little inside the leaves' box.
func _shape_of(id: String) -> Array:
	var out: Array = []; var bark: Array = []; var leaves := PackedVector3Array()
	var mesh: ArrayMesh = (_kit.dead_tree() if id == DEAD else _kit.levels(id))[0]
	for i in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(i); var m := mesh.surface_get_material(i) as ShaderMaterial
		if m and m.shader.resource_path.ends_with("foliage.gdshader"): leaves.append_array(a[Mesh.ARRAY_VERTEX])
		else: bark.append([a[Mesh.ARRAY_VERTEX], a[Mesh.ARRAY_INDEX]])
	if id != "X-P06":
		for k in 3:
			var h := 1.0 + 1.8 * k; var cut: Array[Vector2] = []; var mid := Vector2.ZERO
			for s: Array in bark:
				var v: PackedVector3Array = s[0]; var idx: PackedInt32Array = s[1]
				for f in range(0, idx.size(), 3):
					for e in 3:
						var p := v[idx[f + e]]; var q := v[idx[f + (e + 1) % 3]]
						if (p.y - h) * (q.y - h) < 0:
							var c := p.lerp(q, (h - p.y) / (q.y - p.y)); cut.append(Vector2(c.x, c.z)); mid += cut[-1]
			if cut.size() < 3: continue
			mid /= cut.size()
			var far: Array = cut.map(func(c: Vector2) -> float: return c.distance_to(mid))
			far.sort()
			out.append([Vector3(mid.x, h - (.5 if k == 0 else 0.0), mid.y), minf(far[far.size() / 2], .32 if k == 0 else .22), 1.4 if k == 0 else .9, false]) # low branches must not fatten it
	if not leaves.is_empty():
		var box := AABB(leaves[0], Vector3.ZERO)
		for p in leaves: box = box.expand(p)
		out.append([box.get_center(), (box.size.x + box.size.z) * .2, box.size.y * .4, true])
	return out

## Woods on the hills beyond the edge, so the world does not end with the map. Far detail only.
func _far_woods(rng: RandomNumberGenerator, woods: FastNoiseLite) -> void:
	var noise := (_maps.noise_map as ImageTexture).get_image()
	var at := func(p: Vector2, scale: float) -> float: return noise.get_pixel(posmod(int(p.x / scale * 256), 256), posmod(int(p.y / scale * 256), 256)).r
	var put := {}
	var gap := 11.0; var reach := 300.0; var n := int((_size + 2 * reach) / gap)
	for iz in n:
		for ix in n:
			var p := Vector2(ix + rng.randf(), iz + rng.randf()) * gap - Vector2(reach, reach)
			var d := Vector2(maxf(maxf(-p.x, p.x - _size), 0), maxf(maxf(-p.y, p.y - _size), 0)).length()
			if d < 1 or woods.get_noise_2dv(p) < -.12 or rng.randf() < .25: continue
			var y := _sim.height(p.x, p.y)
			if y < 3: continue
			# Same sum as ground_height() in world.gdshaderinc.
			y += smoothstep(.5, 30, y) * _beyond(noise, p, d)
			if y > 120: continue # bare rock and snow above the woods
			var id: String = "X-P03" if rng.randf() < .6 else "X-P02"
			var s := rng.randf_range(1.3, 2.3)
			if _is_dead(p, 1.15 + rng.randf() * .55): id = DEAD; y += .7
			if not put.has(id): put[id] = []
			put[id].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s, s)), Vector3(p.x, y - .8, p.y)))
	for id in put: _scatter(id, put[id], true)

## Same sum as mountains() in mountains.gdshaderinc.
func _beyond(noise: Image, p: Vector2, d: float) -> float:
	var at := func(scale: float, k: int) -> float: return 1.0 - absf(noise.get_pixel(posmod(int(p.x / scale * 256), 256), posmod(int(p.y / scale * 256), 256))[k] * 2.0 - 1.0)
	var massif := .2 + 1.1 * smoothstep(.35, .68, noise.get_pixel(posmod(int((p.x / 2900 + .37) * 256), 256), posmod(int((p.y / 2900 + .37) * 256), 256)).r)
	var a: float = at.call(1500.0, 0); var b: float = at.call(1000.0, 1); var c: float = at.call(420.0, 2)
	return smoothstep(0, 160, d) * (10 + .04 * d) + smoothstep(30, 320, d) * lerpf(150, 240, smoothstep(600, 3000, _size)) * (massif * a * a * a * (.35 + .8 * b * b) + .09 * c * a)

## Puts one kind of plant in chunks, each with its detail levels.
func _scatter(id: String, all: Array, far := false, crown := false, close := 0.0) -> void:
	var levels := _kit.dead_tree() if id == DEAD else (_kit.crowns(id) if crown else _kit.levels(id)); var side := 256.0 if far else (64.0 if _size < 700 else (96.0 if _size < 1500 else 128.0))
	if far: levels = [levels[-1]]
	if id in ["X-P07", "X-P08"]: # boulders are of the rock of this land, like the cliffs
		if not _rock: _rock = _ground_material("stone", {"grain": 7.0, "tone": .6})
		for i in levels[0].get_surface_count(): levels[0].surface_set_material(i, _rock)
	var chunks := {}
	for t: Transform3D in all:
		var key := Vector2i(floori(t.origin.x / side), floori(t.origin.z / side))
		if not chunks.has(key): chunks[key] = []
		chunks[key].append(t)
	# Far away one group stands for 4 by 4 of them: the same trees in far fewer draws. Near by it gives way to its parts.
	var wide := {}; var big := side * 4
	if levels.size() == 3 and not far and _size > 700:
		for t: Transform3D in all: wide.get_or_add(Vector2i(floori(t.origin.x / big), floori(t.origin.z / big)), []).append(t)
		for key in wide:
			var at := Vector3((key.x + .5) * big, 0, (key.y + .5) * big); var n := _group(levels[2], wide[key], at)
			_wide.append([n, side]); wide[key] = n
	for key in chunks:
		var at := Vector3((key.x + .5) * side, 0, (key.y + .5) * side)
		for lod in levels.size():
			var n := _group(levels[lod], chunks[key], at)
			if wide and lod == 2: n.visibility_parent = n.get_path_to(wide[Vector2i(floori(key.x / 4.0), floori(key.y / 4.0))])
			if levels.size() == 3:
				_trees.append([n, lod])
				if lod == 1:
					var s := n.duplicate() as MultiMeshInstance3D; s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
					add_child(s); _shadows.append(s)
			elif not far:
				if close > 0.0: n.visibility_range_end = close + side / 2; litter.append(n); continue
				n.visibility_range_end = 90.0 + side / 2 if id == "X-P09" else ((110.0 if wild.get("trees", []) else 200.0) if id == "X-P06" else (600.0 if id == DEAD else 320.0))
				if id != "X-P09" and not (id == "X-P06" and wild.get("trees", [])): n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON # a forest has too many bushes for shadows

func _group(mesh: Mesh, all: Array, at: Vector3) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = all.size()
	for i in mm.instance_count: mm.set_instance_transform(i, (all[i] as Transform3D).translated(-at))
	var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.position = at; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	return n

# --- Castles ---

const DEAD := "N-B17"
const LAND := 480.0 # how far a people changes the ground around its castle
const DEAD_LAND := LAND # nothing lives this near to a castle of the Necropolis

func _is_dead(p: Vector2, more: float) -> bool:
	for k in _keeps:
		if k.race == 2 and p.distance_to(Vector2(k.centre.x, k.centre.z)) < DEAD_LAND * more: return true
	return false

## How far a people's land reaches over its half of the map.
const REACH := 800.0

func _in_castle(p: Vector2, more: float) -> bool:
	for k in _keeps:
		if maxf(absf(p.x - k.centre.x), absf(p.y - k.centre.z)) < k.half + more: return true
	return false

func _castle(_places: Dictionary) -> void:
	add_child(_castles); _castles.build(_sim, _opts.get("races", ["human", "human"]))
	var rng := RandomNumberGenerator.new(); rng.seed = int(_opts.get("seed", 1)) + 5
	for k: Dictionary in _keeps:
		if k.race == 2: _red_mist(k, rng)
		if k.race == 1: _wonders(k, rng)
	_crowns(rng)
	for p: Dictionary in _sim.castle_pieces():
		var turn := Basis(Vector3.UP, deg_to_rad(p.yaw))
		if p.id == "B17" and _keeps[p.castle].race == 2: _cover(DEAD, Transform3D(turn * Basis.from_scale(p.scale), p.pos))
		if p.id in ["B11", "B12", "B18", "B20"]: _stamp(Vector2(p.pos.x, p.pos.z), 5.5, 3, .55)
		if p.gate >= 0: # fires on both sides of every gate
			for s in [-1, 1]:
				for z in [13.0, -7.0]:
					var q: Vector3 = p.pos + turn * Vector3(6.0 * s, 0, z); q.y = _sim.height(q.x, q.z); _torch(q)

## Leaves of the giant trees: whole crowns of the common trees sit on the tips of their branches.
func _crowns(rng: RandomNumberGenerator) -> void:
	var put := {}
	for p: Dictionary in _sim.castle_pieces():
		var about: Dictionary = CastleView.meta().get("E-" + p.id, {})
		if not about.has("tips") or _keeps[p.castle].race != 1: continue
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(p.yaw)) * Basis.from_scale(p.scale), p.pos)
		var kinds := ["X-P01", "X-P02"]
		for tip: Array in about.tips:
			var s: float = tip[3] * rng.randf_range(.27, .35)
			var id: String = kinds[int(rng.randf() < .3)]
			if not put.has(id): put[id] = []
			var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-.25, .25))
			put[id].append(Transform3D(b.scaled(Vector3(s, s * .8, s)), t * Vector3(tip[0], tip[1], tip[2]) - Vector3(0, s * 3.2, 0)))
			_cover(id, put[id][-1], true)
	for id in put: _scatter(id, put[id], false, true)

## Low mist of a colour around a castle, or lights in the air (smoke 0), in one draw call.
func _haze(k: Dictionary, rng: RandomNumberGenerator, n: int, colour: Vector3, smoke: float, strength: float, wide: Vector2, high: Vector2, up: Vector2, near: float) -> void:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/glow.gdshader"); m.render_priority = 1; _mists.append(m)
	for v in [["smoke", smoke], ["strength", strength], ["colour", colour], ["noise_map", _maps.noise_map]]: m.set_shader_parameter(v[0], v[1])
	var all := MultiMesh.new(); all.transform_format = MultiMesh.TRANSFORM_3D; all.mesh = QuadMesh.new(); all.instance_count = n
	for i in n:
		var a := rng.randf() * TAU; var r := rng.randf_range(near, LAND * .92)
		var p := Vector3(k.centre.x + sin(a) * r, 0, k.centre.z + cos(a) * r); p.y = _sim.height(p.x, p.z) + rng.randf_range(up.x, up.y)
		all.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(rng.randf_range(wide.x, wide.y), rng.randf_range(high.x, high.y), 1)), p))
	var node := MultiMeshInstance3D.new(); node.multimesh = all; node.material_override = m; node.extra_cull_margin = 30; node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node); _extras.append(node)

## Silver mist and pale lights in the air of the Elves.
func _wonders(k: Dictionary, rng: RandomNumberGenerator) -> void:
	_haze(k, rng, 60, Vector3(.10, .26, .30), 2.0, .30, Vector2(30, 60), Vector2(4, 8), Vector2(2, 2.6), 60)
	_haze(k, rng, 700, Vector3(.25, .75, .95), 0.0, .8, Vector2(.7, 1.6), Vector2(.7, 1.6), Vector2(1, 9), 30)
	_haze(k, rng, 350, Vector3(1.0, .70, .25), 0.0, .8, Vector2(.6, 1.3), Vector2(.6, 1.3), Vector2(1, 14), 30)

## Low mist, red and sickly green, between the graves and a glow behind the castle of the Necropolis.
func _red_mist(k: Dictionary, rng: RandomNumberGenerator) -> void:
	_haze(k, rng, 45, Vector3(.40, .055, .045), 2.0, .44, Vector2(30, 60), Vector2(5, 9), Vector2(2, 2.6), 100)
	_haze(k, rng, 75, Vector3(.10, .24, .06), 2.0, .44, Vector2(30, 60), Vector2(5, 9), Vector2(2, 2.6), 100)
	# Light from the red windows on stone, graves and mist.
	var turn := Basis(Vector3.UP, atan2(k.front.x, k.front.y))
	for q in [Vector3(0, 9, 8), Vector3(-25, 11, 6), Vector3(24, 10, 6), Vector3(-13, 50, -4), Vector3(8, 34, 0), Vector3(0, 9, -42), Vector3(58, 3, 34), Vector3(-58, 3, 34), Vector3(60, 3, -52), Vector3(-60, 3, -52), Vector3(30, 3, 66), Vector3(-30, 3, 66)]:
		var p: Vector3 = k.centre + turn * q; p.y = _sim.height(p.x, p.z) + q.y
		var l := OmniLight3D.new(); l.position = p; l.light_color = Color(1, .10, .05); l.light_energy = 7.0; l.omni_range = 46; l.omni_attenuation = 1.1; l.light_specular = .4
		l.distance_fade_enabled = true; l.distance_fade_begin = 260; l.distance_fade_length = 60; add_child(l)

# --- Camps ---

func _lamp(p: Vector3) -> void:
	var l := OmniLight3D.new(); l.position = p; l.light_color = Color(1, .58, .24); l.omni_range = LAMP_WIDE; l.omni_attenuation = LAMP_FALL
	l.distance_fade_enabled = true; l.distance_fade_begin = 130; l.distance_fade_length = 40
	add_child(l); _lamps.append(l)
	_card(p - Vector3(0, .75, 0), 6.0, 6.0, _halo); _card(p + Vector3(0, 2.6, 0), 2.6, 6.5, _smoke)

func _card(p: Vector3, w: float, h: float, m: Material) -> void:
	var n := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(w, h); n.mesh = q; n.material_override = m; n.position = p
	n.extra_cull_margin = 2.0; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.visibility_range_end = 260
	add_child(n); _extras.append(n)

func _torch(p: Vector3) -> void:
	for k in 2:
		var m := MeshInstance3D.new(); m.mesh = _kit.flame() if k else _kit.torch(); m.position = p + Vector3(0, 2.05 * k, 0); m.scale = Vector3.ONE * (.75 if k else 1.0)
		m.visibility_range_end = 420; add_child(m); _extras.append(m)
	_lamp(p + Vector3(0, 2.6, 0))

## Two fires beside every flag, so that it can be found in the dark.
func _watch_fires(f: Vector3) -> void:
	for s in [-1, 1]:
		var p := f + Vector3(4.5 * s, 0, 4.5 * s); p.y = _sim.height(p.x, p.z)
		for mesh: Mesh in [_kit.campfire(), _kit.flame()]:
			var m := MeshInstance3D.new(); m.mesh = mesh; m.position = p; m.visibility_range_end = 420; add_child(m)
		_sim.add_obstacle(p.x, p.z, .6); _lamp(p + Vector3(0, 1.5, 0))

var camps: CampBreak
## A tent or the like that a strong blow breaks.
func strikable(node: Node3D, solid := 1.5) -> void:
	if not camps: camps = CampBreak.new(_sim); add_child(camps)
	camps.add(node, solid)
func _camp(team: int, base: Vector3, enemy: Vector3) -> void:
	if not camps: camps = CampBreak.new(_sim); add_child(camps)
	var back := Vector3(base.x - enemy.x, 0, base.z - enemy.z).normalized(); var side := Vector3(-back.z, 0, back.x)
	var rng := RandomNumberGenerator.new(); rng.seed = 40 # both camps are the same
	var put := func(mesh: Mesh, along: float, across: float, turn: float, solid := 0.0, scale := 1.0) -> void:
		var p := base + back * along + side * across; p.y = _sim.height(p.x, p.z)
		var m := MeshInstance3D.new(); m.mesh = mesh; m.position = p
		m.rotation.y = atan2(-back.x, -back.z) + turn; m.scale = Vector3.ONE * scale
		m.visibility_range_end = 420
		add_child(m)
		if solid > 0: _sim.add_obstacle(p.x, p.z, solid)
		camps.add(m, solid)
		if solid > .4: _stamp(Vector2(p.x, p.z), solid * 1.75 if solid > 1.5 else solid * 2.2, 3, .9)
	# Tents stand in an arc at the back and face the middle; the front stays open.
	var big := _kit.pavilion(team); var small := _kit.tent(team)
	put.call(big, 24.0, 0.0, 0.0, 2.7, 1.25)
	for s in [-1, 1]:
		put.call(small, 24.5, 9.0 * s, -.35 * s, 2.0); put.call(small, 21.0, 16.0 * s, -.65 * s, 2.0)
		put.call(big, 14.5, 22.5 * s, -1.0 * s, 2.7); put.call(small, 6.5, 26.0 * s, -1.3 * s, 2.0)
	var cloth := _kit.banner(team)
	for s in [-1, 1]:
		put.call(cloth, -24.0, 11.0 * s, 0.0, .15); put.call(cloth, 19.5, 5.0 * s, 0.0, .15); put.call(cloth, -8.0, 28.0 * s, 0.0, .15)
	var stake := _kit.stakes()
	for k in 25:
		var a := (k - 12) * .105
		put.call(stake, cos(a) * 34.0, sin(a) * 34.0, PI - a, .75)
	put.call(_kit.campfire(), 13.0, 6.0, 0.0, .6); put.call(_kit.flame(), 13.0, 6.0, 0.0)
	put.call(_kit.campfire(), 12.0, -9.0, 0.0, .6); put.call(_kit.flame(), 12.0, -9.0, 0.0)
	for o: Vector2 in [Vector2(13, 6), Vector2(12, -9)]:
		var p := base + back * o.x + side * o.y; _lamp(Vector3(p.x, _sim.height(p.x, p.z) + 1.5, p.z))
	for s in [-1, 1]:
		var p: Vector3 = base - back * 21.0 + side * 13.5 * s; p.y = _sim.height(p.x, p.z); _torch(p)
	var goods := {}
	for id in ["X-P11", "X-P12", "X-P13", "X-P14", "X-P16", "X-P17"]: goods[id] = _kit.levels(id)[0]
	put.call(goods["X-P14"], 17.0, 9.5, .5, 1.4, 1.2)
	put.call(goods["X-P16"], 17.0, -5.0, .4, .5, 1.1)
	for s in [-1, 1]:
		put.call(goods["X-P13"], 9.5, 21.0 * s, -1.4 * s, .7, 1.2); put.call(goods["X-P13"], 12.0, 17.5 * s, -1.1 * s, .7, 1.2)
		put.call(goods["X-P17"], -3.0, 25.0 * s, -1.5 * s, .4, 1.1); put.call(goods["X-P17"], -6.0, 24.0 * s, -1.5 * s, .4, 1.1)
		for k in 5:
			var o := Vector2(20.0 - rng.randf() * 3, (4.0 + 1.0 * k + rng.randf()) * s)
			put.call(goods["X-P11" if k % 2 else "X-P12"], o.x + 1.0, o.y, rng.randf() * TAU, .45, 1.1)

## Looks once around inside every castle in a small hidden picture: the card prepares what is drawn there now, not when the player walks in.
func warm() -> void:
	if classic or DisplayServer.get_name() == "headless": return
	var screen := SubViewport.new(); screen.size = Vector2i(320, 180); screen.msaa_3d = get_viewport().msaa_3d; screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(screen)
	var cam := Camera3D.new(); cam.far = 4000; cam.fov = 90; screen.add_child(cam); cam.make_current()
	var puff := CastleView.new(); add_child(puff) # and the dust of a falling wall
	for k: Dictionary in _keeps:
		for piece: Dictionary in _sim.castle_pieces().filter(func(p: Dictionary) -> bool: return p.castle == _keeps.find(k) and p.id == "B10"):
			for up: float in [2.0, 14.0, 30.0]:
				for i in 4:
					cam.position = piece.pos + Vector3(0, up, 0); cam.rotation = Vector3(-.15, i * PI / 2, 0)
					if puff.get_child_count() == 0: puff._dust(cam.position - cam.basis.z * 6.0, [1, 1, 1])
					await get_tree().process_frame
	screen.queue_free(); puff.queue_free()
