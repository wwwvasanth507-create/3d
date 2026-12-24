extends Control
## Dedicated V3 Audio Acceptance Test Scene (audible Tamil voice, English voice,
## dirt/stone/wood footsteps, sword slash/impact, ambience, original music + live VU bars).

var _meters: Dictionary = {}
var _status: Label = null

func _ready() -> void:
	var font := GameState.get_tamil_font()
	var bg := ColorRect.new()
	bg.color = Color(0.07, 0.05, 0.04)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var vb := VBoxContainer.new()
	vb.set_anchors_preset(Control.PRESET_CENTER)
	vb.offset_left = -310; vb.offset_right = 310; vb.offset_top = -260; vb.offset_bottom = 260
	vb.add_theme_constant_override("separation", 8)
	add_child(vb)

	var title := Label.new()
	title.text = "பொன்னியின் பேரரசன் — V4 Audio Test Scene"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", font); title.add_theme_font_size_override("font_size", 18)
	title.modulate = Color(0.98, 0.85, 0.42)
	vb.add_child(title)

	var grid := GridContainer.new(); grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 6)
	vb.add_child(grid)

	_add_btn(grid, font, "1. Tamil Voice (Veerapandi)", func(): _run("Tamil Voice", func(): AudioManager.play_dialogue("veerapandi_1", "ta")))
	_add_btn(grid, font, "2. English Voice (Rajaraja)", func(): _run("English Voice", func(): AudioManager.play_dialogue("rajaraja_1", "en")))
	_add_btn(grid, font, "3. Footstep Dirt / Grass", func(): _run("Step Dirt/Grass", func(): AudioManager.play_footstep("dirt"); AudioManager.play_footstep("grass")))
	_add_btn(grid, font, "4. Footstep Stone / Wood", func(): _run("Step Stone/Wood", func(): AudioManager.play_footstep("stone"); AudioManager.play_footstep("wood")))
	_add_btn(grid, font, "5. Sword Clash + Impact", func(): _run("Combat SFX", func(): AudioManager.play_sword_clash(); AudioManager.play_sword_impact()))
	_add_btn(grid, font, "6. Village Ambience Loop", func(): _run("Village Ambience", func(): AudioManager.play_ambience("village_day")))
	_add_btn(grid, font, "7. Epic Rajaraja Orchestral Theme", func(): _run("Rajaraja Theme", func(): AudioManager.play_music("raja_main_theme", 0.3)))
	_add_btn(grid, font, "8. UI Mission Chime", func(): _run("Mission Chime", func(): AudioManager.play_mission_update()))

	for bus in AudioManager.BUS_NAMES:
		var hb := HBoxContainer.new(); vb.add_child(hb)
		var l := Label.new(); l.text = bus; l.custom_minimum_size = Vector2(90, 0)
		l.add_theme_font_override("font", font); hb.add_child(l)
		var pb := ProgressBar.new(); pb.min_value = 0; pb.max_value = 100; pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(pb); _meters[bus] = pb

	_status = Label.new()
	_status.text = "Ready — click any test button to verify audible output."
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.add_theme_font_override("font", font)
	_status.modulate = Color(0.68, 0.96, 0.72)
	vb.add_child(_status)

	_add_btn(vb, font, "Return to Village (MainVillage.tscn)", func(): get_tree().change_scene_to_file("res://scenes/MainVillage.tscn"))

func _add_btn(parent: Node, font: Font, txt: String, cb: Callable) -> void:
	var b := Button.new(); b.text = txt; b.add_theme_font_override("font", font)
	b.custom_minimum_size = Vector2(0, 36); b.pressed.connect(cb); parent.add_child(b)

func _run(label: String, cb: Callable) -> void:
	cb.call()
	_status.text = "Triggered: " + label

func _process(_delta: float) -> void:
	for bus in AudioManager.BUS_NAMES:
		var idx := AudioServer.get_bus_index(bus)
		var db := AudioServer.get_bus_peak_volume_left_db(idx, 0) if idx >= 0 else -80.0
		(_meters[bus] as ProgressBar).value = clampf(inverse_lerp(-60.0, 0.0, db) * 100.0, 0.0, 100.0)
