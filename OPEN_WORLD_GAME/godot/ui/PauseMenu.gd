extends CanvasLayer
## Pause menu with Resume, Save/Load, Graphics Quality, Weather, Time Jump, and Quit.

var _panel: PanelContainer = null
var _btn_quality: Button = null
var _btn_weather: Button = null

func _ready() -> void:
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build_menu()
	_panel.visible = false

func _build_menu() -> void:
	_panel = PanelContainer.new()
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 0.5
	_panel.anchor_bottom = 0.5
	_panel.offset_left = -180
	_panel.offset_right = 180
	_panel.offset_top = -220
	_panel.offset_bottom = 220

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.10, 0.15, 0.94)
	sb.corner_radius_top_left = 12
	sb.corner_radius_top_right = 12
	sb.corner_radius_bottom_left = 12
	sb.corner_radius_bottom_right = 12
	sb.content_margin_left = 20
	sb.content_margin_right = 20
	sb.content_margin_top = 18
	sb.content_margin_bottom = 18
	_panel.add_theme_stylebox_override("panel", sb)
	add_child(_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	_panel.add_child(vb)

	var title := Label.new()
	title.text = "RAJA RAJA CHOLAN — TAMIL NADU"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 17)
	vb.add_child(title)

	_add_btn(vb, "Resume", func(): toggle_pause(false))
	_add_btn(vb, "Tamil Nadu World Map (M)", func(): toggle_pause(false); GameState.toggle_map())
	_add_btn(vb, "Save Game (F5)", func(): GameState.save_game())
	_add_btn(vb, "Load Game (F9)", func(): GameState.load_game(); toggle_pause(false))

	_btn_quality = _add_btn(vb, "Graphics: " + QualityManager.current_preset, func():
		QualityManager.cycle_preset()
		_btn_quality.text = "Graphics: " + QualityManager.current_preset
	)
	_btn_weather = _add_btn(vb, "Weather: " + GameState.current_weather, func():
		if is_instance_valid(GameState.weather_node) and GameState.weather_node.has_method("cycle_weather"):
			GameState.weather_node.cycle_weather()
		_btn_weather.text = "Weather: " + GameState.current_weather
	)
	_add_btn(vb, "Jump Time: Day (11:00)", func():
		if is_instance_valid(GameState.day_night_node):
			GameState.day_night_node.set_hour(11.0)
	)
	_add_btn(vb, "Jump Time: Night (22:00)", func():
		if is_instance_valid(GameState.day_night_node):
			GameState.day_night_node.set_hour(22.0)
	)
	_add_btn(vb, "Quit", func(): get_tree().quit())

func _add_btn(parent: Node, label_text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = label_text
	b.custom_minimum_size = Vector2(0, 38)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func toggle_pause(paused: bool) -> void:
	get_tree().paused = paused
	_panel.visible = paused
	if paused:
		_btn_quality.text = "Graphics: " + QualityManager.current_preset
		_btn_weather.text = "Weather: " + GameState.current_weather
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		if is_instance_valid(GameState.player_node) and GameState.player_node.has_method("capture_mouse"):
			GameState.player_node.capture_mouse(true)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		toggle_pause(not get_tree().paused)
	elif event.is_action_pressed("quick_save"):
		GameState.save_game()
	elif event.is_action_pressed("quick_load"):
		GameState.load_game()
