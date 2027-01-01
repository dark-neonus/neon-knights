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
	shade = .34, wet = 0.0, puddles = 0.0, splash = 0.0, snow = 0.0, drift = 0.0, drift_tint = Color(.88, .91, .96), autumn = 0.0, tips = 0.0, sparkle = 0.0, trunk_dark = 0.0,
	# fires
	lamps = 0.0, halo = 0.0, smoke = 0.0,
	# share of clear sight that the weather leaves, 1 = clear; at night the hour counts too (battle.gd)
	sight = 1.0,
	# night sky: stars, northern lights, size of the sun or moon, how red the moon is
	stars = 0.0, aurora = 0.0, moon = 1.0, blood = 0.0,
	# share of the light around the sun or moon in the sky; 0 for a moment when one takes over from the other
	rise = 1.0,
	# wind: metres a second of the clouds and their shadows; patch: share of the ground in cloud shadow, -1 by the cover
	wind = 5.0, patch = -1.0,
	# dusk: how coloured dawn and evening are, -1 by the cover; lift: fog of the morning that goes by noon
	dusk = -1.0, lift = 0.0,
	# 1: the preset itself is the look of its night, or of its evening (set by `by_day`); night: how much night it is (set by `at_hour`)
	night_own = 0.0, dusk_own = 0.0, night = 0.0,
}
## Dust and pollen in the sunlight of dry, clear days: few, small, slow.
const DUST := {dust = true, count = 700, box = Vector3(24, 10, 24), fall = Vector3(.35, -.05, .15), card = Vector2(.016, .016), swirl = .45, mixed = 1.0, colour = Color(1.25, 1.10, .80, .55)}
const WEATHER := {
	# Sunny: bright, warm, colourful.
	"W01": {sun = Color(1, .77, .49), sun_energy = 2.35, sun_height = 29.0, ambient = .40, zenith = Color(.075, .19, .40), horizon = Color(.66, .64, .58),
		cover = .72, crisp = .11, cloud_light = Color(1.35, 1.22, 1.04), cloud_dark = Color(.36, .42, .52), glow = Color(1.1, .72, .36), disc = Color(1.8, 1.4, .9, .8),
		fog = Color("8fa6bd"), air = Vector2(.0019, 50), most = .62, fog_sky = .30, sun_fog = Color(.23, .145, .065), mist = Vector2(.0035, 7), mist_noise = .8,
		saturation = .88, contrast = 1.14, vignette = .20, cool = Color(.93, .98, 1.09), warm = Color(1.06, 1.0, .92), tips = .8, sparkle = 1.0, shade = .50, smoke = .16, fall = DUST},
	# Gloomy: mist in front of the hills, campfires visible.
	"W02": {wind = 3.0, sight = 0.8, sun = Color(.90, .88, .84), sun_energy = .80, sun_height = 40.0, ambient = .72, zenith = Color(.235, .265, .30), horizon = Color(.46, .48, .49),
		cloud_light = Color(.66, .67, .66), cloud_dark = Color(.16, .18, .205), cover = .95, crisp = .16, glow = Color(.10, .10, .09), shade = .12,
		fog = Color("aab0b4"), air = Vector2(.0021, 45), most = .70, fog_sky = .55, mist = Vector2(.0110, 5), mist_noise = .7, saturation = .84, vignette = .22, grain = .014,
		lamps = .7, halo = .8, smoke = .40},
	# Heavy rain: cool and dark, but readable.
	"W03": {wind = 8.0, sight = 0.6, sun = Color(.66, .74, .86), sun_energy = .36, sun_height = 55.0, ambient = .95, zenith = Color(.13, .15, .18), horizon = Color(.29, .32, .35),
		cloud_light = Color(.40, .43, .46), cloud_dark = Color(.085, .10, .125), cover = 1.0, crisp = .16, glow = Color(.03, .03, .04), shade = 0.0,
		fog = Color("636a73"), air = Vector2(.0050, 30), most = .75, fog_sky = .60, mist = Vector2(.0060, 6), mist_noise = .4, saturation = .84, vignette = .28, grain = .014, cool = Color(.93, .99, 1.08),
		wet = 1.0, puddles = .55, splash = 1.0, trunk_dark = .2, lamps = 1.3, halo = 1.3, smoke = .15,
		fall = {count = 11000, box = Vector3(32, 20, 32), fall = Vector3(2.5, -18, 1.2), card = Vector2(.010, .75), swirl = 0.0, mixed = .35, colour = Color(.62, .68, .76, .34)}},
	# Heavy snow: white, with soft blue shadows.
	"W04": {sight = 0.65, sun = Color(1, .95, .88), sun_energy = .95, sun_height = 38.0, ambient = .50, zenith = Color(.36, .42, .52), horizon = Color(.66, .70, .75),
		cloud_light = Color(.88, .90, .93), cloud_dark = Color(.34, .39, .46), cover = .95, crisp = .16, glow = Color(.10, .10, .10), shade = .18,
		fog = Color("c8d1db"), air = Vector2(.0042, 45), most = .55, fog_sky = .50, vignette = .08, contrast = 1.22, cool = Color(.86, .95, 1.12), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = .25, halo = .45, smoke = .25,
		fall = {count = 8000, box = Vector3(30, 16, 30), fall = Vector3(.8, -1.9, .4), card = Vector2(.050, .050), swirl = .35, mixed = 1.0, colour = Color(1.5, 1.5, 1.55, .95)}},
	# Blizzard: gusts of pale fog, snow blown along the ground.
	"W05": {wind = 24.0, dusk = .06, sight = 0.35, sun = Color(.76, .84, 1), sun_energy = .34, sun_height = 35.0, ambient = .86, zenith = Color(.42, .47, .545), horizon = Color(.56, .61, .67),
		cloud_light = Color(.64, .68, .74), cloud_dark = Color(.38, .43, .50), cover = 1.0, crisp = .2, glow = Color(.02, .02, .02), shade = 0.0,
		fog = Color("becbd8"), air = Vector2(.0135, 14), most = .85, fog_sky = .80, mist = Vector2(.018, 4), mist_noise = 1.0, gust = 1.0, vignette = .16, cool = Color(.97, 1, 1.04), warm = Color(1, 1, 1),
		snow = 1.0, drift = .8, trunk_dark = .4, lamps = 1.0, halo = 1.5, smoke = 0.0,
		fall = {count = 14000, box = Vector3(30, 16, 30), fall = Vector3(14, -4.0, 5), card = Vector2(.020, .34), swirl = .5, mixed = .8, colour = Color(1.6, 1.65, 1.7, .62)}},
	# Stormy dusk: amber sun behind heavy cloud, puddles, torches.
	"W06": {wind = 12.0, dusk = .7, sight = 0.45, sun = Color(1, .60, .28), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.075, .063, .054), horizon = Color(.20, .165, .125),
		cloud_light = Color(.30, .235, .175), cloud_dark = Color(.060, .050, .044), cover = 1.0, crisp = .16, glow = Color(.62, .30, .10), disc = Color(2.2, 1.35, .62, .95), shade = 0.0,
		fog = Color("534f47"), air = Vector2(.0062, 26), most = .93, fog_sky = .75, sun_fog = Color(.16, .075, .022), mist = Vector2(.0280, 4.5), mist_noise = .75,
		saturation = .40, contrast = 1.14, vignette = .55, grain = .030, cool = Color(.98, .98, 1.02), warm = Color(1.10, 1.0, .86),
		wet = 1.0, puddles = .02, trunk_dark = .4, lamps = 1.3, halo = 1.5, smoke = .20, storm = true},
	# Grey autumn: pale, sickly light and rust leaves.
	"W07": {sight = 0.65, sun = Color(.95, .92, .74), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.13, .132, .118), horizon = Color(.33, .33, .29),
		cloud_light = Color(.42, .42, .365), cloud_dark = Color(.10, .102, .093), cover = 1.0, crisp = .16, glow = Color(.24, .23, .15), disc = Color(1.35, 1.28, .95, .9), shade = .10,
		fog = Color("7b7b73"), air = Vector2(.0058, 26), most = .93, fog_sky = .75, sun_fog = Color(.055, .052, .033), mist = Vector2(.0260, 4.5), mist_noise = .75,
		saturation = .42, contrast = 1.14, vignette = .45, grain = .026, cool = Color(.98, 1.0, .98), warm = Color(1.02, 1.0, .92),
		wet = .9, puddles = .02, autumn = 1.0, trunk_dark = .35, lamps = .35, halo = .6, smoke = .20},
	# Winter night: moonlight on nearly neutral snow, torches the only warm light.
	"W08": {sight = 0.35, sun = Color(.74, .84, 1), sun_energy = .55, sun_height = 19.0, ahead = 1.0, ambient = .85, zenith = Color(.032, .038, .052), horizon = Color(.095, .115, .145),
		cloud_light = Color(.165, .19, .225), cloud_dark = Color(.036, .043, .056), cover = 1.0, crisp = .16, glow = Color(.13, .17, .23), disc = Color(1.25, 1.5, 1.8, .95), shade = 0.0,
		fog = Color("373d45"), air = Vector2(.0060, 28), most = .90, fog_sky = .70, sun_fog = Color(.018, .026, .038), mist = Vector2(.0280, 4.5), mist_noise = .7,
		saturation = .30, contrast = 1.12, vignette = .55, grain = .028, cool = Color(.95, .98, 1.06), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = 1.8, halo = 1.5, smoke = .15,
		fall = {count = 2200, box = Vector3(30, 16, 30), fall = Vector3(.4, -1.1, .2), card = Vector2(.036, .036), swirl = .3, mixed = 1.0, colour = Color(.50, .54, .60, .7)}},
	# Thunder at night: black clouds, rain, sudden light.
	"W09": {wind = 10.0, sight = 0.2, sun = Color(.55, .68, 1), sun_energy = .34, sun_height = 40.0, ambient = .95, zenith = Color(.020, .026, .040), horizon = Color(.060, .075, .100),
		cloud_light = Color(.125, .145, .185), cloud_dark = Color(.018, .022, .032), cover = 1.0, crisp = .16, glow = Color(.05, .07, .11), shade = 0.0,
		fog = Color("20262f"), air = Vector2(.0058, 28), most = .85, fog_sky = .60, mist = Vector2(.0120, 5), mist_noise = .6, saturation = .55, contrast = 1.14, vignette = .45, grain = .026, cool = Color(.92, .98, 1.10),
		wet = 1.0, puddles = .55, splash = 1.0, trunk_dark = .4, lamps = 1.9, halo = 1.5, smoke = .10, storm = true,
		fall = {count = 11000, box = Vector3(32, 20, 32), fall = Vector3(3.5, -19, 1.6), card = Vector2(.010, .80), swirl = 0.0, mixed = .35, colour = Color(.36, .43, .56, .30)}},
	# Blood moon: a clear night under a great red moon.
	"W10": {sight = 0.3, sun = Color(1, .36, .24), sun_energy = .60, sun_height = 17.0, ahead = 1.0, ambient = .95, zenith = Color(.030, .014, .020), horizon = Color(.170, .050, .040),
		cloud_light = Color(.20, .055, .042), cloud_dark = Color(.040, .016, .019), cover = .62, crisp = .13, glow = Color(.42, .085, .045), disc = Color(1.25, .20, .09, .97), moon = 2.0, blood = 1.0, shade = .10, stars = .7,
		fog = Color("3a2023"), air = Vector2(.0048, 30), most = .85, fog_sky = .55, sun_fog = Color(.085, .016, .010), mist = Vector2(.0200, 4.5), mist_noise = .75, saturation = .62, contrast = 1.14, vignette = .50, grain = .026,
		cool = Color(1.0, .95, .99), warm = Color(1.08, .97, .92), trunk_dark = .35, lamps = 1.5, halo = 1.2, smoke = .20},
	# Night fog: only the fires show the way.
	"W11": {wind = 1.0, sight = 0.2, sun = Color(.66, .78, .92), sun_energy = .26, sun_height = 42.0, ambient = 1.0, zenith = Color(.050, .060, .070), horizon = Color(.080, .095, .108),
		cloud_light = Color(.115, .135, .150), cloud_dark = Color(.045, .054, .064), cover = 1.0, crisp = .2, glow = Color(.05, .06, .07), shade = 0.0,
		fog = Color("333c42"), air = Vector2(.0260, 8), most = .97, fog_sky = .92, mist = Vector2(.0420, 6), mist_noise = .9, gust = .15, saturation = .45, vignette = .45, grain = .026,
		wet = .8, trunk_dark = .4, lamps = 2.0, halo = 2.0, smoke = .15},
	# Ash fall: the day goes dark, grey flakes sink from a brown sky.
	"W12": {wind = 3.0, dusk = .35, sight = 0.4, sun = Color(1, .62, .40), sun_energy = .34, sun_height = 26.0, ahead = 1.0, ambient = .82, zenith = Color(.085, .072, .066), horizon = Color(.250, .165, .115),
		cloud_light = Color(.29, .215, .170), cloud_dark = Color(.055, .046, .043), cover = 1.0, crisp = .18, glow = Color(.42, .15, .05), disc = Color(1.5, .42, .14, .85), shade = 0.0,
		fog = Color("5a4d45"), air = Vector2(.0074, 22), most = .92, fog_sky = .75, sun_fog = Color(.095, .034, .012), mist = Vector2(.0200, 5), mist_noise = .8, saturation = .34, contrast = 1.14, vignette = .45, grain = .030, warm = Color(1.07, 1.0, .90),
		snow = .22, trunk_dark = .6, lamps = 1.2, halo = 1.3, smoke = .40,
		fall = {count = 5200, box = Vector3(30, 16, 30), fall = Vector3(.9, -.9, .5), card = Vector2(.046, .034), swirl = .6, mixed = 1.0, colour = Color(.30, .28, .27, .85)}},
	# Northern lights: a still, clear night over the snow.
	"W13": {sight = 0.4, sun = Color(.62, .86, .92), sun_energy = .50, sun_height = 34.0, ambient = .95, zenith = Color(.012, .022, .046), horizon = Color(.040, .085, .105),
		cloud_light = Color(.080, .120, .150), cloud_dark = Color(.020, .032, .050), cover = .28, crisp = .14, glow = Color(.05, .09, .12), disc = Color(1.3, 1.55, 1.8, .95), shade = .10, stars = 1.0, aurora = 1.0,
		fog = Color("263a42"), air = Vector2(.0030, 45), most = .75, fog_sky = .25, mist = Vector2(.0110, 4), mist_noise = .6, saturation = .74, contrast = 1.12, vignette = .40, grain = .020, cool = Color(.92, 1.0, 1.08), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = 1.7, halo = 1.1, smoke = .15},
	# Clouds break at dusk: the last fire of the sun under heavy cloud.
	"W14": {wind = 9.0, patch = .5, dusk = 1.0, sight = 0.7, sun = Color(1, .50, .20), sun_energy = 1.15, sun_height = 9.0, ahead = 1.0, ambient = .66, zenith = Color(.070, .080, .125), horizon = Color(.74, .33, .13),
		cloud_light = Color(.86, .40, .20), cloud_dark = Color(.070, .060, .078), cover = .84, crisp = .12, glow = Color(1.05, .42, .12), disc = Color(2.3, 1.25, .50, .97), moon = 1.4, shade = .25,
		fog = Color("6b5148"), air = Vector2(.0038, 34), most = .85, fog_sky = .35, sun_fog = Color(.30, .115, .030), mist = Vector2(.0140, 5), mist_noise = .75, saturation = .74, contrast = 1.16, vignette = .42, grain = .020, cool = Color(.95, .97, 1.07), warm = Color(1.10, 1.0, .88),
		wet = .6, puddles = .15, trunk_dark = .3, lamps = 1.1, halo = 1.0, smoke = .25},
	# Sandstorm: a warm brown day, sand in the air and drifting over the ground.
	"W15": {wind = 20.0, sight = 0.35, sun = Color(1, .72, .42), sun_energy = 1.0, sun_height = 34.0, ambient = .80, zenith = Color(.30, .19, .10), horizon = Color(.68, .48, .26),
		cloud_light = Color(.78, .57, .33), cloud_dark = Color(.34, .22, .12), cover = .95, crisp = .22, glow = Color(.25, .14, .05), disc = Color(1.7, 1.1, .5, .7), shade = 0.0,
		fog = Color("b88d57"), air = Vector2(.0125, 12), most = .88, fog_sky = .80, sun_fog = Color(.12, .06, .015), mist = Vector2(.020, 5), mist_noise = 1.0, gust = 1.0,
		saturation = .82, contrast = 1.10, vignette = .30, grain = .030, cool = Color(1.02, .97, .92), warm = Color(1.12, 1.0, .84),
		drift = .65, drift_tint = Color(.74, .55, .30), smoke = 0.0,
		fall = {count = 12000, box = Vector3(30, 12, 30), fall = Vector3(15, -.9, 5), card = Vector2(.018, .26), swirl = .7, mixed = .85, colour = Color(.86, .62, .34, .55)}},
	# Racing clouds: a bright day, a strong wind, shadows that run over the land.
	"W16": {sun = Color(1, .86, .66), sun_energy = 2.15, ambient = .50, zenith = Color(.06, .21, .50), horizon = Color(.52, .66, .76),
		cover = .66, crisp = .05, cloud_light = Color(1.30, 1.30, 1.30), cloud_dark = Color(.25, .32, .46), glow = Color(.8, .62, .40), disc = Color(1.9, 1.6, 1.1, .9),
		fog = Color("9fbad6"), air = Vector2(.0010, 60), most = .30, gust = .5, wind = 26.0, patch = .5, dusk = 1.0, saturation = .96, vignette = .12, tips = .6, fall = DUST},
	# Far storm: dry here, a black wall on the horizon, lightning lights the land.
	"W17": {sight = 0.85, sun = Color(1, .84, .62), sun_energy = 1.05, ambient = .60, zenith = Color(.10, .17, .30), horizon = Color(.13, .15, .21),
		cloud_light = Color(.62, .60, .60), cloud_dark = Color(.035, .045, .075), cover = .80, crisp = .14, glow = Color(.30, .24, .20),
		fog = Color("495166"), air = Vector2(.0026, 60), most = .60, fog_sky = .35, mist = Vector2(.004, 5), mist_noise = .5, wind = 11.0, patch = .55, dusk = .45,
		saturation = .72, contrast = 1.16, vignette = .28, lamps = .4, halo = .5, storm = true, far = true, fall = DUST},
	# Morning fog: thick before the sun is high, gone by noon.
	"W18": {sight = 0.14, sun = Color(1, .90, .74), sun_energy = 1.3, ambient = .66, zenith = Color(.19, .28, .46), horizon = Color(.62, .64, .66),
		cover = .42, cloud_light = Color(.95, .93, .90), cloud_dark = Color(.42, .46, .54), glow = Color(.5, .34, .20),
		fog = Color("b4bcc4"), air = Vector2(.090, 7), most = .985, fog_sky = .97, mist = Vector2(.050, 8), mist_noise = .9, gust = .1, wind = 1.5, patch = 0.0, lift = .5, dusk = .7,
		saturation = .74, vignette = .22, wet = .5, lamps = .5, halo = 1.2},
	# Moonlit frost: a hard clear night, everything rimed and glittering.
	"W19": {sight = 0.5, sun = Color(.66, .80, 1), sun_energy = .78, ambient = 1.0, zenith = Color(.014, .024, .060), horizon = Color(.075, .120, .200),
		cloud_light = Color(.20, .26, .36), cloud_dark = Color(.030, .045, .075), cover = .36, crisp = .10, glow = Color(.12, .18, .30), disc = Color(1.5, 1.75, 2.1, 1.0), moon = 1.5, stars = 1.0,
		fog = Color("2b3a52"), air = Vector2(.0022, 50), most = .60, fog_sky = .20, mist = Vector2(.008, 3), mist_noise = .5, wind = 4.0, patch = .2, dusk = .8,
		saturation = .58, contrast = 1.14, vignette = .35, grain = .016, cool = Color(.90, .99, 1.14), snow = .45, sparkle = 1.0, trunk_dark = .35, lamps = 1.7, halo = 1.1, smoke = .1},
	# Ash storm: a gale full of ash and cinders, hardly a spear's cast to see.
	"W20": {sight = 0.2, sun = Color(1, .66, .46), sun_energy = .60, ambient = .80, zenith = Color(.12, .095, .085), horizon = Color(.23, .17, .13),
		cloud_light = Color(.27, .21, .17), cloud_dark = Color(.08, .065, .058), cover = 1.0, crisp = .2, glow = Color(.20, .08, .03),
		fog = Color("554941"), air = Vector2(.070, 8), most = .975, fog_sky = .95, mist = Vector2(.030, 6), mist_noise = 1.0, gust = 1.0, wind = 24.0, dusk = .1,
		saturation = .45, contrast = 1.12, vignette = .42, grain = .032, warm = Color(1.08, 1.0, .88), drift = .6, drift_tint = Color(.23, .20, .19), trunk_dark = .5, lamps = 1.6, halo = 1.8,
		fall = {count = 14000, box = Vector3(30, 14, 30), fall = Vector3(14, -1.6, 5), card = Vector2(.024, .20), swirl = .8, mixed = .9, colour = Color(.30, .26, .24, .8)}},
	# Moonless night: low cloud, no moon, no stars. Black on purpose: only fires, torches and lamps show anything, and only near them.
	"W21": {sight = 0.2, sun = Color(.50, .60, .85), sun_energy = .04, ambient = .26, zenith = Color(.004, .005, .009), horizon = Color(.010, .013, .020),
		cloud_light = Color(.012, .015, .022), cloud_dark = Color(.003, .004, .007), cover = 1.0, crisp = .2, glow = Color(0, 0, 0), shade = .0,
		fog = Color("07090d"), air = Vector2(.040, 14), most = .95, fog_sky = .9, mist = Vector2(.010, 5), mist_noise = .5, wind = 3.0, dusk = .15,
		saturation = .50, contrast = 1.10, vignette = .50, grain = .022, trunk_dark = .4, lamps = 2.4, halo = 2.2, smoke = .1},
}
static func flat(id: String) -> Dictionary:
	var out := BASE.duplicate(); out.merge(WEATHER[id], true)
	return out

static func mixed(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var out := b.duplicate()
	for k in BASE: out[k] = lerp(a[k], b[k], t)
	return out

const DAY := 720.0 # seconds from midnight to midnight
const SET := -.2588 # cosine at sunrise and sunset: the sun is up from 05:30 to 19:30

## The hour of the day after so many seconds of a battle that began at `start`.
static func hour_of(seconds: float, start := 9.0) -> float: return fposmod(start + seconds * 24.0 / DAY, 24.0)
## Height of the sun by the hour, -1 to 1.
static func sun_at(hour: float) -> float:
	var c := cos((hour - 12.5) * PI / 12.0)
	return (c - SET) / (1.0 - SET if c > SET else 1.0 + SET)
## How much night it is: a long twilight from a little before sunset to well after.
static func night_at(hour: float) -> float: return smoothstep(.10, -.32, sun_at(hour))
const NIGHT_LIFT := 1.5 # overcast nights are dim, not black; the moonless W21 stays black (its ambient counts this in)
## The hour a weather is chosen with.
const HOURS := {"W01": 7.5, "W02": 8.0, "W03": 16.5, "W04": 8.0, "W05": 16.5, "W06": 19.0, "W07": 16.5, "W08": 23.0, "W09": 17.0, "W10": 0.0, "W11": 1.0, "W12": 16.5, "W13": 0.0, "W14": 19.0, "W15": 17.0, "W16": 17.0, "W17": 17.0, "W18": 7.0, "W19": 8.0, "W20": 17.0, "W21": 0.0} # low sun, morning or evening, is the usual hour by day
static func default_hour(id: String) -> float: return HOURS.get(id, 10.0)
## The weathers the player chooses from, one plain name each. The others above are what some of them look like at night or at dusk.
const LIST := [["W01", "Clear"], ["W02", "Cloudy"], ["W16", "Racing clouds"], ["W03", "Rain"], ["W09", "Thunderstorm"], ["W18", "Fog"], ["W04", "Snow"], ["W05", "Blizzard"],
	["W19", "Frost"], ["W07", "Autumn"], ["W12", "Ash fall"], ["W20", "Ash storm"], ["W15", "Sandstorm"]]
const NIGHT := {"W02": "W21", "W04": "W08", "W18": "W11"} # weather -> its night look
const EVENING_LOOK := {"W02": "W14", "W09": "W06"} # weather -> its dawn and dusk look
## Special nights that may be chosen beside the weather; they show only when it is night.
const SKIES := {"blood": "W10", "aurora": "W13"}
## Ids of older options and saves -> weather, hour, special night.
const MERGED := {"W06": ["W09", 19.0, ""], "W08": ["W04", 23.0, ""], "W10": ["W01", 0.0, "blood"], "W11": ["W18", 1.0, ""], "W13": ["W04", 0.0, "aurora"], "W14": ["W02", 19.0, ""], "W17": ["W09", 17.0, ""], "W21": ["W02", 0.0, ""]}

## Turns an old weather id in `options` into weather, hour and sky.
static func modern(options: Dictionary) -> void:
	var old: Array = MERGED.get(options.get("weather", ""), [])
	if old.is_empty(): return
	options.weather = old[0]
	if options.get("hour", -1.0) < 0.0: options.hour = old[1]
	if options.get("sky", "") == "": options.sky = old[2]

## "06:30 dawn"
static func clock(hour: float) -> String:
	var part := "night" if hour < 5.0 or hour >= 20.5 else "dawn" if hour < 8.0 else "morning" if hour < 11.0 else "noon" if hour < 14.0 else "afternoon" if hour < 17.5 else "dusk"
	return "%02d:%02d %s" % [int(hour), int(roundf(fposmod(hour, 1.0) * 60.0)), part]

## Weathers that are nights or evenings by themselves lend the light of these by day.
const BY_DAY := {"W06": "W02", "W08": "W04", "W09": "W03", "W10": "W01", "W11": "W02", "W13": "W04", "W14": "W02", "W19": "W01", "W21": "W02"}
const EVENINGS := ["W06", "W14"]

## A weather as it is at noon; `own` keeps the look of its night, `eve` of its evening. `sky`: a special night.
static func by_day(id: String, sky := "") -> Dictionary:
	var out := flat(id)
	if BY_DAY.has(id):
		var d := flat(BY_DAY[id])
		for k in ["sun", "sun_energy", "ambient", "zenith", "horizon", "cloud_light", "cloud_dark", "glow", "disc", "fog", "sun_fog", "saturation", "vignette", "contrast", "cool", "warm", "lamps", "halo", "stars", "moon"]: out[k] = d[k]
		if id == "W21": # by day only low cloud, without the thick air of its night
			for k in ["air", "most", "fog_sky", "mist"]: out[k] = d[k]
		out.own = flat(id)
		if id in EVENINGS: out.dusk_own = 1.0
		else: out.night_own = 1.0
		if id == "W09": # a thunderstorm by day: the rain's light under darker cloud
			for k in ["zenith", "horizon", "cloud_light", "cloud_dark", "fog"]: out[k] = (out[k] as Color).darkened(.1)
			out.sun_energy *= .9; out.fall = d.fall
	if NIGHT.has(id): out.own = flat(NIGHT[id]); out.night_own = 1.0
	if EVENING_LOOK.has(id): out.eve = flat(EVENING_LOOK[id]); out.dusk_own = 1.0
	if SKIES.has(sky):
		out.own = flat(SKIES[sky]); out.night_own = 1.0; out.special = true
	return out

## Colours of dawn and evening under a clear sky, and how much of them each part of the sky takes.
const EVENING := {zenith = [Color(.13, .075, .26), .80], horizon = [Color(.92, .34, .12), .85], cloud_light = [Color(1.05, .44, .30), .85], cloud_dark = [Color(.19, .075, .21), .75]}
const NIGHT_SKY := {zenith = .8, horizon = 1.6, cloud_light = 1.5, cloud_dark = .9}

## The look at an hour from 0 to 24 of a weather given by `by_day`. Nothing jumps: sun and moon change places while both give no light.
static func at_hour(w: Dictionary, hour: float) -> Dictionary:
	var out := w.duplicate()
	var s := sun_at(hour); var night := night_at(hour); var low := smoothstep(.55, .03, absf(s)) * (1.0 - night * .55)
	var veil := smoothstep(.72, 1.0, w.cover); var hue: float = w.dusk if w.dusk >= 0.0 else 1.0 - .9 * veil
	var own: Dictionary = w.get("own", {})
	out.ahead = 0.0; out.night = night
	if w.get("special", false): # a special night clears the sky for itself
		for k in ["cover", "crisp"]: out[k] = lerpf(w[k], own[k], night)
		veil = smoothstep(.72, 1.0, out.cover)
	if s >= 0.0:
		out.sun_height = 4.0 + 50.0 * s; out.sun_yaw = fposmod(35.0 + (hour - 6.0) * 15.0, 360.0)
		out.sun = (w.sun as Color).lerp(Color(1, .44, .16), low * hue); out.sun_energy = w.sun_energy * smoothstep(0.0, .26, s) * lerpf(1.0, .85, low)
	else: # the moon
		out.sun_height = 10.0 + 34.0 * -s; out.sun_yaw = fposmod(35.0 + fposmod(hour - 18.0, 24.0) * 15.0, 360.0)
		out.sun = own.sun if w.night_own > 0 else Color(.52, .68, 1)
		out.sun_energy = (own.sun_energy if w.night_own > 0 else lerpf(.50, .22, veil)) * smoothstep(0.0, -.30, s)
	var dark := Color(.050, .078, .135)
	for k: String in EVENING:
		var c: Color = w[k]; var l := c.get_luminance()
		var at_night: Color = own[k] if w.night_own > 0 else dark * (.25 + 1.5 * l) * NIGHT_SKY[k]
		var e: Color = c.lerp(EVENING[k][0], low * hue * EVENING[k][1]) * lerpf(1.0, .62, low * (1.0 - hue))
		out[k] = e.lerp(at_night, night)
	var f: Color = w.fog
	var fog_night: Color = own.fog if w.night_own > 0 else Color(.13, .17, .25) * (.55 + .5 * f.get_luminance())
	out.fog = (f.lerp(Color(.78, .50, .40), low * .6 * hue) * lerpf(1.0, .70, low * (1.0 - hue))).lerp(fog_night, night)
	out.sun_fog = (w.sun_fog as Color).lerp(Color(.34, .14, .06), low * hue * .9).lerp(own.sun_fog if w.night_own > 0 else Color(.02, .03, .05) * (1.0 - veil), night)
	out.glow = (w.glow as Color).lerp(Color(1, .40, .14), low * hue).lerp(own.glow if w.night_own > 0 else Color(.10, .14, .22) * (1.0 - .8 * veil), night)
	var day_disc := Color(2.0, 1.6, 1.05).lerp(Color(1.9, .85, .32), low); day_disc.a = .92 * maxf(1.0 - veil, (w.disc as Color).a * .8)
	var moon_disc := Color(1.4, 1.6, 1.9, .95 * (1.0 - veil))
	out.disc = day_disc if s >= 0.0 else (own.disc if w.night_own > 0 else moon_disc)
	out.moon = own.get("moon", 1.0) if w.night_own > 0 else 1.0
	if s >= 0.0: out.moon = 1.0
	out.stars = maxf(own.get("stars", 0.0), 1.0 - veil) * smoothstep(0.0, -.38, s); out.aurora = maxf(w.aurora, own.get("aurora", 0.0)) * night
	out.ambient = lerpf(w.ambient * lerpf(1.0, .85, low), (own.ambient if w.night_own > 0 else 1.05) * NIGHT_LIFT, night)
	out.tips = w.tips * (1.0 - night); out.sparkle = w.sparkle * (1.0 - night * (1.0 - w.night_own))
	if w.night_own > 0:
		for k in ["saturation", "vignette", "contrast", "grain", "cool", "warm", "air", "mist", "most", "fog_sky"]: out[k] = lerp(w[k], own[k], night)
	else:
		out.saturation = lerpf(w.saturation, minf(w.saturation, .68), night); out.vignette = lerpf(w.vignette, maxf(w.vignette, .30), night)
	if w.dusk_own > 0: # an evening of its own
		var k_own := low * (1.0 if hour > 12.0 else .5); var eve: Dictionary = w.get("eve", own)
		for k in ["zenith", "horizon", "cloud_light", "cloud_dark", "glow", "disc", "fog", "sun_fog", "sun", "saturation", "vignette", "contrast", "grain", "cool", "warm", "air", "mist", "most", "fog_sky"]: out[k] = lerp(out[k], eve[k], k_own)
	out.lamps = maxf(w.lamps, maxf(night * (own.lamps if w.night_own > 0 else 1.9), low * .9))
	out.halo = maxf(w.halo, maxf(night * (own.halo if w.night_own > 0 else 1.3), low * .5)); out.smoke = maxf(w.smoke, .15 * night)
	out.rise = smoothstep(0.0, .09, absf(s))
	out.glow = (out.glow as Color) * out.rise; out.sun_fog = (out.sun_fog as Color) * out.rise; out.disc.a *= out.rise
	var lifted: float = lifted_at(hour) * w.lift # the morning fog goes
	if lifted > 0.0:
		out.air = Vector2(out.air.x * (1.0 - .92 * lifted), out.air.y + 40.0 * lifted); out.mist = Vector2(out.mist.x * (1.0 - .94 * lifted), out.mist.y)
		out.most = lerpf(out.most, .35, lifted); out.fog_sky = lerpf(out.fog_sky, .2, lifted)
	return out

## How far morning fog has lifted: thick until half past seven, gone by half past twelve, back late in the evening.
static func lifted_at(hour: float) -> float: return minf(smoothstep(7.5, 12.5, hour), 1.0 - smoothstep(19.0, 24.0, hour))
