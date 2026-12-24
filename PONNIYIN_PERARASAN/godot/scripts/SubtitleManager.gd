extends Node
## Bilingual Tamil + English subtitle manager with [A]/[B]/[C] historical evidence badges
## and voice-acting audio slot playback (drops in real Tamil .ogg recordings automatically).

signal subtitle_shown(payload: Dictionary)
signal subtitle_hidden()

var _lines: Dictionary = {}
var _voice_player: AudioStreamPlayer = null
var _hide_timer: float = 0.0
var last_line_id: String = ""

func _ready() -> void:
	_voice_player = AudioStreamPlayer.new()
	add_child(_voice_player)
	_load_dialogue()

func _load_dialogue() -> void:
	var p := "res://localization/dialogue_mission_001.json"
	if not FileAccess.file_exists(p):
		return
	var f := FileAccess.open(p, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY:
		_lines = parsed.get("lines", {})

func get_line(line_id: String) -> Dictionary:
	return _lines.get(line_id, {})

func show_line(line_id: String, override_duration: float = -1.0) -> bool:
	if not _lines.has(line_id):
		return false
	last_line_id = line_id
	var entry: Dictionary = _lines[line_id]
	_hide_timer = override_duration if override_duration > 0.0 else float(entry.get("duration", 6.0))
	# Play real Tamil voice file automatically if present in res://audio/voices/
	var vpath := str(entry.get("voice_path", ""))
	if vpath != "" and ResourceLoader.exists(vpath) and DisplayServer.get_name() != "headless":
		_voice_player.stream = load(vpath) as AudioStream
		_voice_player.play()
	subtitle_shown.emit(entry)
	return true

func clear_subtitle() -> void:
	_hide_timer = 0.0
	if _voice_player and _voice_player.playing:
		_voice_player.stop()
	subtitle_hidden.emit()

func _process(delta: float) -> void:
	if _hide_timer > 0.0:
		_hide_timer -= delta
		if _hide_timer <= 0.0:
			subtitle_hidden.emit()
