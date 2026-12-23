extends CanvasLayer
## Minimal, crisp in-game HUD: district, clock, weather, FPS, health/stamina, speedometer, prompt & toast.

var _top_left: Label = null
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
	sb.bg_color = Color(0.06, 0.09, 0.14, 0.66)
	sb.corner_radius_top_left = 8
	sb.corner_radius_top_right = 8
	sb.corner_radius_bottom_left = 8
	sb.corner_radius_bottom_right = 8
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	pc.add_theme_stylebox_override("panel", sb)
	add_child(pc)
	return pc

func _build_ui() -> void:
	# Top-left: District + Health + Stamina
	var pl := _make_panel(0.0, 0.0, 0.0, 0.0, 16, 16, 260, 112)
	var vb := VBoxContainer.new()
	pl.add_child(vb)
	_top_left = Label.new()
	_top_left.text = "MERIDIAN COAST"
	_top_left.add_theme_font_size_override("font_size", 15)
	vb.add_child(_top_left)

	_hp_bar = ProgressBar.new()
	_hp_bar.max_value = 100
	_hp_bar.value = 100
	_hp_bar.show_percentage = false
	_hp_bar.custom_minimum_size = Vector2(200, 10)
	var hp_fill := StyleBoxFlat.new()
	hp_fill.bg_color = Color(0.26, 0.78, 0.42)
	_hp_bar.add_theme_stylebox_override("fill", hp_fill)
	vb.add_child(_hp_bar)

	_st_bar = ProgressBar.new()
	_st_bar.max_value = 100
	_st_bar.value = 100
	_st_bar.show_percentage = false
	_st_bar.custom_minimum_size = Vector2(200, 8)
	var st_fill := StyleBoxFlat.new()
	st_fill.bg_color = Color(0.32, 0.68, 0.96)
	_st_bar.add_theme_stylebox_override("fill", st_fill)
	vb.add_child(_st_bar)

	# Top-right: Time, Weather, Preset, FPS
	var pr := _make_panel(1.0, 0.0, 1.0, 0.0, -245, 16, -16, 92)
	_top_right = Label.new()
	_top_right.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_top_right.add_theme_font_size_override("font_size", 14)
	pr.add_child(_top_right)

	# Bottom-center: Contextual interaction prompt
	_prompt = Label.new()
	_prompt.anchor_left = 0.5
	_prompt.anchor_right = 0.5
	_prompt.anchor_top = 1.0
	_prompt.anchor_bottom = 1.0
	_prompt.offset_left = -260
	_prompt.offset_right = 260
	_prompt.offset_top = -68
	_prompt.offset_bottom = -34
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.add_theme_font_size_override("font_size", 17)
	add_child(_prompt)

	# Bottom-right: Vehicle speedometer
	_speed_lbl = Label.new()
	_speed_lbl.anchor_left = 1.0
	_speed_lbl.anchor_right = 1.0
	_speed_lbl.anchor_top = 1.0
	_speed_lbl.anchor_bottom = 1.0
	_speed_lbl.offset_left = -180
	_speed_lbl.offset_right = -24
	_speed_lbl.offset_top = -72
	_speed_lbl.offset_bottom = -22
	_speed_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_speed_lbl.add_theme_font_size_override("font_size", 28)
	add_child(_speed_lbl)

	# Upper-center: Notification toast
	_toast = Label.new()
	_toast.anchor_left = 0.5
	_toast.anchor_right = 0.5
	_toast.anchor_top = 0.0
	_toast.anchor_bottom = 0.0
	_toast.offset_left = -280
	_toast.offset_right = 280
	_toast.offset_top = 24
	_toast.offset_bottom = 60
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.add_theme_font_size_override("font_size", 16)
	_toast.modulate.a = 0.0
	add_child(_toast)

func _show_toast(msg: String) -> void:
	if _toast:
		_toast.text = msg
		_toast.modulate.a = 1.0
		_toast_timer = 3.2

func _process(delta: float) -> void:
	var h := int(floor(GameState.time_of_day)) % 24
	var m := int(floor((GameState.time_of_day - floor(GameState.time_of_day)) * 60.0))
	if _top_left:
		_top_left.text = "%s   $%d" % [GameState.active_district, GameState.cash]
	if _hp_bar:
		_hp_bar.value = GameState.health
	if _st_bar:
		_st_bar.value = GameState.stamina
	if _top_right:
		_top_right.text = "%02d:%02d  |  %s\n%s  |  %d FPS" % [h, m, GameState.current_weather, QualityManager.current_preset, Engine.get_frames_per_second()]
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
