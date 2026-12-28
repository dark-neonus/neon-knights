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
}
const WEATHER := {
	# Sunny: bright, warm, colourful.
	"W01": {sun = Color(1, .77, .49), sun_energy = 2.35, sun_height = 29.0, ambient = .40, zenith = Color(.075, .19, .40), horizon = Color(.66, .64, .58),
		cover = .72, crisp = .11, cloud_light = Color(1.35, 1.22, 1.04), cloud_dark = Color(.36, .42, .52), glow = Color(1.1, .72, .36), disc = Color(1.8, 1.4, .9, .8),
		fog = Color("8fa6bd"), air = Vector2(.0019, 50), most = .62, fog_sky = .30, sun_fog = Color(.23, .145, .065), mist = Vector2(.0035, 7), mist_noise = .8,
		saturation = .88, contrast = 1.14, vignette = .20, cool = Color(.93, .98, 1.09), warm = Color(1.06, 1.0, .92), tips = .8, sparkle = 1.0, shade = .50, smoke = .16},
	# Gloomy: mist in front of the hills, campfires visible.
	"W02": {sight = 0.8, sun = Color(.90, .88, .84), sun_energy = .80, sun_height = 40.0, ambient = .72, zenith = Color(.235, .265, .30), horizon = Color(.46, .48, .49),
		cloud_light = Color(.66, .67, .66), cloud_dark = Color(.16, .18, .205), cover = .95, crisp = .16, glow = Color(.10, .10, .09), shade = .12,
		fog = Color("aab0b4"), air = Vector2(.0021, 45), most = .70, fog_sky = .55, mist = Vector2(.0110, 5), mist_noise = .7, saturation = .84, vignette = .22, grain = .014,
		lamps = .7, halo = .8, smoke = .40},
	# Heavy rain: cool and dark, but readable.
	"W03": {sight = 0.6, sun = Color(.66, .74, .86), sun_energy = .36, sun_height = 55.0, ambient = .95, zenith = Color(.13, .15, .18), horizon = Color(.29, .32, .35),
		cloud_light = Color(.40, .43, .46), cloud_dark = Color(.085, .10, .125), cover = 1.0, crisp = .16, glow = Color(.03, .03, .04), shade = 0.0,
		fog = Color("636a73"), air = Vector2(.0050, 30), most = .75, fog_sky = .60, mist = Vector2(.0060, 6), mist_noise = .4, saturation = .84, vignette = .28, grain = .014, cool = Color(.93, .99, 1.08),
		wet = 1.0, puddles = .55, splash = 1.0, trunk_dark = .2, lamps = 1.3, halo = 1.3, smoke = .15, storm = true,
		fall = {count = 11000, box = Vector3(32, 20, 32), fall = Vector3(2.5, -18, 1.2), card = Vector2(.010, .75), swirl = 0.0, mixed = .35, colour = Color(.62, .68, .76, .34)}},
	# Heavy snow: white, with soft blue shadows.
	"W04": {sight = 0.65, sun = Color(1, .95, .88), sun_energy = .95, sun_height = 38.0, ambient = .50, zenith = Color(.36, .42, .52), horizon = Color(.66, .70, .75),
		cloud_light = Color(.88, .90, .93), cloud_dark = Color(.34, .39, .46), cover = .95, crisp = .16, glow = Color(.10, .10, .10), shade = .18,
		fog = Color("c8d1db"), air = Vector2(.0042, 45), most = .55, fog_sky = .50, vignette = .08, contrast = 1.22, cool = Color(.86, .95, 1.12), warm = Color(1, 1, 1),
		snow = 1.0, trunk_dark = .5, lamps = .25, halo = .45, smoke = .25,
		fall = {count = 8000, box = Vector3(30, 16, 30), fall = Vector3(.8, -1.9, .4), card = Vector2(.050, .050), swirl = .35, mixed = 1.0, colour = Color(1.5, 1.5, 1.55, .95)}},
	# Blizzard: gusts of pale fog, snow blown along the ground.
	"W05": {sight = 0.35, sun = Color(.76, .84, 1), sun_energy = .34, sun_height = 35.0, ambient = .86, zenith = Color(.42, .47, .545), horizon = Color(.56, .61, .67),
		cloud_light = Color(.64, .68, .74), cloud_dark = Color(.38, .43, .50), cover = 1.0, crisp = .2, glow = Color(.02, .02, .02), shade = 0.0,
		fog = Color("becbd8"), air = Vector2(.0135, 14), most = .85, fog_sky = .80, mist = Vector2(.018, 4), mist_noise = 1.0, gust = 1.0, vignette = .16, cool = Color(.97, 1, 1.04), warm = Color(1, 1, 1),
		snow = 1.0, drift = .8, trunk_dark = .4, lamps = 1.0, halo = 1.5, smoke = 0.0,
		fall = {count = 14000, box = Vector3(30, 16, 30), fall = Vector3(14, -4.0, 5), card = Vector2(.020, .34), swirl = .5, mixed = .8, colour = Color(1.6, 1.65, 1.7, .62)}},
	# Stormy dusk: amber sun behind heavy cloud, puddles, torches.
	"W06": {sight = 0.45, sun = Color(1, .60, .28), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.075, .063, .054), horizon = Color(.20, .165, .125),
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
	"W09": {sight = 0.2, sun = Color(.55, .68, 1), sun_energy = .34, sun_height = 40.0, ambient = .95, zenith = Color(.020, .026, .040), horizon = Color(.060, .075, .100),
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
	"W11": {sight = 0.2, sun = Color(.66, .78, .92), sun_energy = .26, sun_height = 42.0, ambient = 1.0, zenith = Color(.050, .060, .070), horizon = Color(.080, .095, .108),
		cloud_light = Color(.115, .135, .150), cloud_dark = Color(.045, .054, .064), cover = 1.0, crisp = .2, glow = Color(.05, .06, .07), shade = 0.0,
		fog = Color("333c42"), air = Vector2(.0260, 8), most = .97, fog_sky = .92, mist = Vector2(.0420, 6), mist_noise = .9, gust = .15, saturation = .45, vignette = .45, grain = .026,
		wet = .8, trunk_dark = .4, lamps = 2.0, halo = 2.0, smoke = .15},
	# Ash fall: the day goes dark, grey flakes sink from a brown sky.
	"W12": {sight = 0.4, sun = Color(1, .62, .40), sun_energy = .34, sun_height = 26.0, ahead = 1.0, ambient = .82, zenith = Color(.085, .072, .066), horizon = Color(.250, .165, .115),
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
	"W14": {sight = 0.7, sun = Color(1, .50, .20), sun_energy = 1.15, sun_height = 9.0, ahead = 1.0, ambient = .66, zenith = Color(.070, .080, .125), horizon = Color(.74, .33, .13),
		cloud_light = Color(.86, .40, .20), cloud_dark = Color(.070, .060, .078), cover = .84, crisp = .12, glow = Color(1.05, .42, .12), disc = Color(2.3, 1.25, .50, .97), moon = 1.4, shade = .25,
		fog = Color("6b5148"), air = Vector2(.0038, 34), most = .85, fog_sky = .35, sun_fog = Color(.30, .115, .030), mist = Vector2(.0140, 5), mist_noise = .75, saturation = .74, contrast = 1.16, vignette = .42, grain = .020, cool = Color(.95, .97, 1.07), warm = Color(1.10, 1.0, .88),
		wet = .6, puddles = .15, trunk_dark = .3, lamps = 1.1, halo = 1.0, smoke = .25},
	# Sandstorm: a warm brown day, sand in the air and drifting over the ground.
	"W15": {sight = 0.35, sun = Color(1, .72, .42), sun_energy = 1.0, sun_height = 34.0, ambient = .80, zenith = Color(.30, .19, .10), horizon = Color(.68, .48, .26),
		cloud_light = Color(.78, .57, .33), cloud_dark = Color(.34, .22, .12), cover = .95, crisp = .22, glow = Color(.25, .14, .05), disc = Color(1.7, 1.1, .5, .7), shade = 0.0,
		fog = Color("b88d57"), air = Vector2(.0125, 12), most = .88, fog_sky = .80, sun_fog = Color(.12, .06, .015), mist = Vector2(.020, 5), mist_noise = 1.0, gust = 1.0,
		saturation = .82, contrast = 1.10, vignette = .30, grain = .030, cool = Color(1.02, .97, .92), warm = Color(1.12, 1.0, .84),
		drift = .65, drift_tint = Color(.74, .55, .30), smoke = 0.0,
		fall = {count = 12000, box = Vector3(30, 12, 30), fall = Vector3(15, -.9, 5), card = Vector2(.018, .26), swirl = .7, mixed = .85, colour = Color(.86, .62, .34, .55)}},
}

static func flat(id: String) -> Dictionary:
	var out := BASE.duplicate(); out.merge(WEATHER[id], true)
	return out

static func mixed(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var out := b.duplicate()
	for k in BASE: out[k] = lerp(a[k], b[k], t)
	return out

const DAY := 720.0 # seconds from midnight to midnight

## The hour of the day after so many seconds of battle: all begin at nine in the morning.
static func hour_of(seconds: float) -> float: return fposmod(9.0 + seconds * 24.0 / DAY, 24.0)
## Weathers that are dusk or night by themselves lend the light of these by day.
const BY_DAY := {"W06": "W02", "W08": "W04", "W09": "W03", "W10": "W01", "W11": "W02", "W12": "W02", "W13": "W04", "W14": "W02"}
## Weathers dark enough for the music and the pictures of the night.
const DARK := ["W06", "W08", "W09", "W10", "W11", "W12", "W13", "W14"]

## A weather as it is at noon, for battles in which the day goes on.
static func by_day(id: String) -> Dictionary:
	var out := flat(id)
	if BY_DAY.has(id):
		var d := flat(BY_DAY[id])
		for k in ["sun", "sun_energy", "ambient", "zenith", "horizon", "cloud_light", "cloud_dark", "glow", "disc", "fog", "sun_fog", "saturation", "vignette", "contrast", "cool", "warm", "lamps", "halo"]: out[k] = d[k]
	return out

## The look at an hour from 0 to 24 of a weather given by `by_day`. Nothing jumps: sun and moon change places while both are out of sight.
static func at_hour(w: Dictionary, hour: float) -> Dictionary:
	var out := w.duplicate()
	var s := sin((hour - 6.0) / 12.0 * PI) # height of the sun, -1 to 1
	var night := smoothstep(.10, -.16, s); var low := smoothstep(.55, .06, absf(s)) * (1.0 - night * .7); var clear := 1.0 - .75 * smoothstep(.7, 1.0, out.cover)
	out.ahead = 0.0
	if s >= -.02:
		out.sun_height = 5.0 + 57.0 * maxf(s, 0.0); out.sun_yaw = fposmod(35.0 + (hour - 6.0) * 15.0, 360.0)
		out.sun = (out.sun as Color).lerp(Color(1, .46, .17), low * .85); out.sun_energy *= smoothstep(-.02, .14, s) * lerpf(1.0, .8, low)
	else: # the moon
		out.sun_height = 12.0 + 34.0 * -s; out.sun_yaw = fposmod(35.0 + (fposmod(hour - 18.0, 24.0)) * 15.0, 360.0)
		out.sun = Color(.52, .68, 1).lerp(Color(1, .36, .24), out.blood); out.sun_energy = lerpf(.30, .52, clear) * smoothstep(-.02, -.20, s)
	var dark := Color(.050, .078, .135)
	for k in ["zenith", "horizon", "cloud_light", "cloud_dark"]:
		var c: Color = out[k]; var l := c.get_luminance()
		var warm: Color = c.lerp(Color(1.0, .47, .20) * maxf(l, .12) * 1.5, low * clear * {"zenith": .12, "horizon": .75, "cloud_light": .75, "cloud_dark": .35}[k])
		out[k] = warm.lerp(dark * (.25 + 1.5 * l) * {"zenith": .8, "horizon": 1.6, "cloud_light": 1.5, "cloud_dark": .9}[k], night)
	var f: Color = out.fog
	out.fog = f.lerp(Color(.80, .55, .38) * lerpf(.6, 1.0, clear), low * .55 * clear).lerp(Color(.13, .17, .25) * (.55 + .5 * f.get_luminance()), night)
	out.sun_fog = (out.sun_fog as Color).lerp(Color(.34, .15, .045), low * clear * .9).lerp(Color(.02, .03, .05), night)
	out.glow = (out.glow as Color).lerp(Color(1, .42, .12), low * clear).lerp(Color(.10, .14, .22), night)
	out.rise = smoothstep(0.0, .09, absf(s + .02))
	out.glow = (out.glow as Color).lerp(Color(.42, .085, .045), night * out.blood) * out.rise; out.sun_fog *= out.rise
	out.disc = Color(1.5, .85, .40, .9 * clear * smoothstep(-.02, .05, s) * low).lerp(Color(1.4, 1.6, 1.9, .95 * maxf(clear, .5)).lerp(Color(1.25, .20, .09, .95), out.blood), night); out.disc.a *= out.rise
	out.moon = lerpf(1.0, out.moon, night); out.aurora *= night; out.stars = maxf(out.stars, 1.15 - out.cover) * smoothstep(.02, -.30, s)
	out.ambient = lerpf(out.ambient * lerpf(1.0, .85, low), 1.15, night)
	out.tips *= 1.0 - night; out.sparkle *= 1.0 - night; out.shade *= 1.0 - .7 * night
	out.saturation = lerpf(out.saturation, .72, night); out.vignette = lerpf(out.vignette, .30, night)
	out.lamps = maxf(out.lamps, maxf(night * 1.9, low * .9)); out.halo = maxf(out.halo, maxf(night * 1.3, low * .5)); out.smoke = maxf(out.smoke, .15 * night)
	return out
