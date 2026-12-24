extends CanvasLayer
## Polished Tamil-first HUD (V2): clean player status (FPS moved to F3 DebugPanel!),
## compact top-right objective, subtle bottom-third animated mission intro banner,
## proximity-only [E] interaction pill, and bilingual subtitle bar with [A]/[B]/[C] tags.

var _obj_lbl: Label = null
var _stats_lbl: Label = null
var _hp_bar: ProgressBar = null
var _st_bar: ProgressBar = null
var _prompt_panel: PanelContainer = null
var _prompt_lbl: Label = null
var _sub_panel: PanelContainer = null
var _sub_speaker: Label = null
var _sub_body: Label = null
var _title_box: VBoxContainer = null
var _title_ta: Label = null
var _title_en: Label = null
var _title_timer: float = 0.0
var _toast_lbl: Label = null
var _toast_timer: float = 0.0

func _ready() -> void:
	layer = 10
	GameState.mission_updated.connect(_refresh_obj)
	GameState.toast_requested.connect(_show_toast)
	SubtitleManager.subtitle_shown.connect(_on_sub_shown)
	SubtitleManager.subtitle_hidden.connect(_on_sub_hidden)
	if is_instance_valid(AudioManager):
		AudioManager.language_changed.connect(func(_l): _refresh_obj())
	_build()
	_refresh_obj()

func _glass_style(border_col: Color, alpha: float = 0.72) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.055, 0.042, 0.032, alpha)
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

	# Clean top-left status card (zero FPS/debug clutter!)
	var pl := PanelContainer.new()
	pl.offset_left = 16; pl.offset_top = 14; pl.offset_right = 278; pl.offset_bottom = 92
	pl.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.48), 0.68))
	add_child(pl)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 3)
	pl.add_child(vb)

	var t := Label.new()
	t.text = "ராஜராஜ சோழன் I • பொன்னியின் பேரரசன்"
	t.add_theme_font_override("font", font); t.add_theme_font_size_override("font_size", 11)
	t.modulate = Color(0.96, 0.82, 0.42)
	vb.add_child(t)

	_stats_lbl = Label.new()
	_stats_lbl.add_theme_font_override("font", font); _stats_lbl.add_theme_font_size_override("font_size", 11)
	_stats_lbl.modulate = Color(0.90, 0.87, 0.80)
	vb.add_child(_stats_lbl)

	_hp_bar = ProgressBar.new(); _hp_bar.show_percentage = false; _hp_bar.custom_minimum_size = Vector2(200, 6)
	var hf := StyleBoxFlat.new(); hf.bg_color = Color(0.76, 0.20, 0.16)
	hf.corner_radius_top_left = 3; hf.corner_radius_top_right = 3; hf.corner_radius_bottom_left = 3; hf.corner_radius_bottom_right = 3
	_hp_bar.add_theme_stylebox_override("fill", hf)
	vb.add_child(_hp_bar)

	_st_bar = ProgressBar.new(); _st_bar.show_percentage = false; _st_bar.custom_minimum_size = Vector2(200, 5)
	var sf := StyleBoxFlat.new(); sf.bg_color = Color(0.86, 0.68, 0.24)
	sf.corner_radius_top_left = 3; sf.corner_radius_top_right = 3; sf.corner_radius_bottom_left = 3; sf.corner_radius_bottom_right = 3
	_st_bar.add_theme_stylebox_override("fill", sf)
	vb.add_child(_st_bar)

	# Compact top-right mission card
	var pr := PanelContainer.new()
	pr.anchor_left = 1.0; pr.anchor_right = 1.0
	pr.offset_left = -332; pr.offset_top = 14; pr.offset_right = -16; pr.offset_bottom = 86
	pr.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.48), 0.68))
	add_child(pr)
	_obj_lbl = Label.new()
	_obj_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_obj_lbl.add_theme_font_override("font", font); _obj_lbl.add_theme_font_size_override("font_size", 11)
	_obj_lbl.modulate = Color(0.95, 0.91, 0.80)
	pr.add_child(_obj_lbl)

	# Subtle bottom-third mission intro banner (fades cleanly, NEVER blocks center!)
	_title_box = VBoxContainer.new()
	_title_box.anchor_left = 0.5; _title_box.anchor_right = 0.5
	_title_box.anchor_top = 1.0; _title_box.anchor_bottom = 1.0
	_title_box.offset_left = -260; _title_box.offset_right = 260
	_title_box.offset_top = -188; _title_box.offset_bottom = -126
	_title_box.modulate.a = 0.0
	add_child(_title_box)
	_title_ta = Label.new()
	_title_ta.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_ta.add_theme_font_override("font", font); _title_ta.add_theme_font_size_override("font_size", 22)
	_title_ta.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_title_ta.add_theme_constant_override("outline_size", 4)
	_title_ta.modulate = Color(0.98, 0.85, 0.46)
	_title_box.add_child(_title_ta)
	_title_en = Label.new()
	_title_en.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_en.add_theme_font_override("font", font); _title_en.add_theme_font_size_override("font_size", 12)
	_title_en.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_title_en.add_theme_constant_override("outline_size", 3)
	_title_en.modulate = Color(0.94, 0.90, 0.82)
	_title_box.add_child(_title_en)

	# Sleek proximity interaction pill (ONLY visible near an NPC/object!)
	_prompt_panel = PanelContainer.new()
	_prompt_panel.anchor_left = 0.5; _prompt_panel.anchor_right = 0.5
	_prompt_panel.anchor_top = 1.0; _prompt_panel.anchor_bottom = 1.0
	_prompt_panel.offset_left = -180; _prompt_panel.offset_right = 180
	_prompt_panel.offset_top = -148; _prompt_panel.offset_bottom = -114
	_prompt_panel.add_theme_stylebox_override("panel", _glass_style(Color(0.92, 0.74, 0.30, 0.82), 0.84))
	_prompt_panel.visible = false
	add_child(_prompt_panel)
	_prompt_lbl = Label.new()
	_prompt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_lbl.add_theme_font_override("font", font); _prompt_lbl.add_theme_font_size_override("font_size", 12)
	_prompt_lbl.modulate = Color(1.0, 0.92, 0.62)
	_prompt_panel.add_child(_prompt_lbl)

	# Compact bottom subtitle bar with [A]/[B]/[C] historical classification tag
	_sub_panel = PanelContainer.new()
	_sub_panel.anchor_left = 0.14; _sub_panel.anchor_right = 0.86
	_sub_panel.anchor_top = 1.0; _sub_panel.anchor_bottom = 1.0
	_sub_panel.offset_top = -102; _sub_panel.offset_bottom = -14
	_sub_panel.add_theme_stylebox_override("panel", _glass_style(Color(0.84, 0.66, 0.26, 0.58), 0.82))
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
	_toast_lbl.offset_left = -220; _toast_lbl.offset_right = 220; _toast_lbl.offset_top = 18; _toast_lbl.offset_bottom = 44
	_toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_lbl.add_theme_font_override("font", font); _toast_lbl.add_theme_font_size_override("font_size", 12)
	_toast_lbl.modulate = Color(1.0, 0.90, 0.58, 0.0)
	add_child(_toast_lbl)

func show_mission_title(ta_text: String, en_text: String) -> void:
	_title_ta.text = ta_text
	_title_en.text = en_text
	_title_timer = 4.0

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
	if msg == "":
		_toast_lbl.modulate.a = 0.0
		_toast_timer = 0.0
	else:
		_toast_lbl.modulate.a = 1.0
		_toast_timer = 2.4

func _process(delta: float) -> void:
	if _stats_lbl:
		_stats_lbl.text = "பொன் (Pon): %d  •  %s" % [GameState.pon_gold, QualityManager.current_time_preset]
	if _hp_bar: _hp_bar.value = GameState.health
	if _st_bar: _st_bar.value = GameState.stamina
	if is_instance_valid(GameState.player_node):
		var pt: String = GameState.player_node.get_prompt_text()
		_prompt_panel.visible = (pt != "")
		_prompt_lbl.text = pt
	if _title_timer > 0.0:
		_title_timer -= delta
		var fade := 1.0
		if _title_timer > 3.2:
			fade = (4.0 - _title_timer) / 0.8
		elif _title_timer < 1.0:
			fade = maxf(0.0, _title_timer)
		_title_box.modulate.a = clampf(fade, 0.0, 1.0)
	else:
		_title_box.modulate.a = 0.0
	if _toast_timer > 0.0:
		_toast_timer -= delta
		if _toast_timer < 0.8:
			_toast_lbl.modulate.a = maxf(0.0, _toast_timer / 0.8)
