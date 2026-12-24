extends CanvasLayer
## V3 Audio & Language Settings Panel (Master, Music, Dialogue, SFX, Ambience, UI, Mute, Test, TA/EN).

signal closed()

var _panel: PanelContainer = null
var _sliders: Dictionary = {}
var _btn_mute: Button = null
var _btn_lang: Button = null

func _ready() -> void:
	layer = 35
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	_panel.visible = false

func _build() -> void:
	var font := GameState.get_tamil_font()
	_panel = PanelContainer.new()
	_panel.anchor_left = 0.5; _panel.anchor_right = 0.5
	_panel.anchor_top = 0.5; _panel.anchor_bottom = 0.5
	_panel.offset_left = -250; _panel.offset_right = 250
	_panel.offset_top = -255; _panel.offset_bottom = 255
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.045, 0.035, 0.96)
	sb.border_width_left = 2; sb.border_width_right = 2
	sb.border_width_top = 2; sb.border_width_bottom = 2
	sb.border_color = Color(0.88, 0.70, 0.28)
	sb.corner_radius_top_left = 8; sb.corner_radius_top_right = 8
	sb.corner_radius_bottom_left = 8; sb.corner_radius_bottom_right = 8
	sb.content_margin_left = 22; sb.content_margin_right = 22
	sb.content_margin_top = 16; sb.content_margin_bottom = 16
	_panel.add_theme_stylebox_override("panel", sb)
	add_child(_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 8)
	_panel.add_child(vb)

	var title := Label.new()
	title.text = "ஒலி & மொழி அமைப்புகள் / Audio & Language"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", font); title.add_theme_font_size_override("font_size", 15)
	title.modulate = Color(0.98, 0.85, 0.42)
	vb.add_child(title)

	var labels := {
		"Master": "முதன்மை / Master",
		"Dialogue": "உரையாடல் குரல் / Dialogue",
		"Music": "இசை / Music",
		"Ambience": "சூழல் ஒலி / Ambience",
		"Footsteps": "காலடி ஒலி / Footsteps",
		"Combat": "போர் ஒலி / Combat",
		"UI": "இடைமுகம் / UI",
	}
	for bus in AudioManager.BUS_NAMES:
		var hb := HBoxContainer.new()
		vb.add_child(hb)
		var l := Label.new()
		l.text = str(labels[bus])
		l.custom_minimum_size = Vector2(210, 0)
		l.add_theme_font_override("font", font); l.add_theme_font_size_override("font_size", 12)
		hb.add_child(l)
		var sl := HSlider.new()
		sl.min_value = 0.0; sl.max_value = 1.0; sl.step = 0.02
		sl.value = float(AudioManager.volumes[bus])
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var bus_key := str(bus)
		sl.value_changed.connect(func(val: float): AudioManager.set_bus_volume(bus_key, val))
		hb.add_child(sl)
		_sliders[bus_key] = sl

	_btn_mute = Button.new()
	_btn_mute.add_theme_font_override("font", font)
	_btn_mute.pressed.connect(func():
		AudioManager.set_muted(not AudioManager.muted)
		_refresh_labels()
	)
	vb.add_child(_btn_mute)

	_btn_lang = Button.new()
	_btn_lang.add_theme_font_override("font", font)
	_btn_lang.pressed.connect(func():
		var next_l := "en" if AudioManager.voice_language == "ta" else "ta"
		AudioManager.set_language(next_l)
		AudioManager.play_ui_click()
		_refresh_labels()
	)
	vb.add_child(_btn_lang)

	var btn_test := Button.new()
	btn_test.text = "ஒலியைச் சோதி / Test Audio (Voice + SFX)"
	btn_test.add_theme_font_override("font", font)
	btn_test.pressed.connect(func():
		AudioManager.play_interact()
		AudioManager.play_dialogue("rajaraja_1")
	)
	vb.add_child(btn_test)

	var btn_back := Button.new()
	btn_back.text = "பின் செல்க / Back"
	btn_back.add_theme_font_override("font", font)
	btn_back.pressed.connect(func():
		AudioManager.play_ui_close()
		_panel.visible = false
		closed.emit()
	)
	vb.add_child(btn_back)
	_refresh_labels()

func _refresh_labels() -> void:
	if _btn_mute:
		_btn_mute.text = "ஒலி நிறுத்தம் / Mute: " + ("ON" if AudioManager.muted else "OFF")
	if _btn_lang:
		_btn_lang.text = "மொழி & குரல் / Voice Language: " + ("தமிழ் (Tamil)" if AudioManager.voice_language == "ta" else "English")
	for k in _sliders.keys():
		(_sliders[k] as HSlider).value = float(AudioManager.volumes[k])

func open() -> void:
	_refresh_labels()
	_panel.visible = true
	AudioManager.play_ui_open()
