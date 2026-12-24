extends CanvasLayer
## Developer-only diagnostic overlay (hidden by default; toggle with F3).

var _panel: PanelContainer = null
var _lbl: Label = null
var _shown := false

func _ready() -> void:
	layer = 40
	process_mode = Node.PROCESS_MODE_ALWAYS
	_panel = PanelContainer.new()
	_panel.offset_left = 16; _panel.offset_top = 112; _panel.offset_right = 330; _panel.offset_bottom = 240
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.02, 0.04, 0.06, 0.85)
	sb.content_margin_left = 10; sb.content_margin_right = 10; sb.content_margin_top = 8; sb.content_margin_bottom = 8
	_panel.add_theme_stylebox_override("panel", sb)
	_panel.visible = false
	add_child(_panel)
	_lbl = Label.new()
	_lbl.add_theme_font_size_override("font_size", 11)
	_lbl.modulate = Color(0.65, 0.96, 0.72)
	_panel.add_child(_lbl)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F3:
		_shown = not _shown
		_panel.visible = _shown

func _process(_delta: float) -> void:
	if not _shown: return
	var vram := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0)
	var ram := Performance.get_monitor(Performance.MEMORY_STATIC) / (1024.0 * 1024.0)
	var dc := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	var prim := int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	var pos := GameState.player_node.global_position if is_instance_valid(GameState.player_node) else Vector3.ZERO
	_lbl.text = "[DEV F3] FPS: %d\nVRAM: %.1f MB | RAM: %.1f MB\nDraws: %d | Prims: %d\nPreset: %s | Time: %s\nPlayer: (%.1f, %.1f, %.1f)" % [
		Engine.get_frames_per_second(), vram, ram, dc, prim,
		QualityManager.current_preset, QualityManager.current_time_preset,
		pos.x, pos.y, pos.z
	]
