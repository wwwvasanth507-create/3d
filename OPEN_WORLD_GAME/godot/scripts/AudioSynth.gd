extends Node
## Lightweight procedural sound synthesizer (zero external copyrighted audio files).

var _engine_player: AudioStreamPlayer = null
var _engine_playback: AudioStreamGeneratorPlayback = null
var _rain_player: AudioStreamPlayer = null
var _rain_playback: AudioStreamGeneratorPlayback = null
var _engine_phase: float = 0.0
var _engine_rpm: float = 0.0
var _engine_active: bool = false
var _rain_intensity: float = 0.0
var _muted: bool = false
var _sample_rate: float = 22050.0

func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var eng_gen := AudioStreamGenerator.new()
	eng_gen.mix_rate = _sample_rate
	eng_gen.buffer_length = 0.1
	_engine_player = AudioStreamPlayer.new()
	_engine_player.stream = eng_gen
	_engine_player.volume_db = -18.0
	add_child(_engine_player)
	_engine_player.play()
	_engine_playback = _engine_player.get_stream_playback() as AudioStreamGeneratorPlayback

	var rain_gen := AudioStreamGenerator.new()
	rain_gen.mix_rate = _sample_rate
	rain_gen.buffer_length = 0.12
	_rain_player = AudioStreamPlayer.new()
	_rain_player.stream = rain_gen
	_rain_player.volume_db = -20.0
	add_child(_rain_player)
	_rain_player.play()
	_rain_playback = _rain_player.get_stream_playback() as AudioStreamGeneratorPlayback

func set_engine_state(active: bool, speed_kmh: float) -> void:
	_engine_active = active
	_engine_rpm = clampf(speed_kmh / 140.0, 0.0, 1.0)

func set_rain_intensity(intensity: float) -> void:
	_rain_intensity = clampf(intensity, 0.0, 1.0)

func set_muted(m: bool) -> void:
	_muted = m

func _process(_delta: float) -> void:
	if DisplayServer.get_name() == "headless" or _muted:
		return
	if _engine_playback:
		var frames := _engine_playback.get_frames_available()
		var freq := 52.0 + _engine_rpm * 115.0
		var amp := 0.20 if _engine_active else 0.0
		for i in range(frames):
			_engine_phase = fmod(_engine_phase + freq / _sample_rate, 1.0)
			var s := (sin(_engine_phase * TAU) * 0.6 + sin(_engine_phase * TAU * 2.0) * 0.28 + sin(_engine_phase * TAU * 3.0) * 0.12) * amp
			_engine_playback.push_frame(Vector2(s, s))
	if _rain_playback:
		var rframes := _rain_playback.get_frames_available()
		var ramp := _rain_intensity * 0.12
		for i in range(rframes):
			var n := (randf() * 2.0 - 1.0) * ramp
			_rain_playback.push_frame(Vector2(n, n))
