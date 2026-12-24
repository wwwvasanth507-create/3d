extends CanvasLayer
## Royal Chola HUD: Emperor title, Tamil+English place name, street, live GPS, health/stamina, speed, toast.

var _top_left: Label = null
var _gps_lbl: Label = null
var _top_right: Label = null
var _prompt: Label = null
var _toast: Label = null
var _speed_lbl: Label = null
var _hp_bar: ProgressBar = null
var _st_bar: ProgressBar = null
var _toast_timer: float = 0.0

func _ready() -> void:
	layer = 10
	GameState.toast_requested.connect(_show_toast)
	_build_ui()

func _make_panel(anchor_left: float, anchor_top: float, anchor_right: float, anchor_bottom: float, offset_l: float, offset_t: float, offset_r: float, offset_b: float) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.anchor_left = anchor_left
	pc.anchor_top = anchor_top
	pc.anchor_right = anchor_right
	pc.anchor_bottom = anchor_bottom
	pc.offset_left = offset_l
	pc.offset_top = offset_t
	pc.offset_right = offset_r
	pc.offset_bottom = offset_b
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.06, 0.04, 0.76)
	sb.corner_radius_top_left = 8
	sb.corner_radius_top_right = 8
	sb.corner_radius_bottom_left = 8
	sb.corner_radius_bottom_right = 8
	sb.border_width_left = 1
	sb.border_width_right = 1
	sb.border_width_top = 1
	sb.border_width_bottom = 1
	sb.border_color = Color(0.86, 0.68, 0.24, 0.65)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	pc.add_theme_stylebox_override("panel", sb)
	add_child(pc)
	return pc

func _build_ui() -> void:
	var font := GameState.get_tamil_font()

	# Top-left: Emperor Title + Active Zone + Street + GPS + HP/Stamina
	var pl := _make_panel(0.0, 0.0, 0.0, 0.0, 14, 14, 370, 146)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	pl.add_child(vb)

	var emp := Label.new()
	emp.text = "RAJA RAJA CHOLAN I  •  ராஜராஜ சோழன்"
	emp.add_theme_font_override("font", font)
	emp.add_theme_font_size_override("font_size", 14)
	emp.modulate = Color(1.0, 0.84, 0.36)
	vb.add_child(emp)

	_top_left = Label.new()
	_top_left.add_theme_font_override("font", font)
	_top_left.add_theme_font_size_override("font_size", 12)
	vb.add_child(_top_left)

	_gps_lbl = Label.new()
	_gps_lbl.add_theme_font_override("font", font)
	_gps_lbl.add_theme_font_size_override("font_size", 11)
	_gps_lbl.modulate = Color(0.76, 0.90, 0.98)
	vb.add_child(_gps_lbl)

	_hp_bar = ProgressBar.new()
	_hp_bar.max_value = 100
	_hp_bar.value = 100
	_hp_bar.show_percentage = false
	_hp_bar.custom_minimum_size = Vector2(220, 9)
	var hp_fill := StyleBoxFlat.new()
	hp_fill.bg_color = Color(0.84, 0.24, 0.20)
	_hp_bar.add_theme_stylebox_override("fill", hp_fill)
	vb.add_child(_hp_bar)

	_st_bar = ProgressBar.new()
	_st_bar.max_value = 100
	_st_bar.value = 100
	_st_bar.show_percentage = false
	_st_bar.custom_minimum_size = Vector2(220, 7)
	var st_fill := StyleBoxFlat.new()
	st_fill.bg_color = Color(0.92, 0.72, 0.22)
	_st_bar.add_theme_stylebox_override("fill", st_fill)
	vb.add_child(_st_bar)

	# Top-right: Clock, Weather, Preset, FPS, Map hint
	var pr := _make_panel(1.0, 0.0, 1.0, 0.0, -268, 14, -14, 102)
	_top_right = Label.new()
	_top_right.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_top_right.add_theme_font_override("font", font)
	_top_right.add_theme_font_size_override("font_size", 13)
	pr.add_child(_top_right)

	# Bottom-center: Contextual interaction prompt
	_prompt = Label.new()
	_prompt.anchor_left = 0.5
	_prompt.anchor_right = 0.5
	_prompt.anchor_top = 1.0
	_prompt.anchor_bottom = 1.0
	_prompt.offset_left = -310
	_prompt.offset_right = 310
	_prompt.offset_top = -66
	_prompt.offset_bottom = -30
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.add_theme_font_override("font", font)
	_prompt.add_theme_font_size_override("font_size", 16)
	_prompt.modulate = Color(1.0, 0.94, 0.74)
	add_child(_prompt)

	# Bottom-right: Chariot Speed
	_speed_lbl = Label.new()
	_speed_lbl.anchor_left = 1.0
	_speed_lbl.anchor_right = 1.0
	_speed_lbl.anchor_top = 1.0
	_speed_lbl.anchor_bottom = 1.0
	_speed_lbl.offset_left = -190
	_speed_lbl.offset_right = -22
	_speed_lbl.offset_top = -72
	_speed_lbl.offset_bottom = -22
	_speed_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_speed_lbl.add_theme_font_size_override("font_size", 26)
	_speed_lbl.modulate = Color(1.0, 0.85, 0.38)
	add_child(_speed_lbl)

	# Upper-center: Notification toast
	_toast = Label.new()
	_toast.anchor_left = 0.5
	_toast.anchor_right = 0.5
	_toast.anchor_top = 0.0
	_toast.anchor_bottom = 0.0
	_toast.offset_left = -340
	_toast.offset_right = 340
	_toast.offset_top = 18
	_toast.offset_bottom = 58
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.add_theme_font_override("font", font)
	_toast.add_theme_font_size_override("font_size", 16)
	_toast.modulate = Color(1.0, 0.95, 0.80, 0.0)
	add_child(_toast)

func _show_toast(msg: String) -> void:
	if _toast:
		_toast.text = msg
		_toast.modulate.a = 1.0
		_toast_timer = 3.8

func _process(delta: float) -> void:
	var h := int(floor(GameState.time_of_day)) % 24
	var m := int(floor((GameState.time_of_day - floor(GameState.time_of_day)) * 60.0))
	if _top_left:
		_top_left.text = "%s\n%s  •  Treasury: %d Pon" % [GameState.active_district, GameState.active_district_ta, GameState.cash]
	if _gps_lbl:
		_gps_lbl.text = "GPS: %.4f° N, %.4f° E  |  %s" % [GameState.live_lat, GameState.live_lon, GameState.active_street]
	if _hp_bar:
		_hp_bar.value = GameState.health
	if _st_bar:
		_st_bar.value = GameState.stamina
	if _top_right:
		_top_right.text = "%02d:%02d  |  %s\n%s  |  %d FPS\n[M] TN Map  •  [Esc] Pause" % [h, m, GameState.current_weather, QualityManager.current_preset, Engine.get_frames_per_second()]
	if _prompt and is_instance_valid(GameState.player_node) and GameState.player_node.has_method("get_prompt_text"):
		_prompt.text = GameState.player_node.get_prompt_text()
	if _speed_lbl:
		if GameState.in_vehicle and is_instance_valid(GameState.vehicle_node) and GameState.vehicle_node.has_method("get_speed_kmh"):
			_speed_lbl.text = "%d km/h" % int(round(GameState.vehicle_node.get_speed_kmh()))
		else:
			_speed_lbl.text = ""
	if _toast and _toast_timer > 0.0:
		_toast_timer -= delta
		if _toast_timer < 0.8:
			_toast.modulate.a = maxf(0.0, _toast_timer / 0.8)
