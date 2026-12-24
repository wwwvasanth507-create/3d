extends CanvasLayer
## Interactive Full Tamil Nadu World Map (M key): all 38 districts, real NH corridors,
## rivers, iconic temples, live Emperor GPS marker, and one-click Fast Travel.

var _panel: PanelContainer = null
var _canvas: Control = null
var _atlas: Dictionary = {}
var _open: bool = false

func _ready() -> void:
	layer = 35
	process_mode = Node.PROCESS_MODE_ALWAYS
	GameState.map_toggle_requested.connect(_toggle)
	_load_atlas()
	_build_ui()
	_panel.visible = false

func _load_atlas() -> void:
	var p := "res://assets/map_data/tn_atlas.json"
	if not FileAccess.file_exists(p):
		return
	var f := FileAccess.open(p, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY:
		_atlas = parsed

func _build_ui() -> void:
	_panel = PanelContainer.new()
	_panel.anchor_left = 0.06
	_panel.anchor_right = 0.94
	_panel.anchor_top = 0.06
	_panel.anchor_bottom = 0.94
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.13, 0.95)
	sb.corner_radius_top_left = 12
	sb.corner_radius_top_right = 12
	sb.corner_radius_bottom_left = 12
	sb.corner_radius_bottom_right = 12
	sb.border_width_left = 2
	sb.border_width_right = 2
	sb.border_width_top = 2
	sb.border_width_bottom = 2
	sb.border_color = Color(0.86, 0.68, 0.24, 0.9)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 14
	sb.content_margin_bottom = 14
	_panel.add_theme_stylebox_override("panel", sb)
	add_child(_panel)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 18)
	_panel.add_child(hbox)

	# Left: Drawn Tamil Nadu geographic canvas
	_canvas = Control.new()
	_canvas.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_canvas.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_canvas.custom_minimum_size = Vector2(560, 500)
	_canvas.draw.connect(_draw_map)
	hbox.add_child(_canvas)

	# Right: Fast Travel list + Legend + Close
	var side := VBoxContainer.new()
	side.custom_minimum_size = Vector2(280, 0)
	side.add_theme_constant_override("separation", 8)
	hbox.add_child(side)

	var title := Label.new()
	title.text = "TAMIL NADU ROYAL ATLAS\nதமிழ்நாடு வரைபடம் (38 Districts)"
	title.add_theme_font_override("font", GameState.get_tamil_font())
	title.add_theme_font_size_override("font_size", 16)
	title.modulate = Color(1.0, 0.86, 0.42)
	side.add_child(title)

	var sub := Label.new()
	sub.text = "Fast Travel — Real OSM 3D Zones:"
	sub.add_theme_font_size_override("font_size", 13)
	side.add_child(sub)

	var zones := [
		["thanjavur", "Thanjavur (Brihadeeswarar)"],
		["gangaikonda_cholapuram", "Gangaikonda Cholapuram"],
		["madurai", "Madurai (Meenakshi)"],
		["kanchipuram", "Kanchipuram (Ekambareswarar)"],
		["chennai_mylapore", "Chennai Mylapore"],
		["mamallapuram", "Mamallapuram (Shore Temple)"],
	]
	for z in zones:
		var zid: String = z[0]
		var zlabel: String = z[1]
		var b := Button.new()
		b.text = zlabel
		b.custom_minimum_size = Vector2(0, 36)
		b.pressed.connect(func():
			_toggle()
			GameState.request_travel(zid)
		)
		side.add_child(b)

	var legend := Label.new()
	legend.text = "\nLegend:\n  Gold Pin = Raja Raja Cholan (You)\n  Orange = Highways (NH/ECR)\n  Cyan = Rivers (Kaveri, Vaigai...)\n  Yellow = Historic Temples\n\n© OpenStreetMap contributors (ODbL)"
	legend.add_theme_font_size_override("font_size", 12)
	legend.modulate = Color(0.78, 0.84, 0.90)
	side.add_child(legend)

	var close_btn := Button.new()
	close_btn.text = "Close Map [M]"
	close_btn.custom_minimum_size = Vector2(0, 38)
	close_btn.pressed.connect(_toggle)
	side.add_child(close_btn)

func _ll_to_px(lat: float, lon: float) -> Vector2:
	var b: Dictionary = _atlas.get("bounds", {"lat_min": 7.95, "lat_max": 13.65, "lon_min": 76.15, "lon_max": 80.45})
	var sz := _canvas.size
	var nx: float = (lon - float(b["lon_min"])) / (float(b["lon_max"]) - float(b["lon_min"]))
	var ny: float = 1.0 - (lat - float(b["lat_min"])) / (float(b["lat_max"]) - float(b["lat_min"]))
	return Vector2(nx * sz.x, ny * sz.y)

func _draw_map() -> void:
	if _atlas.is_empty():
		return
	var font := GameState.get_tamil_font()
	var sz := _canvas.size
	_canvas.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.06, 0.14, 0.24)) # Bay of Bengal

	# Land polygon
	var outline: Array = _atlas.get("outline", [])
	var poly := PackedVector2Array()
	for p in outline:
		poly.append(_ll_to_px(float(p[0]), float(p[1])))
	if poly.size() >= 3:
		_canvas.draw_colored_polygon(poly, Color(0.19, 0.26, 0.20))
		_canvas.draw_polyline(poly, Color(0.84, 0.72, 0.36), 2.5)

	# Major Rivers
	for r in _atlas.get("rivers", []):
		var rpts := PackedVector2Array()
		for p in r.get("pts", []):
			rpts.append(_ll_to_px(float(p[0]), float(p[1])))
		if rpts.size() >= 2:
			_canvas.draw_polyline(rpts, Color(0.24, 0.68, 0.92, 0.85), 2.0)

	# National Highways
	for h in _atlas.get("highways", []):
		var hpts := PackedVector2Array()
		for p in h.get("pts", []):
			hpts.append(_ll_to_px(float(p[0]), float(p[1])))
		if hpts.size() >= 2:
			_canvas.draw_polyline(hpts, Color(0.95, 0.56, 0.20, 0.85), 1.8)

	# All 38 Districts
	for d in _atlas.get("districts", []):
		var pt := _ll_to_px(float(d["lat"]), float(d["lon"]))
		var playable := str(d.get("zone_id", "")) != ""
		_canvas.draw_circle(pt, 5.0 if playable else 2.8, Color(1.0, 0.82, 0.24) if playable else Color(0.82, 0.86, 0.90))
		_canvas.draw_string(font, pt + Vector2(6, 4), str(d["name"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 11 if playable else 9, Color(1.0, 0.92, 0.65) if playable else Color(0.75, 0.80, 0.82))

	# Live Emperor Marker
	var me := _ll_to_px(GameState.live_lat, GameState.live_lon)
	_canvas.draw_circle(me, 8.5, Color(0.96, 0.16, 0.14))
	_canvas.draw_circle(me, 5.0, Color(1.0, 0.86, 0.22))
	_canvas.draw_string(font, me + Vector2(10, -6), "Raja Raja Cholan", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1.0, 0.92, 0.35))

func _toggle() -> void:
	_open = not _open
	_panel.visible = _open
	get_tree().paused = _open
	if _open:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_canvas.queue_redraw()
	else:
		if is_instance_valid(GameState.player_node) and GameState.player_node.has_method("capture_mouse"):
			GameState.player_node.capture_mouse(true)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_M:
		_toggle()
