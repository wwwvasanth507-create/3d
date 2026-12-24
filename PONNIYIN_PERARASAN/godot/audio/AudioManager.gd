extends Node
## Complete V4 Game Audio Manager (7 buses: Master, Dialogue, Music, Ambience, Footsteps, Combat, UI).
## - Loads persistent audio settings & voice/UI language from user://audio_settings.json
## - Plays AI-generated Apache-2.0 Tamil (Piper ValluvarNeural) & English (Kokoro) dialogue OGGs synced to lip-sync energy
## - Smooth music crossfades (FluidSynth GeneralUser-GS orchestral scores) + automatic dialogue ducking
## - Surface-aware 4-variation non-repeating footsteps (dirt / stone / grass / wood), Combat weapon SFX, UI SFX, and 3D world ambience helpers

signal settings_changed()
signal language_changed(lang: String)
signal dialogue_started(line_id: String, duration: float)
signal dialogue_finished()

const SETTINGS_PATH := "user://audio_settings.json"
const BUS_NAMES := ["Master", "Dialogue", "Music", "Ambience", "Footsteps", "Combat", "UI"]

var volumes := {
	"Master": 0.90,
	"Dialogue": 1.00,
	"Music": 0.72,
	"Ambience": 0.65,
	"Footsteps": 0.85,
	"Combat": 0.88,
	"UI": 0.72,
}
var muted: bool = false
var voice_language: String = "ta" # "ta" or "en"

var _music_a: AudioStreamPlayer = null
var _music_b: AudioStreamPlayer = null
var _music_active_a: bool = true
var _current_music: String = ""
var _music_target_db: float = -1.5
var _duck_amount: float = 0.0 # 0.0=normal, 1.0=ducked for dialogue

var _amb_player: AudioStreamPlayer = null
var _current_amb: String = ""
var _dlg_player: AudioStreamPlayer = null
var _sfx_pool: Array[AudioStreamPlayer] = []
var _ui_player: AudioStreamPlayer = null
var _last_step_var: int = 0
var _stream_cache: Dictionary = {}
var _headless: bool = false
var _dialogue_energy: float = 0.0

func _ready() -> void:
	_headless = (DisplayServer.get_name() == "headless")
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_buses()
	_load_settings()

	_music_a = _make_player("MusicA", "Music")
	_music_b = _make_player("MusicB", "Music")
	_amb_player = _make_player("AmbienceMain", "Ambience")
	_dlg_player = _make_player("DialogueMain", "Dialogue")
	_dlg_player.finished.connect(func(): dialogue_finished.emit())
	_ui_player = _make_player("UIPlayer", "UI")

	for i in range(6):
		_sfx_pool.append(_make_player("SFX_%d" % i, "Combat"))

	apply_all_volumes()

func _ensure_buses() -> void:
	var layout_path := "res://audio/default_bus_layout.tres"
	if ResourceLoader.exists(layout_path):
		var layout := load(layout_path) as AudioBusLayout
		if layout:
			AudioServer.set_bus_layout(layout)
	for bname in BUS_NAMES:
		if AudioServer.get_bus_index(bname) == -1:
			var idx := AudioServer.bus_count
			AudioServer.add_bus(idx)
			AudioServer.set_bus_name(idx, bname)
			AudioServer.set_bus_send(idx, "Master")

func _make_player(nm: String, bus_name: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.name = nm
	p.bus = bus_name
	add_child(p)
	return p

func _load_stream(res_path: String, looping: bool = false) -> AudioStream:
	if res_path == "" or not ResourceLoader.exists(res_path):
		return null
	if not _stream_cache.has(res_path):
		var s := load(res_path) as AudioStream
		if s:
			if s is AudioStreamOggVorbis:
				s.loop = looping
			elif s is AudioStreamWAV and looping:
				s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		_stream_cache[res_path] = s
	return _stream_cache[res_path] as AudioStream

func set_bus_volume(bus_name: String, lin: float) -> void:
	if not volumes.has(bus_name):
		return
	volumes[bus_name] = clampf(lin, 0.0, 1.0)
	_apply_bus(bus_name)
	save_settings()
	settings_changed.emit()

func set_muted(m: bool) -> void:
	muted = m
	var idx := AudioServer.get_bus_index("Master")
	if idx >= 0:
		AudioServer.set_bus_mute(idx, muted)
	save_settings()
	settings_changed.emit()

func set_language(lang: String) -> void:
	var l := "en" if lang == "en" else "ta"
	if l == voice_language:
		return
	voice_language = l
	# Synchronize subtitle mode cleanly so Tamil voice pairs with Tamil/Both, English with English/Both
	if is_instance_valid(GameState):
		GameState.subtitle_mode = 1 if l == "ta" else 2
	save_settings()
	language_changed.emit(l)

func apply_all_volumes() -> void:
	for bname in BUS_NAMES:
		_apply_bus(bname)
	var midx := AudioServer.get_bus_index("Master")
	if midx >= 0:
		AudioServer.set_bus_mute(midx, muted)

func _apply_bus(bus_name: String) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx < 0:
		return
	var v: float = float(volumes.get(bus_name, 0.8))
	var db := linear_to_db(maxf(v, 0.0001)) if v > 0.001 else -80.0
	AudioServer.set_bus_volume_db(idx, db)

func save_settings() -> void:
	var f := FileAccess.open(SETTINGS_PATH, FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify({"volumes": volumes, "muted": muted, "voice_language": voice_language}, "\t"))
	f.close()

func _load_settings() -> void:
	if not FileAccess.file_exists(SETTINGS_PATH):
		return
	var f := FileAccess.open(SETTINGS_PATH, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	if parsed.has("volumes") and typeof(parsed["volumes"]) == TYPE_DICTIONARY:
		for k in parsed["volumes"].keys():
			if volumes.has(k):
				volumes[k] = clampf(float(parsed["volumes"][k]), 0.0, 1.0)
	muted = bool(parsed.get("muted", false))
	voice_language = "en" if str(parsed.get("voice_language", "ta")) == "en" else "ta"

# ---------------- MUSIC & AMBIENCE ----------------
func play_music(track_name: String, fade_sec: float = 1.4) -> void:
	if track_name == _current_music:
		return
	var path := "res://audio/music/%s.ogg" % track_name
	var s := _load_stream(path, true)
	if s == null:
		return
	_current_music = track_name
	if _headless:
		return
	var next_p := _music_b if _music_active_a else _music_a
	var prev_p := _music_a if _music_active_a else _music_b
	_music_active_a = not _music_active_a
	next_p.stream = s
	next_p.volume_db = -36.0
	next_p.play()
	var tw := create_tween().set_parallel(true)
	tw.tween_property(next_p, "volume_db", _music_target_db, fade_sec)
	if prev_p.playing:
		tw.tween_property(prev_p, "volume_db", -42.0, fade_sec)
		tw.chain().tween_callback(prev_p.stop)

func play_ambience(amb_name: String) -> void:
	if amb_name == _current_amb:
		return
	var s := _load_stream("res://audio/ambience/%s.ogg" % amb_name, true)
	if s == null:
		return
	_current_amb = amb_name
	if _headless:
		return
	_amb_player.stream = s
	_amb_player.volume_db = -4.0
	_amb_player.play()

func create_3d_emitter(parent: Node3D, res_path: String, max_dist: float = 28.0, vol_db: float = -3.0, bus_name: String = "Ambience", looping: bool = true) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.bus = bus_name
	p.volume_db = vol_db
	p.max_distance = max_dist
	p.unit_size = 7.0
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	var s := _load_stream(res_path, looping)
	if s:
		p.stream = s
		parent.add_child(p)
		if not _headless:
			p.play()
	else:
		parent.add_child(p)
	return p

# ---------------- DIALOGUE VOICE ----------------
func play_dialogue(line_id: String, force_lang: String = "") -> float:
	var lang := force_lang if (force_lang == "ta" or force_lang == "en") else voice_language
	var path := "res://audio/voices/%s/m001_%s.ogg" % [lang, line_id]
	if not ResourceLoader.exists(path):
		# Honest fallback check: try alternate language only if explicitly requested elsewhere; warn clearly!
		push_warning("[AudioManager] Missing voice file: %s" % path)
		return 0.0
	var s := _load_stream(path, false)
	if s == null:
		return 0.0
	var dur := maxf(0.5, s.get_length())
	if not _headless:
		_dlg_player.stream = s
		_dlg_player.volume_db = 0.0
		_dlg_player.play()
	dialogue_started.emit(line_id, dur)
	return dur

func stop_dialogue() -> void:
	if _dlg_player and _dlg_player.playing:
		_dlg_player.stop()
	_dialogue_energy = 0.0
	dialogue_finished.emit()

func is_dialogue_playing() -> bool:
	return _dlg_player != null and _dlg_player.playing

func get_dialogue_energy() -> float:
	return _dialogue_energy

func get_voice_duration(line_id: String, force_lang: String = "") -> float:
	var lang := force_lang if (force_lang == "ta" or force_lang == "en") else voice_language
	var s := _load_stream("res://audio/voices/%s/m001_%s.ogg" % [lang, line_id], false)
	return s.get_length() if s else 0.0

# ---------------- SFX & UI ----------------
func _play_sfx(sfx_name: String, vol_db: float = 0.0, pitch_var: float = 0.05, bus_name: String = "Combat") -> void:
	if _headless:
		return
	var s := _load_stream("res://audio/sfx/%s.ogg" % sfx_name, false)
	if s == null:
		return
	for p in _sfx_pool:
		if not p.playing:
			p.bus = bus_name
			p.stream = s
			p.volume_db = vol_db
			p.pitch_scale = randf_range(1.0 - pitch_var, 1.0 + pitch_var)
			p.play()
			return
	_sfx_pool[0].bus = bus_name
	_sfx_pool[0].stream = s
	_sfx_pool[0].volume_db = vol_db
	_sfx_pool[0].play()

func _play_ui(ui_name: String, vol_db: float = -2.0) -> void:
	if _headless:
		return
	var s := _load_stream("res://audio/sfx/%s.ogg" % ui_name, false)
	if s:
		_ui_player.stream = s
		_ui_player.volume_db = vol_db
		_ui_player.play()

func play_footstep(surface: String = "dirt", sprinting: bool = false) -> void:
	var idx := 1 + (_last_step_var % 4)
	var candidate := randi_range(1, 4)
	if candidate != _last_step_var:
		idx = candidate
	else:
		idx = 1 + (candidate % 4)
	_last_step_var = idx
	var sf_clean := surface if surface in ["dirt", "stone", "grass", "wood"] else "dirt"
	var sname := "step_%s_%d" % [sf_clean, idx]
	_play_sfx(sname, -3.5 if sprinting else -7.5, 0.08, "Footsteps")

func play_sword_draw() -> void: _play_sfx("sword_draw", -2.0, 0.04, "Combat")
func play_sword_slash() -> void: _play_sfx("sword_swing", -1.5, 0.08, "Combat")
func play_sword_impact() -> void: _play_sfx("sword_impact_wood", 0.0, 0.06, "Combat")
func play_sword_clash() -> void: _play_sfx("sword_metal_clash", 0.0, 0.05, "Combat")
func play_shield_block() -> void: _play_sfx("shield_block", -1.0, 0.05, "Combat")
func play_hit_react() -> void: _play_sfx("hurt", -2.0, 0.05, "Combat")
func play_cloth_rustle() -> void: _play_sfx("cloth_rustle", -11.0, 0.08, "Footsteps")
func play_jewellery_clink() -> void: _play_sfx("jewellery_clink", -13.0, 0.08, "Footsteps")

func play_ui_click() -> void: _play_ui("ui_click", -4.0)
func play_ui_open() -> void: _play_ui("ui_open", -3.0)
func play_ui_close() -> void: _play_ui("ui_close", -3.0)
func play_interact() -> void: _play_ui("interact_chime", -3.0)
func play_save() -> void: _play_ui("ui_save", -2.0)
func play_error() -> void: _play_ui("ui_error", -3.0)
func play_mission_update() -> void: _play_ui("mission_update", -1.0)
func play_mission_complete() -> void: _play_ui("mission_complete_sfx", 0.0)

func _process(delta: float) -> void:
	if _headless:
		return
	var speaking := is_dialogue_playing()
	_duck_amount = lerpf(_duck_amount, 1.0 if speaking else 0.0, clampf(delta * 6.0, 0.0, 1.0))

	# Dynamic ducking on Music & Ambience buses during spoken dialogue
	var m_idx := AudioServer.get_bus_index("Music")
	if m_idx >= 0:
		var base_m: float = float(volumes.get("Music", 0.72))
		var m_db := (linear_to_db(maxf(base_m, 0.0001)) if base_m > 0.001 else -80.0) - _duck_amount * 7.5
		AudioServer.set_bus_volume_db(m_idx, m_db)
	var a_idx := AudioServer.get_bus_index("Ambience")
	if a_idx >= 0:
		var base_a: float = float(volumes.get("Ambience", 0.65))
		var a_db := (linear_to_db(maxf(base_a, 0.0001)) if base_a > 0.001 else -80.0) - _duck_amount * 5.0
		AudioServer.set_bus_volume_db(a_idx, a_db)

	# Smooth lip-sync envelope from live Dialogue bus peak energy!
	if speaking:
		var d_idx := AudioServer.get_bus_index("Dialogue")
		var pk_db := AudioServer.get_bus_peak_volume_left_db(d_idx, 0) if d_idx >= 0 else -60.0
		var norm := clampf(inverse_lerp(-42.0, -4.0, pk_db), 0.0, 1.0)
		_dialogue_energy = lerpf(_dialogue_energy, norm, clampf(delta * 20.0, 0.0, 1.0))
	else:
		_dialogue_energy = lerpf(_dialogue_energy, 0.0, clampf(delta * 14.0, 0.0, 1.0))
