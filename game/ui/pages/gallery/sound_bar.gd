extends Control
## The one player of the gallery: play and stop, where it is and how long, so nothing sounds without a control.

signal sounding(on: bool)

const Kit := preload("res://ui/kit/kit.gd")
const Board := preload("res://ui/kit/board.gd")
const Plaque := preload("res://ui/kit/plaque.gd")
const Rail := preload("res://ui/kit/rail.gd")
const BUS := {"Music": "Music", "Effects": "Effects", "Voices": "Voices"}

var race := "human"
var player := AudioStreamPlayer.new()
var button: Button
var title: Label
var time: Label
var rail: HSlider
var _on := false


func _ready() -> void:
	var sheet: Control = Board.new()
	sheet.race = race
	sheet.size = size
	add_child(sheet)
	add_child(player)
	button = Plaque.make("token", race, "Play", Vector2(120, 52))
	button.position = Vector2(44, (size.y - 52) * .5)
	button.pressed.connect(func() -> void:
		if player.playing: player.stop()
		elif player.stream: player.play())
	add_child(button)
	title = sheet.write("Choose a sound", Vector2(188, 24), 24, Kit.bold)
	title.size = Vector2(size.x - 232, 30)
	title.clip_text = true
	rail = Rail.new()
	rail.race = race
	rail.custom_minimum_size = Vector2(size.x - 370, 44)
	rail.size = rail.custom_minimum_size
	rail.position = Vector2(182, 58)
	rail.step = .01
	rail.value_changed.connect(func(v: float) -> void:
		if player.playing: player.seek(v))
	add_child(rail)
	time = sheet.write("", Vector2(size.x - 176, 66), 24, Kit.bold)
	time.size.x = 130
	time.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT


func play(item: Dictionary) -> void:
	var s: AudioStreamOggVorbis = load(item.file).duplicate()
	s.loop = item.kind == "Music"
	player.stop()
	player.stream = s
	player.bus = BUS.get(item.kind, "Master")
	title.text = item.name
	rail.max_value = s.get_length()
	rail.set_value_no_signal(0)
	player.play()


func _process(_delta: float) -> void:
	if player.playing != _on:
		_on = player.playing
		button.caption = "Stop" if _on else "Play"
		button.queue_redraw()
		sounding.emit(_on)
	if not player.stream: return
	var at := player.get_playback_position() if player.playing else 0.0
	rail.set_value_no_signal(at)
	rail.queue_redraw()
	time.text = "%s / %s" % [Kit.clock(at), Kit.clock(ceilf(player.stream.get_length()))]
