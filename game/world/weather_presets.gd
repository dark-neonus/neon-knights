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
	# share of clear sight that the weather leaves, 1 = clear; the hour is not counted in
	sight = 1.0,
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
	"W06": {sight = 0.6, sun = Color(1, .60, .28), sun_energy = .42, sun_height = 17.0, ahead = 1.0, ambient = .80, zenith = Color(.075, .063, .054), horizon = Color(.20, .165, .125),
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
	"W08": {sight = 0.6, sun = Color(.74, .84, 1), sun_energy = .55, sun_height = 19.0, ahead = 1.0, ambient = .85, zenith = Color(.032, .038, .052), horizon = Color(.095, .115, .145),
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

const DAY := 720.0 # seconds from midnight to midnight

## The hour of the day after so many seconds of battle: all begin at nine in the morning.
static func hour_of(seconds: float) -> float: return fposmod(9.0 + seconds * 24.0 / DAY, 24.0)
## Weathers that are dusk or night by themselves lend the light of these by day.
const BY_DAY := {"W06": "W02", "W08": "W04"}

## The look of a weather at an hour from 0 to 24.
static func at_hour(w: Dictionary, id: String, hour: float) -> Dictionary:
	var out := w.duplicate()
	if BY_DAY.has(id):
		var d := flat(BY_DAY[id])
		for k in ["sun", "sun_energy", "ambient", "zenith", "horizon", "cloud_light", "cloud_dark", "glow", "disc", "fog", "sun_fog", "saturation", "vignette", "contrast", "cool", "warm"]: out[k] = d[k]
	var s := sin((hour - 6.0) / 12.0 * PI) # height of the sun, -1 to 1
	var night := smoothstep(.10, -.16, s); var low := smoothstep(.55, .06, absf(s)) * (1.0 - night * .7); var clear := 1.0 - .75 * smoothstep(.7, 1.0, out.cover)
	out.ahead = 0.0
	if s >= -.02:
		out.sun_height = 5.0 + 57.0 * maxf(s, 0.0); out.sun_yaw = fposmod(35.0 + (hour - 6.0) * 15.0, 360.0)
		out.sun = (out.sun as Color).lerp(Color(1, .46, .17), low * .85); out.sun_energy *= smoothstep(-.02, .14, s) * lerpf(1.0, .8, low)
	else: # the moon
		out.sun_height = 12.0 + 34.0 * -s; out.sun_yaw = fposmod(35.0 + (fposmod(hour - 18.0, 24.0)) * 15.0, 360.0)
		out.sun = Color(.52, .68, 1); out.sun_energy = lerpf(.30, .52, clear) * smoothstep(-.02, -.20, s)
	var dark := Color(.050, .078, .135)
	for k in ["zenith", "horizon", "cloud_light", "cloud_dark"]:
		var c: Color = out[k]; var l := c.get_luminance()
		var warm: Color = c.lerp(Color(1.0, .47, .20) * maxf(l, .12) * 1.5, low * clear * {"zenith": .12, "horizon": .75, "cloud_light": .75, "cloud_dark": .35}[k])
		out[k] = warm.lerp(dark * (.25 + 1.5 * l) * {"zenith": .8, "horizon": 1.6, "cloud_light": 1.5, "cloud_dark": .9}[k], night)
	var f: Color = out.fog
	out.fog = f.lerp(Color(.80, .55, .38) * lerpf(.6, 1.0, clear), low * .55 * clear).lerp(Color(.13, .17, .25) * (.55 + .5 * f.get_luminance()), night)
	out.sun_fog = (out.sun_fog as Color).lerp(Color(.34, .15, .045), low * clear * .9).lerp(Color(.02, .03, .05), night)
	out.glow = (out.glow as Color).lerp(Color(1, .42, .12), low * clear).lerp(Color(.10, .14, .22), night)
	out.disc = Color(1.5, .85, .40, .9 * clear * smoothstep(-.02, .05, s) * low).lerp(Color(1.4, 1.6, 1.9, .95 * maxf(clear, .5)), night)
	out.ambient = lerpf(out.ambient * lerpf(1.0, .85, low), 1.15, night)
	out.tips *= 1.0 - night; out.sparkle *= 1.0 - night; out.shade *= 1.0 - .7 * night
	out.saturation = lerpf(out.saturation, .72, night); out.vignette = lerpf(out.vignette, .30, night)
	out.lamps = maxf(out.lamps, maxf(night * 1.9, low * .9)); out.halo = maxf(out.halo, maxf(night * 1.3, low * .5)); out.smoke = maxf(out.smoke, .15 * night)
	return out
