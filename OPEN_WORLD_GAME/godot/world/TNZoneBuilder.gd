extends Node3D
## Real OpenStreetMap (ODbL) 3D zone generator for Tamil Nadu.
## Renders real streets, extruded building footprints/houses, water tanks, parks,
## 3D Tamil+English place-name signposts, and monumental Chola/Dravidian temples.

var road_shader_mat: ShaderMaterial = null
var street_light_nodes: Array[Light3D] = []
var current_zone_data: Dictionary = {}
var _zone_root: Node3D = null
var _named_roads: Array = [] # [{name, pos: Vector2}]
var _env_node: WorldEnvironment = null
var _sun_light: DirectionalLight3D = null
var _dnc: Node = null
var _ws: Node3D = null

func _ready() -> void:
	GameState.world_builder_node = self
	GameState.zone_travel_requested.connect(_on_travel_requested)

	_env_node = _setup_environment()
	_sun_light = _setup_sun()
	_setup_road_shader()

	_dnc = Node.new()
	_dnc.name = "DayNightCycle"
	_dnc.set_script(load("res://world/DayNightCycle.gd"))
	add_child(_dnc)

	_ws = Node3D.new()
	_ws.name = "WeatherSystem"
	_ws.set_script(load("res://world/WeatherSystem.gd"))
	add_child(_ws)
	_ws.register_road_material(road_shader_mat)

	QualityManager.register_scene_refs(_env_node, _sun_light)

	# Build primary capital zone: Thanjavur — Brihadeeswarar Temple
	load_zone("thanjavur")

	# UI Layers
	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.set_script(load("res://ui/HUD.gd"))
	add_child(hud)

	var pm := CanvasLayer.new()
	pm.name = "PauseMenu"
	pm.set_script(load("res://ui/PauseMenu.gd"))
	add_child(pm)

	var tc := CanvasLayer.new()
	tc.name = "TouchControls"
	tc.set_script(load("res://ui/TouchControls.gd"))
	add_child(tc)

	var tn_map := CanvasLayer.new()
	tn_map.name = "TamilNaduMap"
	tn_map.set_script(load("res://ui/TamilNaduMap.gd"))
	add_child(tn_map)

func _on_travel_requested(zone_id: String) -> void:
	load_zone(zone_id)

func _setup_environment() -> WorldEnvironment:
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	var env := Environment.new()
	var sky := Sky.new()
	var psm := ProceduralSkyMaterial.new()
	psm.sky_top_color = Color(0.16, 0.42, 0.80)
	psm.sky_horizon_color = Color(0.76, 0.82, 0.88)
	psm.ground_bottom_color = Color(0.18, 0.16, 0.12)
	psm.ground_horizon_color = Color(0.68, 0.66, 0.58)
	sky.sky_material = psm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.65
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.fog_enabled = true
	env.fog_density = 0.0012
	env.fog_aerial_perspective = 0.35
	env.glow_enabled = true
	env.glow_intensity = 0.30
	we.environment = env
	add_child(we)
	return we

func _setup_sun() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.name = "SunLight"
	sun.light_energy = 1.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	sun.rotation_degrees = Vector3(-48.0, -35.0, 0.0)
	add_child(sun)
	return sun

func _load_tex(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	return null

func _setup_road_shader() -> void:
	var shader := load("res://shaders/wet_road.gdshader") as Shader
	road_shader_mat = ShaderMaterial.new()
	road_shader_mat.shader = shader
	road_shader_mat.set_shader_parameter("albedo_tex", _load_tex("res://assets/textures/asphalt_albedo.png"))
	road_shader_mat.set_shader_parameter("roughness_tex", _load_tex("res://assets/textures/asphalt_roughness.png"))
	road_shader_mat.set_shader_parameter("uv_scale", 0.35)
	road_shader_mat.set_shader_parameter("wetness", 0.0)

func load_zone(zone_id: String) -> bool:
	var json_path := "res://assets/map_data/zone_%s.json" % zone_id
	if not FileAccess.file_exists(json_path):
		GameState.notify("Zone data missing: " + zone_id)
		return false

	var f := FileAccess.open(json_path, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		GameState.notify("Invalid zone JSON: " + zone_id)
		return false

	if is_instance_valid(_zone_root):
		_zone_root.queue_free()
		street_light_nodes.clear()
		_named_roads.clear()

	_zone_root = Node3D.new()
	_zone_root.name = "Zone_" + zone_id
	add_child(_zone_root)

	current_zone_data = parsed
	var meta: Dictionary = parsed.get("zone", {})
	GameState.current_zone_id = zone_id
	GameState.active_district = str(meta.get("name_en", zone_id))
	GameState.active_district_ta = str(meta.get("name_ta", ""))
	GameState.origin_lat = float(meta.get("lat", 10.7828))
	GameState.origin_lon = float(meta.get("lon", 79.1318))
	GameState.live_lat = GameState.origin_lat
	GameState.live_lon = GameState.origin_lon

	_build_ground(meta)
	_build_osm_roads(parsed.get("roads", []))
	_build_osm_buildings(parsed.get("buildings", []), str(meta.get("landmark_type", "")))
	_build_osm_water(parsed.get("water", []))
	_build_monument_landmark(meta)
	_build_poi_labels(parsed.get("pois", []))
	_place_palms_and_lamps(meta)
	_spawn_player_chariot_and_npcs(meta)

	if is_instance_valid(_dnc) and _dnc.has_method("configure"):
		_dnc.configure(_sun_light, _env_node, street_light_nodes)

	GameState.notify("Arrived: " + GameState.active_district)
	return true

func _build_ground(meta: Dictionary) -> void:
	# Warm Tamil Nadu delta earth/grass terrain plane (1100m x 1100m)
	var grass_mat := StandardMaterial3D.new()
	grass_mat.albedo_texture = _load_tex("res://assets/textures/grass_albedo.png")
	grass_mat.roughness_texture = _load_tex("res://assets/textures/grass_roughness.png")
	grass_mat.uv1_scale = Vector3(85.0, 85.0, 1.0)
	grass_mat.albedo_color = Color(0.92, 0.90, 0.78) # Warm sunlit South Indian soil tint
	grass_mat.roughness = 0.94

	var sb := StaticBody3D.new()
	sb.name = "ValleyFloor"
	sb.collision_layer = 1
	sb.position = Vector3(0.0, -0.5, 0.0)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(1100.0, 1.0, 1100.0)
	mi.mesh = bm
	mi.material_override = grass_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sb.add_child(mi)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(1100.0, 1.0, 1100.0)
	cs.shape = bs
	sb.add_child(cs)
	_zone_root.add_child(sb)

	# Coastal Bay of Bengal sea plane east of Mamallapuram
	if str(meta.get("id", "")) == "mamallapuram":
		var water_mat := ShaderMaterial.new()
		water_mat.shader = load("res://shaders/water.gdshader") as Shader
		var sea := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(520.0, 1000.0)
		pm.subdivide_width = 24
		pm.subdivide_depth = 24
		sea.mesh = pm
		sea.material_override = water_mat
		sea.position = Vector3(295.0, 0.08, 0.0)
		sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_zone_root.add_child(sea)

	# Grand paved granite temple courtyard directly under the monument
	var stone_mat := StandardMaterial3D.new()
	stone_mat.albedo_texture = _load_tex("res://assets/textures/sidewalk_albedo.png")
	stone_mat.uv1_scale = Vector3(14.0, 14.0, 1.0)
	stone_mat.albedo_color = Color(0.88, 0.80, 0.68)
	stone_mat.roughness = 0.88
	var court := MeshInstance3D.new()
	court.name = "TempleCourtyard"
	var cbm := BoxMesh.new()
	cbm.size = Vector3(96.0, 0.06, 130.0)
	court.mesh = cbm
	court.material_override = stone_mat
	court.position = Vector3(0.0, 0.01, 18.0)
	court.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_zone_root.add_child(court)

func _build_osm_roads(roads: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var seen_labels := {}
	for r in roads:
		if typeof(r) != TYPE_DICTIONARY:
			continue
		var pts: Array = r.get("pts", [])
		if pts.size() < 2:
			continue
		var width := float(r.get("width", 5.0))
		var hw := width * 0.5
		var rtype := str(r.get("type", "residential"))
		# Slight elevation hierarchy to avoid z-fighting at intersections
		var y := 0.055 if rtype in ["motorway", "trunk", "primary", "secondary"] else (0.048 if rtype in ["tertiary", "residential"] else 0.042)
		var rname := str(r.get("name", ""))

		for i in range(pts.size() - 1):
			var p0: Array = pts[i]
			var p1: Array = pts[i + 1]
			var a := Vector3(float(p0[0]), y, float(p0[1]))
			var b := Vector3(float(p1[0]), y, float(p1[1]))
			var seg := b - a
			var slen := seg.length()
			if slen < 0.25:
				continue
			var dir := seg / slen
			var perp := Vector3(-dir.z, 0.0, dir.x) * hw
			var v0 := a - perp
			var v1 := a + perp
			var v2 := b + perp
			var v3 := b - perp

			var u0 := 0.0
			var u1 := slen * 0.25
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(u0, 0.0)); st.add_vertex(v0)
			st.set_uv(Vector2(u0, 1.0)); st.add_vertex(v1)
			st.set_uv(Vector2(u1, 1.0)); st.add_vertex(v2)

			st.set_uv(Vector2(u0, 0.0)); st.add_vertex(v0)
			st.set_uv(Vector2(u1, 1.0)); st.add_vertex(v2)
			st.set_uv(Vector2(u1, 0.0)); st.add_vertex(v3)

		if rname != "":
			var mid: Array = pts[pts.size() / 2]
			var mp := Vector2(float(mid[0]), float(mid[1]))
			_named_roads.append({"name": rname, "pos": mp})
			if not seen_labels.has(rname) and seen_labels.size() < 20 and rtype in ["primary", "secondary", "tertiary", "residential", "pedestrian"]:
				seen_labels[rname] = true
				var lbl := Label3D.new()
				lbl.text = rname
				lbl.font = GameState.get_tamil_font()
				lbl.font_size = 28
				lbl.pixel_size = 0.035
				lbl.modulate = Color(1.0, 0.94, 0.72)
				lbl.outline_size = 6
				lbl.outline_modulate = Color(0.08, 0.06, 0.04)
				lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
				lbl.position = Vector3(mp.x, 5.2, mp.y)
				lbl.visibility_range_end = 135.0
				_zone_root.add_child(lbl)

	var mesh := st.commit()
	if mesh and mesh.get_surface_count() > 0:
		var mi := MeshInstance3D.new()
		mi.name = "OSMRoadNetwork"
		mi.mesh = mesh
		mi.material_override = road_shader_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_zone_root.add_child(mi)

func _build_osm_buildings(buildings: Array, landmark_type: String) -> void:
	# Batch all real OSM building walls & terracotta/flat roofs for silky FPS even with 580+ houses!
	var st_walls := SurfaceTool.new()
	st_walls.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_roofs := SurfaceTool.new()
	st_roofs.begin(Mesh.PRIMITIVE_TRIANGLES)

	var palettes := [
		Color(0.86, 0.76, 0.62), # Warm sandstone cream
		Color(0.82, 0.66, 0.50), # Tamil Nadu ochre
		Color(0.79, 0.75, 0.69), # Classic lime plaster
		Color(0.84, 0.69, 0.62), # Muted terracotta blush
		Color(0.72, 0.76, 0.72), # Soft heritage sage
	]

	var col_parent := Node3D.new()
	col_parent.name = "BuildingColliders"
	_zone_root.add_child(col_parent)

	var built_count := 0
	for b in buildings:
		if typeof(b) != TYPE_DICTIONARY:
			continue
		var center: Array = b.get("center", [0.0, 0.0])
		var cx := float(center[0])
		var cz := float(center[1])
		# Clear immediate central monument courtyard so real OSM footprints don't clip into Brihadeeswarar!
		if landmark_type != "" and absf(cx) < 42.0 and cz > -38.0 and cz < 72.0:
			continue

		var raw_pts: Array = b.get("pts", [])
		if raw_pts.size() < 3:
			continue
		var h := float(b.get("height", 5.8))
		var btype := str(b.get("type", "yes"))
		var wall_col: Color = palettes[abs(int(cx * 7.0 + cz * 13.0)) % palettes.size()]
		var roof_col := Color(0.56, 0.24, 0.16) if (btype in ["house", "residential", "yes"] and h < 7.5) else Color(0.46, 0.44, 0.42)

		var poly2 := PackedVector2Array()
		var min_x := 1e9; var max_x := -1e9
		var min_z := 1e9; var max_z := -1e9
		for p in raw_pts:
			var px := float(p[0]); var pz := float(p[1])
			poly2.append(Vector2(px, pz))
			min_x = minf(min_x, px); max_x = maxf(max_x, px)
			min_z = minf(min_z, pz); max_z = maxf(max_z, pz)

		# Extrude walls cleanly
		var n := poly2.size()
		for i in range(n):
			var a2 := poly2[i]
			var b2 := poly2[(i + 1) % n]
			var edge := b2 - a2
			var elen := edge.length()
			if elen < 0.2:
				continue
			var norm := Vector3(edge.y, 0.0, -edge.x).normalized()
			var v0 := Vector3(a2.x, 0.0, a2.y)
			var v1 := Vector3(b2.x, 0.0, b2.y)
			var v2 := Vector3(b2.x, h, b2.y)
			var v3 := Vector3(a2.x, h, a2.y)

			st_walls.set_color(wall_col)
			st_walls.set_normal(norm)
			st_walls.set_uv(Vector2(0.0, 0.0)); st_walls.add_vertex(v0)
			st_walls.set_uv(Vector2(elen * 0.2, 0.0)); st_walls.add_vertex(v1)
			st_walls.set_uv(Vector2(elen * 0.2, h * 0.2)); st_walls.add_vertex(v2)

			st_walls.set_uv(Vector2(0.0, 0.0)); st_walls.add_vertex(v0)
			st_walls.set_uv(Vector2(elen * 0.2, h * 0.2)); st_walls.add_vertex(v2)
			st_walls.set_uv(Vector2(0.0, h * 0.2)); st_walls.add_vertex(v3)

		# Triangulate roof cap
		var tris := Geometry2D.triangulate_polygon(poly2)
		if tris.size() >= 3:
			st_roofs.set_color(roof_col)
			st_roofs.set_normal(Vector3.UP)
			for t in range(0, tris.size(), 3):
				var p0 := poly2[tris[t]]
				var p1 := poly2[tris[t + 1]]
				var p2 := poly2[tris[t + 2]]
				st_roofs.set_uv(p0 * 0.12); st_roofs.add_vertex(Vector3(p0.x, h, p0.y))
				st_roofs.set_uv(p1 * 0.12); st_roofs.add_vertex(Vector3(p1.x, h, p1.y))
				st_roofs.set_uv(p2 * 0.12); st_roofs.add_vertex(Vector3(p2.x, h, p2.y))

		# Simple bounding collider for close buildings (keeps physics ultra-fast)
		if built_count < 180 and absf(cx) < 200.0 and absf(cz) < 200.0:
			var sb := StaticBody3D.new()
			sb.collision_layer = 1
			sb.position = Vector3((min_x + max_x) * 0.5, h * 0.5, (min_z + max_z) * 0.5)
			var cs := CollisionShape3D.new()
			var bs := BoxShape3D.new()
			bs.size = Vector3(maxf(1.2, (max_x - min_x) * 0.88), h, maxf(1.2, (max_z - min_z) * 0.88))
			cs.shape = bs
			sb.add_child(cs)
			col_parent.add_child(sb)
		built_count += 1

	var wall_mat := StandardMaterial3D.new()
	wall_mat.vertex_color_use_as_albedo = true
	wall_mat.albedo_texture = _load_tex("res://assets/textures/building_facade_warm.png")
	wall_mat.roughness = 0.82

	var roof_mat := StandardMaterial3D.new()
	roof_mat.vertex_color_use_as_albedo = true
	roof_mat.albedo_texture = _load_tex("res://assets/textures/concrete_albedo.png")
	roof_mat.roughness = 0.86

	var wm := st_walls.commit()
	if wm and wm.get_surface_count() > 0:
		var wmi := MeshInstance3D.new()
		wmi.name = "OSMBuildingsWalls"
		wmi.mesh = wm
		wmi.material_override = wall_mat
		_zone_root.add_child(wmi)

	var rm := st_roofs.commit()
	if rm and rm.get_surface_count() > 0:
		var rmi := MeshInstance3D.new()
		rmi.name = "OSMBuildingsRoofs"
		rmi.mesh = rm
		rmi.material_override = roof_mat
		_zone_root.add_child(rmi)

func _build_osm_water(water_list: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w in water_list:
		if typeof(w) != TYPE_DICTIONARY:
			continue
		var pts: Array = w.get("pts", [])
		if pts.size() < 3:
			continue
		var poly := PackedVector2Array()
		for p in pts:
			poly.append(Vector2(float(p[0]), float(p[1])))
		var tris := Geometry2D.triangulate_polygon(poly)
		st.set_normal(Vector3.UP)
		for t in range(0, tris.size(), 3):
			var p0 := poly[tris[t]]
			var p1 := poly[tris[t + 1]]
			var p2 := poly[tris[t + 2]]
			st.set_uv(p0 * 0.05); st.add_vertex(Vector3(p0.x, 0.09, p0.y))
			st.set_uv(p1 * 0.05); st.add_vertex(Vector3(p1.x, 0.09, p1.y))
			st.set_uv(p2 * 0.05); st.add_vertex(Vector3(p2.x, 0.09, p2.y))
	var mesh := st.commit()
	if mesh and mesh.get_surface_count() > 0:
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/water.gdshader") as Shader
		var mi := MeshInstance3D.new()
		mi.name = "OSMWaterTanks"
		mi.mesh = mesh
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_zone_root.add_child(mi)

func _place_glb(res_path: String, pos: Vector3, yaw_deg: float = 0.0, scale_f: float = 1.0, col_size: Vector3 = Vector3.ZERO) -> Node3D:
	if not ResourceLoader.exists(res_path):
		return null
	var packed := load(res_path) as PackedScene
	if not packed:
		return null
	var inst := packed.instantiate() as Node3D
	inst.position = pos
	inst.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	inst.scale = Vector3.ONE * scale_f
	_zone_root.add_child(inst)
	if col_size != Vector3.ZERO:
		var sb := StaticBody3D.new()
		sb.collision_layer = 1
		sb.position = pos + Vector3(0.0, col_size.y * 0.5 * scale_f, 0.0)
		sb.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = col_size * scale_f
		cs.shape = bs
		sb.add_child(cs)
		_zone_root.add_child(sb)
	return inst

func _build_monument_landmark(meta: Dictionary) -> void:
	var ltype := str(meta.get("landmark_type", "brihadeeswarar"))
	match ltype:
		"brihadeeswarar":
			_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.04, 0.0), 0.0, 1.0, Vector3(32.0, 32.0, 54.0))
			_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.04, 66.0), 0.0, 1.0, Vector3.ZERO)
			_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.04, -36.0), 180.0, 0.72, Vector3.ZERO)
		"gangaikonda":
			_place_glb("res://assets/models/gangaikonda_temple.glb", Vector3(0.0, 0.04, 0.0), 0.0, 1.0, Vector3(28.0, 28.0, 48.0))
			_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.04, 60.0), 0.0, 0.92, Vector3.ZERO)
		"meenakshi":
			_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.04, -8.0), 0.0, 0.65, Vector3(20.0, 20.0, 32.0))
			_place_glb("res://assets/models/gopuram_colorful.glb", Vector3(0.0, 0.04, 62.0), 0.0, 1.15, Vector3.ZERO)
			_place_glb("res://assets/models/gopuram_colorful.glb", Vector3(0.0, 0.04, -52.0), 180.0, 1.05, Vector3.ZERO)
			_place_glb("res://assets/models/gopuram_colorful.glb", Vector3(54.0, 0.04, 5.0), 90.0, 1.0, Vector3.ZERO)
			_place_glb("res://assets/models/gopuram_colorful.glb", Vector3(-54.0, 0.04, 5.0), -90.0, 1.0, Vector3.ZERO)
		"shore_temple":
			_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(12.0, 0.04, 0.0), -90.0, 0.48, Vector3(16.0, 18.0, 26.0))
			_place_glb("res://assets/models/gopuram_chola.glb", Vector3(-34.0, 0.04, 0.0), 90.0, 0.68, Vector3.ZERO)
		_:
			_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.04, 0.0), 0.0, 0.72, Vector3(22.0, 22.0, 38.0))
			_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.04, 58.0), 0.0, 1.0, Vector3.ZERO)

	# Monumental bilingual header sign at temple plaza
	var header := Label3D.new()
	header.text = str(meta.get("name_en", "")) + "\n" + str(meta.get("name_ta", ""))
	header.font = GameState.get_tamil_font()
	header.font_size = 44
	header.pixel_size = 0.055
	header.modulate = Color(1.0, 0.88, 0.45)
	header.outline_size = 8
	header.outline_modulate = Color(0.12, 0.06, 0.02)
	header.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	header.position = Vector3(0.0, 36.0, 62.0)
	_zone_root.add_child(header)

func _build_poi_labels(pois: Array) -> void:
	var count := 0
	for p in pois:
		if typeof(p) != TYPE_DICTIONARY or count >= 24:
			continue
		var nm := str(p.get("name", ""))
		if nm == "":
			continue
		var nta := str(p.get("name_ta", ""))
		var pos: Array = p.get("pos", [0.0, 0.0])
		var kind := str(p.get("kind", "place"))
		var lbl := Label3D.new()
		lbl.text = nm + ("\n" + nta if nta != "" else "")
		lbl.font = GameState.get_tamil_font()
		lbl.font_size = 30
		lbl.pixel_size = 0.036
		lbl.modulate = Color(1.0, 0.78, 0.32) if kind == "temple" else Color(0.86, 0.94, 1.0)
		lbl.outline_size = 6
		lbl.outline_modulate = Color(0.05, 0.05, 0.08)
		lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		lbl.position = Vector3(float(pos[0]), 9.5 if kind == "temple" else 7.2, float(pos[1]))
		lbl.visibility_range_end = 180.0
		_zone_root.add_child(lbl)
		count += 1

func _place_palms_and_lamps(meta: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = str(meta.get("id", "tn")).hash()

	# Ceremonial coconut palms lining the temple avenue & perimeter
	for z in range(-28, 86, 16):
		_place_glb("res://assets/models/coconut_palm.glb", Vector3(-18.0, 0.0, float(z)), rng.randf_range(0, 360), rng.randf_range(0.95, 1.25), Vector3(0.5, 6.0, 0.5))
		_place_glb("res://assets/models/coconut_palm.glb", Vector3(18.0, 0.0, float(z)), rng.randf_range(0, 360), rng.randf_range(0.95, 1.25), Vector3(0.5, 6.0, 0.5))

	# Outer shade trees (broadleaf & palms)
	for i in range(28):
		var ang := float(i) / 28.0 * TAU
		var dist := rng.randf_range(95.0, 185.0)
		var path := "res://assets/models/coconut_palm.glb" if i % 2 == 0 else "res://assets/models/tree_broadleaf.glb"
		_place_glb(path, Vector3(cos(ang) * dist, 0.0, sin(ang) * dist), rng.randf_range(0, 360), rng.randf_range(0.9, 1.35))

	# Temple avenue lamps (auto-on at night & rain!)
	for z in [24.0, 44.0, 60.0, 78.0]:
		for sx in [-10.5, 10.5]:
			var inst := _place_glb("res://assets/models/streetlight.glb", Vector3(sx, 0.04, z), -90.0 if sx < 0 else 90.0, 1.0, Vector3(0.4, 6.5, 0.4))
			if inst:
				var l := OmniLight3D.new()
				l.position = Vector3(0.0, 6.6, 1.6)
				l.light_color = Color(1.0, 0.84, 0.52)
				l.light_energy = 5.0
				l.omni_range = 20.0
				l.shadow_enabled = false
				l.visible = false
				inst.add_child(l)
				street_light_nodes.append(l)

func _spawn_player_chariot_and_npcs(meta: Dictionary) -> void:
	var sp: Array = meta.get("spawn_offset", [0.0, 92.0])
	var sx := float(sp[0])
	var sz := float(sp[1])

	var player := CharacterBody3D.new()
	player.name = "Player"
	player.set_script(load("res://characters/ThirdPersonPlayer.gd"))
	player.position = Vector3(sx - 3.6, 0.12, sz)
	_zone_root.add_child(player)

	# Drivable Royal Chola Chariot (Ratham) ready on the temple avenue!
	var chariot := VehicleBody3D.new()
	chariot.name = "RoyalCholaChariot"
	chariot.set_script(load("res://vehicles/DrivableVehicle.gd"))
	chariot.position = Vector3(sx + 3.2, 0.55, sz - 2.0)
	chariot.rotation_degrees = Vector3(0.0, 180.0, 0.0)
	_zone_root.add_child(chariot)

	# Patrolling Royal Chola Guards & Temple Citizens
	var npc_defs := [
		["Chola Commander", "chola_guard", Vector3(-7.0, 0.15, 58.0), [Vector3(-7.0, 0.15, 58.0), Vector3(-7.0, 0.15, 76.0)], [
			"Vanakkam, Emperor Raja Raja Cholan! The Brihadeeswarar realm awaits your command.",
			"பேரரசரே வணக்கம்! சோழப் பேரரசு வாழ்க!",
			"Press [M] to inspect the full 38-district Tamil Nadu royal atlas and travel anywhere."
		]],
		["Temple Guard", "chola_guard", Vector3(7.0, 0.15, 58.0), [Vector3(7.0, 0.15, 58.0), Vector3(7.0, 0.15, 76.0)], [
			"The royal Chola chariot stands ready by the gopuram gate, Your Majesty.",
			"All streets and houses here follow real Tamil Nadu map routes."
		]],
		["Scholar Sundaran", "npc_character", Vector3(-11.5, 0.15, 84.0), [Vector3(-11.5, 0.15, 84.0), Vector3(11.5, 0.15, 84.0)], [
			"Thousands of inscriptions record Your Majesty's reign across Tamil Nadu.",
			"Visit Gangaikonda Cholapuram, Madurai, Kanchipuram, Mylapore & Mamallapuram via the Map [M]."
		]],
	]
	for d in npc_defs:
		var npc := CharacterBody3D.new()
		npc.name = "NPC_" + str(d[0]).replace(" ", "_")
		npc.set_script(load("res://characters/NPCPedestrian.gd"))
		npc.npc_name = str(d[0])
		npc.model_asset = "res://assets/models/%s.glb" % str(d[1])
		var pts: Array[Vector3] = []
		for p in d[3]:
			pts.append(p)
		npc.patrol_points = pts
		var lines_arr: Array[String] = []
		for ln in d[4]:
			lines_arr.append(ln)
		npc.lines = lines_arr
		npc.position = d[2]
		_zone_root.add_child(npc)

func find_nearest_road_name(pos: Vector3) -> String:
	var best_d := 55.0
	var best := ""
	var p2 := Vector2(pos.x, pos.z)
	for r in _named_roads:
		var d := p2.distance_to(r["pos"])
		if d < best_d:
			best_d = d
			best = str(r["name"])
	return best
