extends Node
## Records the music and the other sounds of a battle apart: `scripts/sound_probe.sh <seconds> <folder> [key=value ...]`
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var seconds := float(args[0]); var folder := args[1]
	Engine.max_fps = 60; Settings.load(); Settings.apply()
	var bot: RefCounted = load("res://tests/bot.gd").new(1e9, folder); bot._shots = 1000000
	var b := Battle.new(); b.options.merge(bot.options(Array(args.slice(2))), true); b.bot = bot; add_child(b)
	var recorders := {}
	for bus in ["Music", "Effects", "Voices"]:
		var r := AudioEffectRecord.new(); AudioServer.add_bus_effect(AudioServer.get_bus_index(bus), r); r.set_recording_active(true); recorders[bus] = r
	var t := 0.0; var mood := "?"; var begin := Time.get_ticks_msec()
	while t < seconds:
		await get_tree().process_frame
		t = (Time.get_ticks_msec() - begin) / 1000.0
		var s := b.sounds; var now := "%s %s" % [s._state, s._heard.get("", "")]
		if now != mood: mood = now; print("%6.1f  %s   near %s far %s" % [t, now, b._near, b._near_far])
	for bus: String in recorders:
		var wav: AudioStreamWAV = recorders[bus].get_recording(); wav.save_to_wav("%s/%s.wav" % [folder, bus.to_lower()])
		print(bus, " bus at ", AudioServer.get_bus_volume_db(AudioServer.get_bus_index(bus)))
	get_tree().quit()
