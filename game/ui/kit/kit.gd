## Shared look of the interface: colours, fonts, theme and drawing helpers.

const Cfg := preload("res://profile/settings.gd")
const TEAM := [Color("5b9bf5"), Color("f0604a")]
const DYE := [Color("1b459f"), Color("a11610")]     # the same sides as paint and cloth
const GLOW := preload("res://ui/art/skins/shared/glow.png")
const BRUSH := preload("res://ui/art/skins/shared/brush.png")
const NEUTRAL := Color("d8d2c4")
const GOLD := Color("e6bd6a")
const PAPER := Color("f6ecd2")
const DIM := Color("bfb49c")
const INK := Color(.055, .047, .055)
const GREEN := Color("7cc95e")
const RED := Color("e8432f")
const LEFT := HORIZONTAL_ALIGNMENT_LEFT
const CENTER := HORIZONTAL_ALIGNMENT_CENTER
const RIGHT := HORIZONTAL_ALIGNMENT_RIGHT
const ICONS := {
	"sword": preload("res://ui/kit/icons/sword.svg"), "spear": preload("res://ui/kit/icons/spear.svg"), "bow": preload("res://ui/kit/icons/bow.svg"),
	"crossbow": preload("res://ui/kit/icons/crossbow.svg"), "hammer": preload("res://ui/kit/icons/hammer.svg"), "fire": preload("res://ui/kit/icons/fire.svg"),
	"shield": preload("res://ui/kit/icons/shield.svg"), "pack": preload("res://ui/kit/icons/pack.svg"), "helmet": preload("res://ui/kit/icons/helmet.svg"),
	"banner": preload("res://ui/kit/icons/banner.svg"), "skull": preload("res://ui/kit/icons/skull.svg"), "lock": preload("res://ui/kit/icons/lock.svg"),
	"horse": preload("res://ui/kit/icons/horse.svg"), "castle": preload("res://ui/kit/icons/castle.svg"), "tent": preload("res://ui/kit/icons/tent.svg"),
	"shrine": preload("res://ui/kit/icons/shrine.svg"), "tower": preload("res://ui/kit/icons/tower.svg"), "gem": preload("res://ui/kit/icons/gem.svg"),
}
# Words looked for in an item or unit name, first match wins.
const WORDS := [["ghost horse", "horse"], ["torch", "fire"], ["reins", "horse"], ["beast", "horse"], ["basket", "horse"], ["stomp", "hammer"], ["step off", "horse"], ["operate", "hammer"], ["engine", "hammer"], ["ladder", "spear"], ["climb", "spear"], ["push over", "spear"], ["let go", "spear"], ["crossbow", "crossbow"], ["bow", "bow"], ["arch", "bow"], ["ranger", "crossbow"], ["horse", "sword"], ["rider", "sword"],
	["spear", "spear"], ["lance", "spear"], ["pike", "spear"], ["legion", "spear"], ["thorn guard", "spear"], ["hammer", "hammer"], ["paladin", "hammer"],
	["fire", "fire"], ["mage", "fire"], ["lich", "fire"], ["druid", "fire"], ["dancer", "sword"], ["skeleton", "sword"], ["heal", "pack"], ["pack", "pack"], ["knight", "sword"], ["shield", "shield"],
	["thorn", "spear"]]

## What the keys do, by subject. Read by the controls page.
const KEYS := [
	["Moving", [["W A S D", "Walk"], ["Mouse", "Look around"], ["Shift", "Run, press again to walk"], ["Ctrl", "Crouch"], ["Space", "Jump"], ["E", "Call or dismiss the ghost horse"], ["Y", "Hero: take wing, or come down"]]],
	["Fighting", [["Left button", "Hold to gather strength, release to strike or shoot"], ["Right button", "Block or aim; raised just in time it parries"], ["Tab", "By night: stick a torch into the ground"], ["R", "Give up this life"]]],
	["The hero's arms", [["1  2  4  5", "Sword, bow, hammer, fireball"], ["Wheel", "Next arm"], ["Hold Q", "Spell wheel in slow time: click a spell to cast"], ["Z X V B G T H N", "Spells by letter"], ["6 7 8 9", "Orders: follow, hold, charge, volley (look at the enemy's king: all bows at him)"]]],
	["Sieges", [["F", "Raise a ladder at an enemy wall"], ["E", "Climb it, let go, or push it off your own wall"], ["E", "Up a watchtower, and down again"], ["E", "Operate or leave a siege engine"], ["Left button", "At an engine: hold for range, release to shoot"]]],
	["Beasts", [["E", "Get on; go between reins, lookout and basket"], ["C", "Take or let go the reins; then E steps off"], ["W  S", "A step faster or slower: back, halt, walk, fast"], ["A  D", "Turn it; the mouse only looks and aims"], ["Left button", "At the reins: swing its head, or rush a wall close ahead"], ["F", "At the reins: great stomp"]]],
	["The game", [["M", "Large map, and back"], ["F1", "This page"], ["F2", "Report a bug: picture, words, and the last seconds"], ["F3", "Show or hide frames per second"], ["F5  F9", "Save, load the newest save"], ["Esc", "Pause"]]],
]
# What differs between the three skins apart from the pictures in skins/<race>/.
# ink: text on paper, bark or bone; light: text on the dark main material; health: [dark, bright] of the filling.
const SKINS := {
	"human": {"kind": 0, "health": [Color("4a0406"), Color("e8281c")],
		"ink": Color("2a160a"), "light": Color("f4e6c8"), "accent": Color("e9bd68"), "blood": Color("8c0a05")},
	"elf": {"kind": 1, "health": [Color("8a3405"), Color("ffae2e")],
		"ink": Color("1f2a10"), "light": Color("f3efd2"), "accent": Color("e6d38a"), "blood": Color("8c0a05")},
	"necropolis": {"kind": 2, "health": [Color("04301f"), Color("37c07c")],
		"ink": Color("1c1410"), "light": Color("e9e2cc"), "accent": Color("7df0a8"), "blood": Color("2c8a4e")},
}
const NOISE := preload("res://ui/art/skins/shared/noise.png")

static var title: Font = _title(700)
static var body: Font = _body(preload("res://ui/kit/fonts/AlegreyaSans-Medium.ttf"))
static var bold: Font = _body(preload("res://ui/kit/fonts/AlegreyaSans-Bold.ttf"))
static var _theme: Theme
static var _pics := {}
static var _click: AudioStreamPlayer


static func _title(weight: int) -> Font:
	var f := FontVariation.new()
	f.base_font = preload("res://ui/kit/fonts/Cinzel.ttf")
	f.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
	return f


## Figures of equal height and width, so counters do not jump.
static func _body(base: Font) -> Font:
	var f := FontVariation.new()
	f.base_font = base
	f.spacing_space = 2
	var ts := TextServerManager.get_primary_interface()
	f.opentype_features = {ts.name_to_tag("lnum"): 1, ts.name_to_tag("tnum"): 1}
	return f


## All layouts are made for 1920x1080 and scaled as a whole; 3D keeps the full resolution.
static func fit(node: Node) -> void:
	var w := node.get_window()
	w.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	w.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	w.content_scale_size = Vector2i(1920, 1080)


static func click(node: Node) -> void:
	if not is_instance_valid(_click):
		_click = AudioStreamPlayer.new()
		_click.stream = preload("res://assets/shared/effects/X-F22.ogg")
		_click.process_mode = Node.PROCESS_MODE_ALWAYS
		if AudioServer.get_bus_index("Effects") >= 0: _click.bus = "Effects"
		node.get_tree().root.add_child.call_deferred(_click)
		_click.ready.connect(_click.play)
	elif _click.is_inside_tree():
		_click.play()


static func skin(race: String) -> Dictionary:
	return SKINS.get(race, SKINS.human)


## Picture of a skin; a piece that a skin lacks comes from the Human one.
static func pic(race: String, piece: String) -> Texture2D:
	var key := race + "/" + piece
	if not _pics.has(key):
		_pics[key] = null
		for file: String in [key + ".png", key + ".jpg", "human/" + piece + ".png", "human/" + piece + ".jpg"] + ([race + "/unit_U15.jpg"] if piece == "unit_U19" else []):
			if ResourceLoader.exists("res://ui/art/skins/" + file):
				_pics[key] = load("res://ui/art/skins/" + file)
				break
	return _pics[key]


## Rendered picture of the weapon that an item or unit name speaks of.
static func item_pic(race: String, item: String) -> Texture2D:
	var lower := item.to_lower()
	for pair: Array in WORDS:
		if pair[0] in lower: return pic(race, "icon_" + pair[1])
	return pic(race, "icon_sword")


static func shader(file: String, values: Dictionary = {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://ui/kit/shaders/%s.gdshader" % file)
	if file != "strip" and file != "aim": m.set_shader_parameter("noise_tex", NOISE)
	for key: String in values: m.set_shader_parameter(key, values[key])
	return m


static func icon_for(item: String) -> Texture2D:
	var lower := item.to_lower()
	for pair: Array in WORDS:
		if pair[0] in lower: return ICONS[pair[1]]
	return ICONS.sword


## Stretches only the middle of a picture. tex_side: border in the picture's pixels, side: the same on the screen;
## with top the upper and lower borders are kept as well.
static func nine(on: CanvasItem, tex: Texture2D, r: Rect2, tex_side: float, side: float, tone: Color, top := 0., tex_top := 0.) -> void:
	if tex == null: return
	var t := tex.get_size()
	if tex_top == 0.: tex_top = tex_side if top > 0. else 0.
	var xs := [0., side, r.size.x - side, r.size.x]
	var us := [0., tex_side, t.x - tex_side, t.x]
	var ys := [0., top, r.size.y - top, r.size.y] if top > 0. else [0., r.size.y]
	var vs := [0., tex_top, t.y - tex_top, t.y] if top > 0. else [0., t.y]
	for i in 3:
		for j in ys.size() - 1:
			on.draw_texture_rect_region(tex, Rect2(r.position + Vector2(xs[i], ys[j]), Vector2(xs[i + 1] - xs[i], ys[j + 1] - ys[j])),
				Rect2(us[i], vs[j], us[i + 1] - us[i], vs[j + 1] - vs[j]), tone)


## pos is the baseline; with CENTER or RIGHT it is the middle or the right end of the text.
static func text(on: CanvasItem, font: Font, pos: Vector2, s: String, size: int, color: Color, align := LEFT, outline := 6) -> void:
	if align != LEFT:
		var w := font.get_string_size(s, LEFT, -1, size).x
		pos.x -= w if align == RIGHT else w * .5
	if outline > 0: on.draw_string_outline(font, pos, s, LEFT, -1, size, outline, Color(INK, color.a * .85))
	on.draw_string(font, pos, s, LEFT, -1, size, color)


## Text cut into or painted on an object: a light rim below and a shade above, no outline.
static func carved(on: CanvasItem, font: Font, pos: Vector2, s: String, size: int, color: Color, align := LEFT, raised := true) -> void:
	if align != LEFT:
		var w := font.get_string_size(s, LEFT, -1, size).x
		pos.x -= w if align == RIGHT else w * .5
	var d := maxf(1.5, size * .055)
	if raised:
		on.draw_string(font, pos + Vector2(d, d) * 1.3, s, LEFT, -1, size, Color(0, 0, 0, .75 * color.a))
		on.draw_string(font, pos - Vector2(1, 1), s, LEFT, -1, size, color.lightened(.45))
	else:
		on.draw_string(font, pos + Vector2(1, 1.3), s, LEFT, -1, size, Color(1, .95, .8, .35 * color.a))
	on.draw_string(font, pos, s, LEFT, -1, size, color)


static func icon(on: CanvasItem, tex: Texture2D, center: Vector2, size: float, color: Color, shadow := true) -> void:
	var r := Rect2(center - Vector2(size, size) * .5, Vector2(size, size))
	if shadow: on.draw_texture_rect(tex, Rect2(r.position + Vector2(2, 2), r.size), false, Color(INK, .8 * color.a))
	on.draw_texture_rect(tex, r, false, color)


static func clock(seconds: float) -> String:
	var t := maxi(0, int(seconds))
	return "%d:%02d" % [t / 60, t % 60]


static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = body
	t.default_font_size = 24
	t.set_color("font_color", "Label", PAPER)
	var tip := StyleBoxTexture.new()
	tip.texture = BRUSH
	tip.modulate_color = Color(.03, .025, .025, .95)
	tip.set_content_margin_all(12)
	tip.content_margin_left = 30
	tip.content_margin_right = 50
	t.set_stylebox("panel", "TooltipPanel", tip)
	t.set_color("font_color", "TooltipLabel", PAPER)
	t.set_font_size("font_size", "TooltipLabel", 22)
	_theme = t
	return t


static func label(s: String, size := 24, color := PAPER, font: Font = null) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font: l.add_theme_font_override("font", font)
	return l
