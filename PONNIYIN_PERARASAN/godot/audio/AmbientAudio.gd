extends Node
## Lightweight zero-cost procedural environmental & gameplay sound synthesizer.
## Provides wind, distance-attenuated Kaveri river stream, birdsong chirps, footsteps & sword foley.

var _player: AudioStreamPlayer = null
var _pb: AudioStreamGeneratorPlayback = null
var _sample_rate: float = 22050.0
var _muted: bool = false
var _volume: float = 0.65
var _wind_phase: float = 0.0
var _water_gain: float = 0.05
var _bird_timer: float = 2.0
var _bird_active: float = 0.0
var _bird_freq: float = 2400.0
var _bird_phase: float = 0.0
var _step_env: float = 0.0
var _sword_env: float = 0.0
var _sword_phase: float = 0.0

func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = _sample_rate
	gen.buffer_length = 0.12
	_player = AudioStreamPlayer.new()
	_player.stream = gen
	_player.volume_db = -14.0
	add_child(_player)
	_player.play()
	_pb = _player.get_stream_playback() as AudioStreamGeneratorPlayback

func set_muted(m: bool) -> void:
	_muted = m

func set_volume(v: float) -> void:
	_volume = clampf(v, 0.0, 1.0)
	if _player:
		_player.volume_db = linear_to_db(maxf(_volume, 0.001)) - 10.0

func play_footstep() -> void:
	_step_env = 1.0

func play_sword_slash() -> void:
	_sword_env = 1.0

func _process(delta: float) -> void:
	if DisplayServer.get_name() == "headless" or _muted or _pb == null:
		return
	# Attenuate Kaveri river stream softly based on distance to canal (x ≈ -28)
	if is_instance_valid(GameState.player_node):
		var d_canal := absf(GameState.player_node.global_position.x + 28.0)
		_water_gain = lerpf(0.11, 0.012, clampf(d_canal / 34.0, 0.0, 1.0))

	_bird_timer -= delta
	if _bird_timer <= 0.0 and QualityManager.current_time_preset != "Night":
		_bird_timer = randf_range(3.5, 8.5)
		_bird_active = 0.22
		_bird_freq = randf_range(2100.0, 3200.0)

	var frames := _pb.get_frames_available()
	for i in range(frames):
		var dt := 1.0 / _sample_rate
		_wind_phase += dt * 0.22
		var wind := (randf() * 2.0 - 1.0) * (0.018 + 0.012 * sin(_wind_phase * TAU))
		var water := (randf() * 2.0 - 1.0) * _water_gain * 0.45

		var bird := 0.0
		if _bird_active > 0.0:
			_bird_active -= dt
			_bird_phase += dt * (_bird_freq + sin(_bird_active * 48.0) * 380.0)
			bird = sin(_bird_phase * TAU) * minf(_bird_active * 8.0, 1.0) * 0.055

		var step := 0.0
		if _step_env > 0.001:
			_step_env *= 0.996
			step = (randf() * 2.0 - 1.0) * _step_env * 0.09

		var sw := 0.0
		if _sword_env > 0.001:
			_sword_env *= 0.9975
			_sword_phase += dt * (280.0 + _sword_env * 520.0)
			sw = ((randf() * 2.0 - 1.0) * 0.65 + sin(_sword_phase * TAU) * 0.35) * _sword_env * 0.16

		var s := clampf((wind + water + bird + step + sw) * _volume, -0.8, 0.8)
		_pb.push_frame(Vector2(s, s))
