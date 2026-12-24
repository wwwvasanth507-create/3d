extends Node
## V3 Bilingual Tamil + English subtitle manager synchronized with real AI-generated
## Apache-2.0 voice audio via AudioManager (never cuts off spoken dialogue prematurely!).

signal subtitle_shown(payload: Dictionary)
signal subtitle_hidden()

var _lines: Dictionary = {}
var _hide_timer: float = 0.0
var last_line_id: String = ""

func _ready() -> void:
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

func show_line(line_id: String, override_duration: float = -1.0, play_voice: bool = true) -> bool:
	if not _lines.has(line_id):
		return false
	last_line_id = line_id
	var entry: Dictionary = _lines[line_id]
	var voice_dur := 0.0
	if play_voice and is_instance_valid(AudioManager):
		voice_dur = AudioManager.play_dialogue(line_id)
	var fallback_dur := float(entry.get("duration", 5.5))
	if override_duration > 0.0:
		_hide_timer = maxf(override_duration, voice_dur + 0.35)
	elif voice_dur > 0.1:
		_hide_timer = voice_dur + 0.45
	else:
		_hide_timer = fallback_dur
	subtitle_shown.emit(entry)
	return true

func clear_subtitle() -> void:
	_hide_timer = 0.0
	if is_instance_valid(AudioManager):
		AudioManager.stop_dialogue()
	subtitle_hidden.emit()

func _process(delta: float) -> void:
	if _hide_timer > 0.0:
		_hide_timer -= delta
		if _hide_timer <= 0.0:
			subtitle_hidden.emit()
