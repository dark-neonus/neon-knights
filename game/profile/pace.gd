extends Node
## Lets the computer rest: no more pictures than can be seen. A heavy battle never reaches the limit and gets all the power there is.
## The simulation has its own clock, so the limit changes nothing in the battle.
## Tests run without a limit, unless they say `pace=<number of the setting>`.

const PAGES := 60  # in menus, in the pause and while waiting to come back
const AWAY := 20   # while another window is in front

var _free := false
var _test := false


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	_test = not args.is_empty(); _free = _test and args[0] != "flow"
	for a: String in args:
		if a.begins_with("pace="): _free = false; Settings.frames = int(a)
	if not _free: _look()


## The limit now, 0 for none.
func limit() -> int:
	var screen := roundi(DisplayServer.screen_get_refresh_rate(get_window().current_screen))
	var most: int = [screen if screen >= 30 else 60, 60, 0][Settings.frames]
	if not _test and not get_window().has_focus(): return AWAY
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED: return PAGES
	return most


func _look() -> void:
	var n := limit()
	if Engine.max_fps != n: Engine.max_fps = n


func _process(_dt: float) -> void:
	if not _free: _look()
