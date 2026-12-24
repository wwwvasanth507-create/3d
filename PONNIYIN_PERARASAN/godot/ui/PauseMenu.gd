extends CanvasLayer
## Bilingual Tamil + English pause menu V3: opens full Audio & Language Settings overlay,
## Audio Test Scene, Appearance Variant (F2), 5 Lighting presets (L), Graphics & Subtitles.

var _panel: PanelContainer = null
var _audio_menu: CanvasLayer = null
var _btn_q: Button = null
var _btn_sub: Button = null
var _btn_app: Button = null
var _btn_time: Button = null

func _ready() -> void:
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_audio_menu = CanvasLayer.new()
	_audio_menu.name = "AudioSettingsMenu"
	_audio_menu.set_script(load("res://ui/AudioSettingsMenu.gd"))
	_audio_menu.closed.connect(func(): _panel.visible = true)
	add_child(_audio_menu)
	_build()
	_panel.visible = false

func _sub_name() -> String:
	return ["Both (தமிழ் + EN)", "தமிழ் மட்டும்", "English Only"][GameState.subtitle_mode]

func _build() -> void:
	var font := GameState.get_tamil_font()
	_panel = PanelContainer.new()
	_panel.anchor_left = 0.5; _panel.anchor_right = 0.5
	_panel.anchor_top = 0.5; _panel.anchor_bottom = 0.5
	_panel.offset_left = -236; _panel.offset_right = 236
	_panel.offset_top = -295; _panel.offset_bottom = 295
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.05, 0.04, 0.95)
	sb.border_width_left = 2; sb.border_width_right = 2
	sb.border_width_top = 2; sb.border_width_bottom = 2
	sb.border_color = Color(0.86, 0.68, 0.28)
	sb.corner_radius_top_left = 8; sb.corner_radius_top_right = 8
	sb.corner_radius_bottom_left = 8; sb.corner_radius_bottom_right = 8
	sb.content_margin_left = 20; sb.content_margin_right = 20
	sb.content_margin_top = 15; sb.content_margin_bottom = 15
	_panel.add_theme_stylebox_override("panel", sb)
	add_child(_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	_panel.add_child(vb)

	var title := Label.new()
	title.text = "பொன்னியின் பேரரசன் — நிறுத்தம் (PAUSED)"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", font); title.add_theme_font_size_override("font_size", 15)
	title.modulate = Color(0.98, 0.85, 0.42)
	vb.add_child(title)

	_add_btn(vb, font, "தொடர்க / Resume", func(): toggle_pause(false))
	_add_btn(vb, font, "சேமி / Save Game (F5)", func(): GameState.save_game())
	_add_btn(vb, font, "ஏற்று / Load Game (F9)", func(): GameState.load_game(); toggle_pause(false))
	_add_btn(vb, font, "ஒலி & மொழி / Audio & Language Settings", func():
		_panel.visible = false
		_audio_menu.open()
	)
	_btn_app = _add_btn(vb, font, "Appearance [F2]: " + _short_app(), func():
		GameState.cycle_appearance()
		_btn_app.text = "Appearance [F2]: " + _short_app()
	)
	_btn_sub = _add_btn(vb, font, "Subtitles: " + _sub_name(), func():
		GameState.cycle_subtitle_mode()
		_btn_sub.text = "Subtitles: " + _sub_name()
	)
	_btn_q = _add_btn(vb, font, "Graphics: " + QualityManager.current_preset, func():
		QualityManager.cycle_preset()
		_btn_q.text = "Graphics: " + QualityManager.current_preset
	)
	_btn_time = _add_btn(vb, font, "Lighting [L]: " + QualityManager.current_time_preset, func():
		QualityManager.cycle_time_preset()
		_btn_time.text = "Lighting [L]: " + QualityManager.current_time_preset
	)
	_add_btn(vb, font, "ஒலி சோதனை / Audio Test Scene", func():
		get_tree().paused = false
		get_tree().change_scene_to_file("res://scenes/AudioTestScene.tscn")
	)

	var ctrl := Label.new()
	ctrl.text = "WASD: Move • Shift: Run • Space: Jump/Skip • J/Click: Sword\nE: Speak • Q: Dodge • K/RMB: Parry • C: Camera • F3: Dev Stats"
	ctrl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ctrl.add_theme_font_override("font", font); ctrl.add_theme_font_size_override("font_size", 10)
	ctrl.modulate = Color(0.80, 0.76, 0.68)
	vb.add_child(ctrl)

	_add_btn(vb, font, "வெளியேறு / Quit", func(): get_tree().quit())

func _short_app() -> String:
	return ["Everyday Royal", "Ceremonial", "Battle-Ready"][GameState.appearance_variant]

func _add_btn(parent: Node, font: Font, text_s: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text_s
	b.add_theme_font_override("font", font)
	b.custom_minimum_size = Vector2(0, 32)
	b.pressed.connect(func():
		if is_instance_valid(AudioManager):
			AudioManager.play_ui_click()
		cb.call()
	)
	parent.add_child(b)
	return b

func toggle_pause(p: bool) -> void:
	get_tree().paused = p
	_panel.visible = p
	if _audio_menu:
		_audio_menu._panel.visible = false
	if is_instance_valid(AudioManager):
		if p: AudioManager.play_ui_open()
		else: AudioManager.play_ui_close()
	if p:
		_btn_q.text = "Graphics: " + QualityManager.current_preset
		_btn_sub.text = "Subtitles: " + _sub_name()
		_btn_app.text = "Appearance [F2]: " + _short_app()
		_btn_time.text = "Lighting [L]: " + QualityManager.current_time_preset
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif is_instance_valid(GameState.player_node) and GameState.player_node.has_method("capture_mouse"):
		GameState.player_node.capture_mouse(true)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		toggle_pause(not get_tree().paused)
	elif event.is_action_pressed("quick_save"):
		GameState.save_game()
	elif event.is_action_pressed("quick_load"):
		GameState.load_game()
