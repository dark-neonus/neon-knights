extends Node
## How fast a huge battle runs: two castles, thousands of men, part of them fighting. scripts/army_bench.sh [men,men,...] [folder] [key=value ...]
## For each number of men a row for the thick of the fight and one for the view over it.
const WARM := 4.0
const LONG := 7.0
var _todo: Array = []
var _folder := ""
var _more := {}
var _men := 0
var _battle: Battle
var _views := ["fight", "over"]
var _view := 0
var _clock := 0.0
var _last := 0
var _frames: PackedFloat32Array = []
var _sum := {} # name -> milliseconds of all frames
var _rid: RID
var _at := Vector3.ZERO

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_todo = Array((args[0] if args.size() > 0 else "10000").split(","))
	if args.size() > 1: _folder = args[1]
	for a: String in args.slice(2): var v := a.get_slice("=", 1); _more[a.get_slice("=", 0)] = int(v) if v.is_valid_int() else v
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_rid = get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(_rid, true)
	print("%s | %s | load %s" % [RenderingServer.get_video_adapter_name(), get_window().size, FileAccess.open("/proc/loadavg", FileAccess.READ).get_line().left(14)])
	print("| men | view | FPS | 1% low | worst ms | GPU ms | render CPU ms | tick avg | tick max | sim/frame | draw/frame | hud+sound | draws | Mtris | alive |")
	_next()

func _next() -> void:
	if _battle: _battle.queue_free(); _battle = null; await get_tree().process_frame
	if _todo.is_empty(): get_tree().quit(); return
	_men = int(_todo.pop_front()); _view = 0; _clock = 0.0
	_battle = Battle.new(); _battle.bot = self
	UnitLibrary.surfaces = not _more.has("nomaps")
	_battle.options.merge({"map": "L04", "mode": "M06", "army": _men, "race": "human", "enemy_race": "necropolis", "seed": 5}, true); _battle.options.merge(_more, true)
	if _more.has("all"): # every kind alike, and a hero on the enemy's side
		var n := PackedInt32Array(); n.resize(16); n.fill(_men / 30); _battle.options.counts = [n, n]; _battle.options.heroes = [true, true]
	var t := Time.get_ticks_msec(); add_child(_battle)
	if _more.has("nohud"): _battle.hud.visible = false; _battle.hud.process_mode = Node.PROCESS_MODE_DISABLED; _battle.hud.get_parent().visible = false; Settings.marks = false
	if _more.has("nomap"): Settings.map = 0; _battle.hud.chart.place(0, _battle.hud.size); _battle.hud.chart.visible = false
	if _more.has("nomarks"): Settings.marks = false
	_battle.sim.clash(2, .5); _battle.sim.cheat(true)
	for i in 60: _battle.sim.step()
	print("%d men ready after %d ms" % [_men, Time.get_ticks_msec() - t]); _reset()

func _reset() -> void:
	_frames.clear(); _sum.clear(); _clock = 0.0; _battle.sim.take_tick_stats(); _battle.sim.take_probe()

## Called by the battle instead of the player's own hands.
func play(b: Battle, dt: float) -> void:
	var now := Time.get_ticks_usec(); var p := b.player
	p.state = b.sim.player_state(b._acc / Battle.TICK); p.hands.position = Vector3(0, 0, 50) # out of the picture
	var flag: Vector3 = b.sim.places().flags[2]
	if _at == Vector3.ZERO or _clock < WARM and _clock + dt >= WARM: # where most men of both sides stand together
		var e: Vector4 = b.sim.thick(flag.x, flag.z); _at = Vector3(e.x, e.y, e.z)
	if _views[_view] == "fight":
		var q := _at + Vector3(cos(_clock * .15), 0, sin(_clock * .15)) * 14.0; q.y = b.sim.height(q.x, q.z) + 1.8
		var beasts := b.sim.beasts(1.0)
		for i in range(0, beasts.size(), 10): # not inside an elephant
			var o := Vector3(beasts[i + 2], q.y, beasts[i + 4]); if o.distance_to(q) < 11.0: q = o + (q - o).normalized() * 11.0
		p.cam.position = q; p.cam.look_at(_at + Vector3(0, 1.4, 0))
	else: p.cam.position = _at + Vector3(-70, 45, 110); p.cam.look_at(_at)
	p.cam.fov = 80
	_clock += dt
	if _clock > WARM + .5:
		if _frames.is_empty() and _last: b.sim.take_tick_stats(); b.sim.take_probe()
		_frames.append((now - _last) / 1000.0)
		if _more.has("slow") and now - _last > 30000: print("  slow: %.0f ms | scripts of the last frame, us %s look %s gpu %.1f cpu %.1f" % [_frames[-1], b.spent, b._slow > .08, RenderingServer.viewport_get_measured_render_time_gpu(_rid), RenderingServer.viewport_get_measured_render_time_cpu(_rid) + RenderingServer.get_frame_setup_time_cpu()])
		_add("gpu", RenderingServer.viewport_get_measured_render_time_gpu(_rid)); _add("cpu", RenderingServer.viewport_get_measured_render_time_cpu(_rid) + RenderingServer.get_frame_setup_time_cpu())
		_add("bot", b.spent[0] / 1000.0); _add("events", b.spent[2] / 1000.0); _add("men", b.army.spent.x / 1000.0); _add("beasts", b.army.spent.y / 1000.0)
		_add("sim", b.spent[1] / 1000.0); _add("draw", b.spent[3] / 1000.0); _add("hud", b.spent[4] / 1000.0)
	_last = now
	if _clock > WARM + LONG: _report(b)

func _add(k: String, v: float) -> void: _sum[k] = _sum.get(k, 0.0) + v

func _report(b: Battle) -> void:
	var s := _frames.duplicate(); s.sort(); var n := s.size(); var sum := 0.0; var low := 0.0
	for v in s: sum += v
	var tail := s.slice(mini(int(n * .99), n - 1))
	for v in tail: low += v
	var t := b.sim.take_tick_stats(); var parts := b.sim.take_probe(); var alive: Vector2i = b.sim.match_state().alive
	print("| %d | %s | %.0f | %.0f | %.0f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %d | %.2f | %d+%d |" % [_men, _views[_view], 1000 * n / sum, 1000 * tail.size() / low, s[-1], _sum.gpu / n, _sum.cpu / n, t.x, t.y, _sum.sim / n, _sum.draw / n, _sum.hud / n,
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, alive.x, alive.y])
	var whole := 0.0
	for k: String in parts: whole += parts[k]
	var line := "  tick by part, ms:"
	for k: String in parts: line += " %s %.2f" % [k, parts[k] / maxf(whole, .001) * t.x]
	line += " | waiting for the tick %.1f, events %.1f, drawing men %.1f, beasts %.1f ms a frame" % [_sum.bot / n, _sum.events / n, _sum.men / n, _sum.beasts / n]
	print(line, " | events a tick ", b.sim.take_events().size() / 6)
	if _folder: b.get_viewport().get_texture().get_image().save_png("%s/bench_%d_%s.png" % [_folder, _men, _views[_view]])
	_view += 1; _at = Vector3.ZERO
	if _view == _views.size(): _next.call_deferred()
	else: _reset()
	_last = 0
