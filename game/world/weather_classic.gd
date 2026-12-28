class_name WeatherClassic
## The look before the redesign, kept for the "Old weather look" setting. Its shaders are in shaders/classic.
## sun: colour, energy, height in degrees. fog: colour, density. fall: weather cards. lamps: strength of firelight. grade: saturation, contrast. autumn: share of coloured leaves.
const WEATHER := {
	"W01": {sun = [Color(1, .83, .60), 1.75, 36.0], ambient = .46, zenith = Color(.085, .235, .50), horizon = Color(.60, .66, .66),
		cloud = [Color(1, .93, .82), Color(.50, .57, .66)], cover = .46, glow = Color(1, .70, .38), fog = [Color(.58, .65, .70), .00075], shade = .30},
	"W02": {sun = [Color(.80, .84, .90), .62, 52.0], ambient = .85, zenith = Color(.235, .275, .325), horizon = Color(.46, .49, .51),
		cloud = [Color(.55, .57, .60), Color(.255, .285, .33)], cover = .95, glow = Color(.10, .10, .09), fog = [Color(.44, .47, .50), .0035], shade = .12},
	"W03": {sun = [Color(.66, .74, .86), .34, 55.0], ambient = .80, zenith = Color(.13, .155, .19), horizon = Color(.29, .325, .36),
		cloud = [Color(.32, .35, .39), Color(.12, .14, .175)], cover = 1.0, glow = Color(.02, .02, .03), fog = [Color(.28, .315, .35), .0075], shade = .0, wet = 1.0, storm = true,
		fall = {count = 5200, box = Vector3(34, 20, 34), fall = Vector3(2.5, -17, 1.2), card = Vector2(.014, .85), swirl = 0.0, colour = Color(.66, .74, .84, .34)}},
	"W04": {sun = [Color(1, .93, .84), .75, 40.0], ambient = .60, zenith = Color(.40, .45, .52), horizon = Color(.62, .66, .71),
		cloud = [Color(.68, .71, .76), Color(.43, .475, .54)], cover = .95, glow = Color(.08, .08, .08), fog = [Color(.58, .63, .70), .0065], shade = .0, snow = 1.0,
		fall = {count = 7000, box = Vector3(30, 16, 30), fall = Vector3(.8, -1.9, .4), card = Vector2(.055, .055), swirl = .35, colour = Color(.95, .97, 1, .92)}},
	"W05": {sun = [Color(.76, .84, 1), .28, 35.0], ambient = .82, zenith = Color(.42, .47, .545), horizon = Color(.56, .61, .67),
		cloud = [Color(.58, .62, .68), Color(.42, .47, .54)], cover = 1.0, glow = Color(.02, .02, .02), fog = [Color(.57, .62, .68), .034], shade = .0, snow = 1.0,
		fall = {count = 11000, box = Vector3(30, 16, 30), fall = Vector3(13, -4.5, 5), card = Vector2(.05, .26), swirl = .5, colour = Color(.93, .96, 1, .80)}},
	# Dark dusk before a storm: black trees against a heavy slate sky.
	"W06": {sun = [Color(.55, .68, .78), .20, 48.0], ambient = 1.0, zenith = Color(.050, .066, .076), horizon = Color(.125, .150, .160),
		cloud = [Color(.135, .160, .172), Color(.045, .058, .066)], cover = 1.0, glow = Color(.01, .015, .02), fog = [Color(.085, .105, .115), .0045], shade = .0, wet = .55, storm = true, lamps = 1.0, grade = [.80, 1.08]},
	# Grey autumn day: broken cloud, muted grass, rust and gold leaves.
	"W07": {sun = [Color(.95, .90, .84), .55, 30.0], ambient = .72, zenith = Color(.215, .235, .265), horizon = Color(.52, .52, .51),
		cloud = [Color(.62, .61, .60), Color(.20, .215, .24)], cover = .86, glow = Color(.16, .13, .10), fog = [Color(.40, .41, .42), .0022], shade = .25, wet = .15, lamps = .35, grade = [.78, 1.12], autumn = 1.0},
	# Clear blue winter night: moonlight on snow, mist and fires.
	"W08": {sun = [Color(.42, .60, 1), .42, 42.0], ambient = 1.0, zenith = Color(.010, .024, .066), horizon = Color(.075, .135, .260),
		cloud = [Color(.070, .115, .205), Color(.018, .036, .085)], cover = .55, glow = Color(.10, .16, .28), fog = [Color(.070, .125, .235), .0085], shade = .0, snow = 1.0, lamps = 1.4, grade = [.82, 1.08],
		fall = {count = 1800, box = Vector3(30, 16, 30), fall = Vector3(.4, -1.1, .2), card = Vector2(.04, .04), swirl = .3, colour = Color(.70, .82, 1, .55)}},
}

## The newer weathers have no classic look and borrow the nearest one.
static func of(id: String) -> Dictionary: return WEATHER.get(id, WEATHER.get({"W09": "W03", "W15": "W07", "W12": "W07", "W13": "W08", "W14": "W06", "W16": "W01", "W17": "W02", "W18": "W02", "W20": "W07"}.get(id, "W08")))
