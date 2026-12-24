extends Node

signal mission_updated()
signal toast_requested(msg: String)

const SAVE_PATH := "user://ponniyin_perarasan_save.json"

var player_node: Node3D = null
var health: float = 100.0
var max_health: float = 100.0
var stamina: float = 100.0
var max_stamina: float = 100.0
var pon_gold: int = 200
var subtitle_mode: int = 0 # 0=Both (Tamil+English), 1=Tamil Only, 2=English Only

# Mission 001: காவிரியின் மைந்தன்
var mission_stage: int = 0 # 0=Guard, 1=Canal, 2=Stele, 3=Training (3 hits), 4=Elder, 5=Complete
var training_hits: int = 0
var mission_complete: bool = false

# Touch inputs (Android)
var virtual_move_vec := Vector2.ZERO
var virtual_look_delta := Vector2.ZERO
var virtual_sprint := false
var virtual_jump := false
var virtual_attack := false
var virtual_interact := false

var _tamil_font: SystemFont = null

func get_tamil_font() -> Font:
	if _tamil_font == null:
		_tamil_font = SystemFont.new()
		_tamil_font.font_names = PackedStringArray(["Nirmala UI", "Noto Sans Tamil", "Latha", "Sans-Serif"])
	return _tamil_font

func get_objective_text() -> String:
	match mission_stage:
		0: return "பணி 001: காவிரியின் மைந்தன்\n[E] தளபதி வீரபாண்டியுடன் பேசுங்கள் / Speak with Captain Veerapandi"
		1: return "பணி 001: காவிரியின் மைந்தன்\n[E] காவிரி வாய்க்கால் கரையைப் பாருங்கள் / Inspect Kaveri Canal Bank"
		2: return "பணி 001: காவிரியின் மைந்தன்\n[E] கல்வெட்டைப் படியுங்கள் / Read Granite Inscription Stele [A]"
		3: return "பணி 001: காவிரியின் மைந்தன்\nவாள் பயிற்சி (%d/3) / Strike Training Post [J / Click]" % training_hits
		4: return "பணி 001: காவிரியின் மைந்தன்\n[E] பெரியவர் கந்தனைச் சந்தியுங்கள் / Speak with Elder Kandan"
		_: return "பணி 001 நிறைவுற்றது! / MISSION 001 COMPLETE (+100 பொன்)"

func advance_mission(new_stage: int) -> void:
	if new_stage > mission_stage:
		mission_stage = new_stage
		if mission_stage >= 5 and not mission_complete:
			mission_complete = true
			pon_gold += 100
		mission_updated.emit()

func register_training_hit() -> void:
	if mission_stage == 3:
		training_hits = mini(3, training_hits + 1)
		mission_updated.emit()
		if training_hits >= 3:
			advance_mission(4)
			SubtitleManager.show_line("training_done")

func cycle_subtitle_mode() -> void:
	subtitle_mode = (subtitle_mode + 1) % 3

func save_game(path: String = SAVE_PATH) -> bool:
	var p_pos := Vector3.ZERO
	if is_instance_valid(player_node):
		p_pos = player_node.global_position
	var data := {
		"version": 1,
		"player_pos": [p_pos.x, p_pos.y, p_pos.z],
		"health": health,
		"stamina": stamina,
		"pon_gold": pon_gold,
		"mission_stage": mission_stage,
		"training_hits": training_hits,
		"mission_complete": mission_complete,
		"subtitle_mode": subtitle_mode,
		"quality": QualityManager.current_preset,
	}
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	toast_requested.emit("சேமிக்கப்பட்டது / Game Saved")
	return true

func load_game(path: String = SAVE_PATH) -> bool:
	if not FileAccess.file_exists(path):
		toast_requested.emit("சேமிப்புக் கோப்பு இல்லை / No save found")
		return false
	var f := FileAccess.open(path, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return false
	health = float(parsed.get("health", 100.0))
	stamina = float(parsed.get("stamina", 100.0))
	pon_gold = int(parsed.get("pon_gold", 200))
	mission_stage = int(parsed.get("mission_stage", 0))
	training_hits = int(parsed.get("training_hits", 0))
	mission_complete = bool(parsed.get("mission_complete", false))
	subtitle_mode = int(parsed.get("subtitle_mode", 0))
	QualityManager.apply_preset(str(parsed.get("quality", "High")))
	if parsed.has("player_pos") and is_instance_valid(player_node):
		var a = parsed["player_pos"]
		if typeof(a) == TYPE_ARRAY and a.size() == 3:
			player_node.global_position = Vector3(float(a[0]), float(a[1]), float(a[2]))
	mission_updated.emit()
	toast_requested.emit("ஏற்றப்பட்டது / Game Loaded")
	return true
