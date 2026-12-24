extends CanvasLayer
## Sleek, unobstructed Tamil + English HUD (zero giant center text!).

var _obj_lbl: Label = null
var _stats_lbl: Label = null
var _hp_bar: ProgressBar = null
var _st_bar: ProgressBar = null
var _prompt_panel: PanelContainer = null
var _prompt_lbl: Label = null
var _sub_panel: PanelContainer = null
var _sub_speaker: Label = null
var _sub_body: Label = null
var _toast_lbl: Label = null
var _toast_timer: float = 0.0

func _ready() -> void:
	layer = 10
	GameState.mission_updated.connect(_refresh_obj)
	GameState.toast_requested.connect(_show_toast)
	SubtitleManager.subtitle_shown.connect(_on_sub_shown)
	SubtitleManager.subtitle_hidden.connect(_on_sub_hidden)
	_build()
	_refresh_obj()

func _glass_style(border_col: Color, alpha: float = 0.72) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.045, 0.035, alpha)
	sb.corner_radius_top_left = 7; sb.corner_radius_top_right = 7
	sb.corner_radius_bottom_left = 7; sb.corner_radius_bottom_right = 7
	sb.border_width_left = 1; sb.border_width_right = 1
	sb.border_width_top = 1; sb.border_width_bottom = 1
	sb.border_color = border_col
	sb.content_margin_left = 12; sb.content_margin_right = 12
	sb.content_margin_top = 7; sb.content_margin_bottom = 7
	return sb

func _build() -> void:
	var font := GameState.get_tamil_font()

	# Compact top-left status card
	var pl := PanelContainer.new()
	pl.offset_left = 16; pl.offset_top = 14; pl.offset_right = 310; pl.offset_bottom = 98
	pl.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.52)))
	add_child(pl)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 3)
	pl.add_child(vb)

	var t := Label.new()
	t.text = "ராஜராஜ சோழன் I • பொன்னியின் பேரரசன்"
	t.add_theme_font_override("font", font); t.add_theme_font_size_override("font_size", 12)
	t.modulate = Color(0.98, 0.84, 0.44)
	vb.add_child(t)

	_stats_lbl = Label.new()
	_stats_lbl.add_theme_font_override("font", font); _stats_lbl.add_theme_font_size_override("font_size", 11)
	_stats_lbl.modulate = Color(0.88, 0.86, 0.80)
	vb.add_child(_stats_lbl)

	_hp_bar = ProgressBar.new(); _hp_bar.show_percentage = false; _hp_bar.custom_minimum_size = Vector2(210, 6)
	var hf := StyleBoxFlat.new(); hf.bg_color = Color(0.78, 0.22, 0.18)
	hf.corner_radius_top_left = 3; hf.corner_radius_top_right = 3; hf.corner_radius_bottom_left = 3; hf.corner_radius_bottom_right = 3
	_hp_bar.add_theme_stylebox_override("fill", hf)
	vb.add_child(_hp_bar)

	_st_bar = ProgressBar.new(); _st_bar.show_percentage = false; _st_bar.custom_minimum_size = Vector2(210, 5)
	var sf := StyleBoxFlat.new(); sf.bg_color = Color(0.88, 0.68, 0.22)
	sf.corner_radius_top_left = 3; sf.corner_radius_top_right = 3; sf.corner_radius_bottom_left = 3; sf.corner_radius_bottom_right = 3
	_st_bar.add_theme_stylebox_override("fill", sf)
	vb.add_child(_st_bar)

	# Compact top-right mission objective card
	var pr := PanelContainer.new()
	pr.anchor_left = 1.0; pr.anchor_right = 1.0
	pr.offset_left = -338; pr.offset_top = 14; pr.offset_right = -16; pr.offset_bottom = 86
	pr.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.52)))
	add_child(pr)
	_obj_lbl = Label.new()
	_obj_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_obj_lbl.add_theme_font_override("font", font); _obj_lbl.add_theme_font_size_override("font_size", 11)
	_obj_lbl.modulate = Color(0.96, 0.92, 0.80)
	pr.add_child(_obj_lbl)

	# Sleek proximity interaction pill (ONLY visible when close to an NPC/object!)
	_prompt_panel = PanelContainer.new()
	_prompt_panel.anchor_left = 0.5; _prompt_panel.anchor_right = 0.5
	_prompt_panel.anchor_top = 1.0; _prompt_panel.anchor_bottom = 1.0
	_prompt_panel.offset_left = -190; _prompt_panel.offset_right = 190
	_prompt_panel.offset_top = -152; _prompt_panel.offset_bottom = -118
	_prompt_panel.add_theme_stylebox_override("panel", _glass_style(Color(0.94, 0.76, 0.30, 0.85), 0.86))
	_prompt_panel.visible = false
	add_child(_prompt_panel)
	_prompt_lbl = Label.new()
	_prompt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_lbl.add_theme_font_override("font", font); _prompt_lbl.add_theme_font_size_override("font_size", 12)
	_prompt_lbl.modulate = Color(1.0, 0.92, 0.62)
	_prompt_panel.add_child(_prompt_lbl)

	# Compact bottom subtitle bar with [A]/[B]/[C] evidence tag
	_sub_panel = PanelContainer.new()
	_sub_panel.anchor_left = 0.14; _sub_panel.anchor_right = 0.86
	_sub_panel.anchor_top = 1.0; _sub_panel.anchor_bottom = 1.0
	_sub_panel.offset_top = -104; _sub_panel.offset_bottom = -14
	_sub_panel.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.60), 0.80))
	_sub_panel.visible = false
	add_child(_sub_panel)
	var svb := VBoxContainer.new()
	svb.add_theme_constant_override("separation", 2)
	_sub_panel.add_child(svb)
	_sub_speaker = Label.new()
	_sub_speaker.add_theme_font_override("font", font); _sub_speaker.add_theme_font_size_override("font_size", 11)
	svb.add_child(_sub_speaker)
	_sub_body = Label.new()
	_sub_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_sub_body.add_theme_font_override("font", font); _sub_body.add_theme_font_size_override("font_size", 12)
	svb.add_child(_sub_body)

	# Subtle toast
	_toast_lbl = Label.new()
	_toast_lbl.anchor_left = 0.5; _toast_lbl.anchor_right = 0.5
	_toast_lbl.offset_left = -200; _toast_lbl.offset_right = 200; _toast_lbl.offset_top = 20; _toast_lbl.offset_bottom = 48
	_toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_lbl.add_theme_font_override("font", font); _toast_lbl.add_theme_font_size_override("font_size", 13)
	_toast_lbl.modulate = Color(1.0, 0.90, 0.58, 0.0)
	add_child(_toast_lbl)

func _on_sub_shown(entry: Dictionary) -> void:
	var g := str(entry.get("grade", "C"))
	var badge := "[A] Historical Fact" if g == "A" else ("[B] Reconstruction" if g == "B" else "[C] Fictional Dialogue")
	_sub_speaker.modulate = Color(0.45, 0.95, 0.55) if g == "A" else (Color(0.55, 0.85, 1.0) if g == "B" else Color(1.0, 0.78, 0.42))
	_sub_speaker.text = "%s / %s  —  %s" % [str(entry.get("speaker_ta", "")), str(entry.get("speaker_en", "")), badge]
	match GameState.subtitle_mode:
		1: _sub_body.text = str(entry.get("text_ta", ""))
		2: _sub_body.text = str(entry.get("text_en", ""))
		_: _sub_body.text = str(entry.get("text_ta", "")) + "\n" + str(entry.get("text_en", ""))
	_sub_panel.visible = true

func _on_sub_hidden() -> void:
	_sub_panel.visible = false

func _refresh_obj() -> void:
	if _obj_lbl:
		_obj_lbl.text = GameState.get_objective_text()

func _show_toast(msg: String) -> void:
	_toast_lbl.text = msg
	_toast_lbl.modulate.a = 1.0
	_toast_timer = 2.4

func _process(delta: float) -> void:
	if _stats_lbl:
		_stats_lbl.text = "Pon: %d | %s | %s | %d FPS" % [GameState.pon_gold, QualityManager.current_preset, QualityManager.current_time_preset, Engine.get_frames_per_second()]
	if _hp_bar: _hp_bar.value = GameState.health
	if _st_bar: _st_bar.value = GameState.stamina
	if is_instance_valid(GameState.player_node):
		var pt: String = GameState.player_node.get_prompt_text()
		_prompt_panel.visible = (pt != "")
		_prompt_lbl.text = pt
	if _toast_timer > 0.0:
		_toast_timer -= delta
		if _toast_timer < 0.8:
			_toast_lbl.modulate.a = maxf(0.0, _toast_timer / 0.8)
