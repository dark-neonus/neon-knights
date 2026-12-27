extends RefCounted
## With NK_SPIKES=<ms> in the environment: says where the time went in every frame longer than that. Off otherwise.
## `cpu` is the time the main thread ran, `queued` the time it waited for a free core (the computer's); the rest it slept, on the card or a tick.
const PARTS := ["player", "sim", "events", "draw", "ui"]
var limit := 40.0
var _b: Battle
var _at := {} # moment -> [wall us, cpu ms, queued ms]
var _count := {}
var _events := {}

static func wanted() -> bool: return OS.get_environment("NK_SPIKES") != ""

func _init(b: Battle) -> void:
	_b = b; limit = maxf(OS.get_environment("NK_SPIKES").to_float(), 1.0)
	b.sim.clash(0, 0.0) # moves nobody, but times the parts of the ticks
	RenderingServer.viewport_set_measure_render_time(b.get_viewport().get_viewport_rid(), true)
	b.get_tree().process_frame.connect(_mark.bind("start")); RenderingServer.frame_pre_draw.connect(_mark.bind("pre")); RenderingServer.frame_post_draw.connect(_mark.bind("post"))

func _mark(name: String) -> void:
	var s := FileAccess.open("/proc/thread-self/schedstat", FileAccess.READ)
	var v := s.get_line().split(" ") if s else PackedStringArray(["0", "0"])
	if name == "start" and _at.has("start"): _at["was"] = _at["start"]
	_at[name] = [Time.get_ticks_usec(), v[0].to_float() / 1e6, v[1].to_float() / 1e6]

func events(e: PackedFloat32Array) -> void:
	for i in range(0, e.size(), 6): _events[int(e[i])] = _events.get(int(e[i]), 0) + 1

func _span(a: String, b: String) -> float: return (_at[b][0] - _at[a][0]) / 1000.0 if _at.has(a) and _at.has(b) else 0.0

## Called at the start of the battle's frame: what is told here is the frame that has just ended.
func frame(clock: float) -> void:
	var last: Array = _at.get("battle", []); _mark("battle"); var now: Array = _at.battle
	var tick := _b.sim.take_tick_stats(); var parts := _b.sim.take_probe()
	var count := {"nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT), "res": Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)}
	for k: String in ["CANVAS", "MESH", "SURFACE", "DRAW", "SPECIALIZATION"]: count["pipe_" + k.to_lower()] = Performance.get_monitor(Performance["PIPELINE_COMPILATIONS_" + k])
	if last and (now[0] - last[0]) / 1000.0 > limit:
		var rid := _b.get_viewport().get_viewport_rid()
		var line := "SPIKE t=%.1f wall %.0f cpu %.0f queued %.0f |" % [clock, (now[0] - last[0]) / 1000.0, now[1] - last[1], now[2] - last[2]]
		var own := 0.0
		for i in 5: line += " %s %.1f" % [PARTS[i], _b.spent[i] / 1000.0]; own += _b.spent[i] / 1000.0
		line += " (men %.1f beasts %.1f) | other scripts %.1f draw %.1f present %.1f | gpu %.1f rcpu %.1f |" % [_b.army.spent.x / 1000.0, _b.army.spent.y / 1000.0, _span("was", "pre") - own, _span("pre", "post"), _span("post", "start"),
			RenderingServer.viewport_get_measured_render_time_gpu(rid), RenderingServer.viewport_get_measured_render_time_cpu(rid) + RenderingServer.get_frame_setup_time_cpu()]
		line += " tick %.0f:" % tick.y
		for k: String in parts: if parts[k] > 1.0: line += " %s %.0f" % [k, parts[k]]
		for k: String in count: if count[k] != _count.get(k, 0): line += " %s %+d" % [k, count[k] - _count.get(k, 0)]
		print(line, " | events ", _events)
	_count = count; _events = {}
