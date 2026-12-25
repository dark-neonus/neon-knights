class_name WeatherPresets
## Everything that makes a weather's look. A weather lists only what differs from BASE; numbers, colours and vectors blend when it changes.
const BASE := {
	# light: sun colour, energy, height in degrees; ahead: 1 = stands in front of our camp
	sun = Color(1, .83, .60), sun_energy = 1.75, sun_height = 36.0, sun_yaw = -1.0, ahead = 0.0, ambient = .46,
	# sky; crisp: width of cloud edges; disc: visible sun or moon
	zenith = Color(.085, .235, .50), horizon = Color(.60, .66, .66), cloud_light = Color(1, .97, .92), cloud_dark = Color(.50, .57, .66), cover = .5, crisp = .07,
	glow = Color(1, .70, .38), disc = Color(1, .8, .5, 0),
	# fog as seen on the screen; air: density, start; most: upper limit; mist: density, height; gust: how fast it drifts
	fog = Color("a9c4de"), air = Vector2(.0011, 40), most = .35, fog_sky = .25, sun_fog = Color(0, 0, 0), mist = Vector2(0, 6), mist_noise = 0.0, gust = 0.0,
	saturation = 1.0, contrast = 1.10, vignette = .10, grain = .010, cool = Color(.97, .99, 1.05), warm = Color(1.03, 1.0, .96),
	# ground, plants and water
	shade = .34, wet = 0.0, puddles = 0.0, splash = 0.0, snow = 0.0, drift = 0.0, autumn = 0.0, tips = 0.0, sparkle = 0.0, trunk_dark = 0.0,
	# fires
	lamps = 0.0, halo = 0.0, smoke = 0.0,
}
const WEATHER := {
	# Sunny: bright, warm, colourful.
	"W01": {cover = .66, cloud_light = Color(1.35, 1.30, 1.22), tips = 1.0, sparkle = 1.0, shade = .42, smoke = .12},
	# Gloomy: mist in front of the hills, campfires visible.
	"W02": {sun = Color(.84, .86, .88), sun_energy = .62, sun_height = 52.0, ambient = .85, zenith = Color(.235, .265, .30), horizon = Color(.46, .48, .49),
		cloud_light = Color(.66, .67, .66), cloud_dark = Color(.16, .18, .205), cover = .95, crisp = .16, glow = Color(.10, .10, .09), shade = .12,
		fog = Color("aab0b4"), air = Vector2(.0021, 45), most = .70, fog_sky = .55, mist = Vector2(.0110, 5), mist_noise = .7, saturation = .84, vignette = .22, grain = .014,
		lamps = .7, halo = .8, smoke = .40},
	# Heavy rain: cool and dark, but readable.
	"W03": {sun = Color(.66, .74, .86), sun_energy = .36, sun_height = 55.0, ambient = .95, zenith = Color(.13, .15, .18), horizon = Color(.29, .32, .35),
		cloud_light = Color(.40, .43, .46), cloud_dark = Color(.085, .10, .125), cover = 1.0, crisp = .16, glow = Color(.03, .03, .04), shade = 0.0,
		fog = Color("636a73"), air = Vector2(.0050, 30), most = .75, fog_sky = .60, mist = Vector2(.0060, 6), mist_noise = .4, saturation = .84, vignette = .28, grain = .014, cool = Color(.93, .99, 1.08),
		wet = 1.0, puddles = .55, splash = 1.0, trunk_dark = .2, lamps = 1.3, halo = 1.3, smoke = .15, storm = true,
		fall = {count = 11000, box = Vector3(32, 20, 32), fall = Vector3(2.5, -18, 1.2), card = Vector2(.010, .75), swirl = 0.0, mixed = .35, colour = Color(.62, .68, .76, .34)}},
	# Heavy snow: white, with soft blue shadows.
	"W04": {sun = Color(1, .95, .88), sun_energy = .95, sun_height = 38.0, ambient = .50, zenith = Color(.36, .42, .52), horizon = Color(.66, .70, .75),
		cloud_light = Color(.88, .90, .93), cloud_dark = Color(.34, .39, .46), cover = .95, crisp = .16, glow = Color(.10, .10, .10), shade = .18,
		fog = Color("c8d1db"), air = Vector2(.0042, 45), most = .55, fog_sky = .50, vignette = .08, contrast = 1.22, cool = Color(.86, .95, 1.12), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = .25, halo = .45, smoke = .25,
		fall = {count = 8000, box = Vector3(30, 16, 30), fall = Vector3(.8, -1.9, .4), card = Vector2(.050, .050), swirl = .35, mixed = 1.0, colour = Color(1.5, 1.5, 1.55, .95)}},
	# Blizzard: gusts of pale fog, snow blown along the ground.
	"W05": {sun = Color(.76, .84, 1), sun_energy = .34, sun_height = 35.0, ambient = .86, zenith = Color(.42, .47, .545), horizon = Color(.56, .61, .67),
		cloud_light = Color(.64, .68, .74), cloud_dark = Color(.38, .43, .50), cover = 1.0, crisp = .2, glow = Color(.02, .02, .02), shade = 0.0,
		fog = Color("becbd8"), air = Vector2(.0135, 14), most = .85, fog_sky = .80, mist = Vector2(.018, 4), mist_noise = 1.0, gust = 1.0, vignette = .16, cool = Color(.97, 1, 1.04), warm = Color(1, 1, 1),
		snow = 1.0, drift = .8, trunk_dark = .4, lamps = 1.0, halo = 1.5, smoke = 0.0,
		fall = {count = 14000, box = Vector3(30, 16, 30), fall = Vector3(14, -4.0, 5), card = Vector2(.020, .34), swirl = .5, mixed = .8, colour = Color(1.6, 1.65, 1.7, .62)}},
	# Stormy dusk: amber sun behind heavy cloud, puddles, torches.
	"W06": {sun = Color(1, .60, .28), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.075, .063, .054), horizon = Color(.20, .165, .125),
		cloud_light = Color(.30, .235, .175), cloud_dark = Color(.060, .050, .044), cover = 1.0, crisp = .16, glow = Color(.62, .30, .10), disc = Color(2.2, 1.35, .62, .95), shade = 0.0,
		fog = Color("534f47"), air = Vector2(.0062, 26), most = .93, fog_sky = .75, sun_fog = Color(.16, .075, .022), mist = Vector2(.0280, 4.5), mist_noise = .75,
		saturation = .40, contrast = 1.14, vignette = .55, grain = .030, cool = Color(.98, .98, 1.02), warm = Color(1.10, 1.0, .86),
		wet = 1.0, puddles = .02, trunk_dark = .4, lamps = 1.3, halo = 1.5, smoke = .20, storm = true},
	# Grey autumn: pale, sickly light and rust leaves.
	"W07": {sun = Color(.95, .92, .74), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.13, .132, .118), horizon = Color(.33, .33, .29),
		cloud_light = Color(.42, .42, .365), cloud_dark = Color(.10, .102, .093), cover = 1.0, crisp = .16, glow = Color(.24, .23, .15), disc = Color(1.35, 1.28, .95, .9), shade = .10,
		fog = Color("7b7b73"), air = Vector2(.0058, 26), most = .93, fog_sky = .75, sun_fog = Color(.055, .052, .033), mist = Vector2(.0260, 4.5), mist_noise = .75,
		saturation = .42, contrast = 1.14, vignette = .45, grain = .026, cool = Color(.98, 1.0, .98), warm = Color(1.02, 1.0, .92),
		wet = .9, puddles = .02, autumn = 1.0, trunk_dark = .35, lamps = .35, halo = .6, smoke = .20},
	# Winter night: moonlight on nearly neutral snow, torches the only warm light.
	"W08": {sun = Color(.74, .84, 1), sun_energy = .55, sun_height = 19.0, ahead = 1.0, ambient = .85, zenith = Color(.032, .038, .052), horizon = Color(.095, .115, .145),
		cloud_light = Color(.165, .19, .225), cloud_dark = Color(.036, .043, .056), cover = 1.0, crisp = .16, glow = Color(.13, .17, .23), disc = Color(1.25, 1.5, 1.8, .95), shade = 0.0,
		fog = Color("373d45"), air = Vector2(.0060, 28), most = .90, fog_sky = .70, sun_fog = Color(.018, .026, .038), mist = Vector2(.0280, 4.5), mist_noise = .7,
		saturation = .30, contrast = 1.12, vignette = .55, grain = .028, cool = Color(.95, .98, 1.06), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = 1.8, halo = 1.5, smoke = .15,
		fall = {count = 2200, box = Vector3(30, 16, 30), fall = Vector3(.4, -1.1, .2), card = Vector2(.036, .036), swirl = .3, mixed = 1.0, colour = Color(.50, .54, .60, .7)}},
}

static func flat(id: String) -> Dictionary:
	var out := BASE.duplicate(); out.merge(WEATHER[id], true)
	return out

static func mixed(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var out := b.duplicate()
	for k in BASE: out[k] = lerp(a[k], b[k], t)
	return out
