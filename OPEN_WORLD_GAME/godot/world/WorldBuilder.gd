extends Node3D
## Procedural builder for the Meridian Coast Phase 4 playable open-world vertical slice.

var road_shader_mat: ShaderMaterial = null
var street_light_nodes: Array[Light3D] = []

func _ready() -> void:
	var env_node := _setup_environment()
	var sun_light := _setup_sun()
	_build_ground_and_mountains()
	_build_roads_and_sidewalks()
	_build_lake()
	_place_city_and_village()
	_place_streetlights_and_props()
	_place_forest()
	_spawn_entities()

	var dnc := Node.new()
	dnc.name = "DayNightCycle"
	dnc.set_script(load("res://world/DayNightCycle.gd"))
	add_child(dnc)
	dnc.configure(sun_light, env_node, street_light_nodes)

	var ws := Node3D.new()
	ws.name = "WeatherSystem"
	ws.set_script(load("res://world/WeatherSystem.gd"))
	add_child(ws)
	ws.register_road_material(road_shader_mat)

	QualityManager.register_scene_refs(env_node, sun_light)

	var hud_script := load("res://ui/HUD.gd")
	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.set_script(hud_script)
	add_child(hud)

	var pause_script := load("res://ui/PauseMenu.gd")
	var pm := CanvasLayer.new()
	pm.name = "PauseMenu"
	pm.set_script(pause_script)
	add_child(pm)

	var touch_script := load("res://ui/TouchControls.gd")
	var tc := CanvasLayer.new()
	tc.name = "TouchControls"
	tc.set_script(touch_script)
	add_child(tc)

func _setup_environment() -> WorldEnvironment:
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	var env := Environment.new()
	var sky := Sky.new()
	var psm := ProceduralSkyMaterial.new()
	psm.sky_top_color = Color(0.18, 0.42, 0.78)
	psm.sky_horizon_color = Color(0.64, 0.77, 0.91)
	psm.ground_bottom_color = Color(0.14, 0.17, 0.14)
	psm.ground_horizon_color = Color(0.55, 0.64, 0.74)
	sky.sky_material = psm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.fog_enabled = true
	env.fog_density = 0.0014
	env.fog_aerial_perspective = 0.35
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.12
	we.environment = env
	add_child(we)
	return we

func _setup_sun() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.name = "SunLight"
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 135.0
	sun.rotation_degrees = Vector3(-48.0, -35.0, 0.0)
	add_child(sun)
	return sun

func _load_tex(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	return null

func _make_static_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3, mat: Material, cast_shadow: bool = true) -> StaticBody3D:
	var sb := StaticBody3D.new()
	sb.name = node_name
	sb.position = pos
	sb.collision_layer = 1
	sb.collision_mask = 0

	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	if not cast_shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sb.add_child(mi)

	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	sb.add_child(cs)
	parent.add_child(sb)
	return sb

func _build_ground_and_mountains() -> void:
	var grass_mat := StandardMaterial3D.new()
	grass_mat.albedo_texture = _load_tex("res://assets/textures/grass_albedo.png")
	grass_mat.roughness_texture = _load_tex("res://assets/textures/grass_roughness.png")
	grass_mat.uv1_scale = Vector3(26.0, 26.0, 1.0)
	grass_mat.roughness = 0.92
	grass_mat.albedo_color = Color(0.88, 0.94, 0.85)

	# Solid wide valley floor (260m x 260m)
	_make_static_box(self, "ValleyFloor", Vector3(260.0, 1.0, 260.0), Vector3(0.0, -0.5, 0.0), grass_mat, false)

	# Perimeter rolling mountain ridges framing the horizon
	var ridge_mat := StandardMaterial3D.new()
	ridge_mat.albedo_color = Color(0.24, 0.30, 0.25)
	ridge_mat.roughness = 0.95
	var ridge_group := Node3D.new()
	ridge_group.name = "DistantMountains"
	add_child(ridge_group)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2026
	for i in range(28):
		var ang := float(i) / 28.0 * TAU
		var dist := rng.randf_range(128.0, 152.0)
		var h := rng.randf_range(26.0, 62.0)
		var r := rng.randf_range(28.0, 48.0)
		var m := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = rng.randf_range(2.0, 8.0)
		cm.bottom_radius = r
		cm.height = h
		cm.radial_segments = 8
		m.mesh = cm
		m.material_override = ridge_mat
		m.position = Vector3(cos(ang) * dist, h * 0.45 - 2.0, sin(ang) * dist)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ridge_group.add_child(m)

func _build_roads_and_sidewalks() -> void:
	var shader := load("res://shaders/wet_road.gdshader") as Shader
	road_shader_mat = ShaderMaterial.new()
	road_shader_mat.shader = shader
	road_shader_mat.set_shader_parameter("albedo_tex", _load_tex("res://assets/textures/asphalt_albedo.png"))
	road_shader_mat.set_shader_parameter("roughness_tex", _load_tex("res://assets/textures/asphalt_roughness.png"))
	road_shader_mat.set_shader_parameter("uv_scale", 0.45)
	road_shader_mat.set_shader_parameter("wetness", 0.0)

	var sw_mat := StandardMaterial3D.new()
	sw_mat.albedo_texture = _load_tex("res://assets/textures/sidewalk_albedo.png")
	sw_mat.uv1_scale = Vector3(6.0, 6.0, 1.0)
	sw_mat.roughness = 0.85

	var line_mat := StandardMaterial3D.new()
	line_mat.albedo_color = Color(0.92, 0.84, 0.34)
	line_mat.roughness = 0.65

	var road_group := Node3D.new()
	road_group.name = "RoadNetwork"
	add_child(road_group)

	# Outer loop road (radius ~42m square) — smooth flat asphalt for fast driving
	_make_static_box(road_group, "RoadSouth", Vector3(92.0, 0.12, 10.0), Vector3(0.0, 0.01, 40.0), road_shader_mat, false)
	_make_static_box(road_group, "RoadNorth", Vector3(92.0, 0.12, 10.0), Vector3(0.0, 0.01, -40.0), road_shader_mat, false)
	_make_static_box(road_group, "RoadWest", Vector3(10.0, 0.12, 90.0), Vector3(-40.0, 0.01, 0.0), road_shader_mat, false)
	_make_static_box(road_group, "RoadEast", Vector3(10.0, 0.12, 90.0), Vector3(40.0, 0.01, 0.0), road_shader_mat, false)
	# Central Harborview avenue
	_make_static_box(road_group, "RoadCenterNS", Vector3(10.0, 0.12, 82.0), Vector3(0.0, 0.01, 0.0), road_shader_mat, false)
	_make_static_box(road_group, "RoadCenterEW", Vector3(82.0, 0.12, 10.0), Vector3(0.0, 0.01, 0.0), road_shader_mat, false)

	# Raised sidewalk plazas around central blocks
	for sx in [-20.0, 20.0]:
		for sz in [-20.0, 20.0]:
			_make_static_box(road_group, "Plaza_%d_%d" % [int(sx), int(sz)], Vector3(28.0, 0.18, 28.0), Vector3(sx, 0.05, sz), sw_mat, false)

	# Dashed yellow centerlines along main avenues
	for x in range(-32, 34, 8):
		_make_stripe(road_group, Vector3(float(x), 0.075, 40.0), Vector3(3.6, 0.01, 0.22), line_mat)
		_make_stripe(road_group, Vector3(float(x), 0.075, -40.0), Vector3(3.6, 0.01, 0.22), line_mat)
		if abs(x) > 6:
			_make_stripe(road_group, Vector3(float(x), 0.075, 0.0), Vector3(3.6, 0.01, 0.22), line_mat)
	for z in range(-32, 34, 8):
		_make_stripe(road_group, Vector3(-40.0, 0.075, float(z)), Vector3(0.22, 0.01, 3.6), line_mat)
		_make_stripe(road_group, Vector3(40.0, 0.075, float(z)), Vector3(0.22, 0.01, 3.6), line_mat)
		if abs(z) > 6:
			_make_stripe(road_group, Vector3(0.0, 0.075, float(z)), Vector3(0.22, 0.01, 3.6), line_mat)

func _make_stripe(parent: Node3D, pos: Vector3, size: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)

func _build_lake() -> void:
	var water_mat := ShaderMaterial.new()
	water_mat.shader = load("res://shaders/water.gdshader") as Shader
	var lake := MeshInstance3D.new()
	lake.name = "MirrorLake"
	var pm := PlaneMesh.new()
	pm.size = Vector2(96.0, 44.0)
	pm.subdivide_width = 24
	pm.subdivide_depth = 12
	lake.mesh = pm
	lake.material_override = water_mat
	lake.position = Vector3(0.0, 0.04, 72.0)
	lake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(lake)

func _place_glb(parent: Node3D, res_path: String, pos: Vector3, yaw_deg: float = 0.0, scale_f: float = 1.0, collider_size: Vector3 = Vector3.ZERO, vis_end: float = 220.0) -> Node3D:
	if not ResourceLoader.exists(res_path):
		return null
	var packed := load(res_path) as PackedScene
	if not packed:
		return null
	var inst := packed.instantiate() as Node3D
	inst.position = pos
	inst.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	inst.scale = Vector3.ONE * scale_f
	_apply_vis_range(inst, vis_end)
	parent.add_child(inst)

	if collider_size != Vector3.ZERO:
		var sb := StaticBody3D.new()
		sb.collision_layer = 1
		sb.position = pos + Vector3(0.0, collider_size.y * 0.5 * scale_f, 0.0)
		sb.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = collider_size * scale_f
		cs.shape = bs
		sb.add_child(cs)
		parent.add_child(sb)
	return inst

func _apply_vis_range(node: Node, vis_end: float) -> void:
	if node is GeometryInstance3D:
		node.visibility_range_end = vis_end
		node.visibility_range_end_margin = 16.0
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	for c in node.get_children():
		_apply_vis_range(c, vis_end)

func _place_city_and_village() -> void:
	var grp := Node3D.new()
	grp.name = "Districts"
	add_child(grp)

	# Harborview Core downtown blocks
	_place_glb(grp, "res://assets/models/building_tower_a.glb", Vector3(-20.0, 0.14, -20.0), 0.0, 1.0, Vector3(14.0, 23.0, 14.0), 260.0)
	_place_glb(grp, "res://assets/models/building_tower_b.glb", Vector3(20.0, 0.14, -20.0), 90.0, 1.0, Vector3(12.4, 15.5, 10.4), 240.0)
	_place_glb(grp, "res://assets/models/building_tower_b.glb", Vector3(-20.0, 0.14, 20.0), 180.0, 1.0, Vector3(12.4, 15.5, 10.4), 240.0)
	_place_glb(grp, "res://assets/models/building_tower_a.glb", Vector3(20.0, 0.14, 20.0), -90.0, 0.85, Vector3(14.0, 23.0, 14.0), 260.0)

	# Cedar Ridge hillside village houses west of loop road
	var houses := [
		[Vector3(-60.0, 0.0, -24.0), 90.0],
		[Vector3(-62.0, 0.0, -2.0), 82.0],
		[Vector3(-58.0, 0.0, 20.0), 102.0],
	]
	for h in houses:
		_place_glb(grp, "res://assets/models/building_village_house.glb", h[0], h[1], 1.0, Vector3(9.0, 6.2, 7.6), 210.0)

func _place_streetlights_and_props() -> void:
	var grp := Node3D.new()
	grp.name = "StreetProps"
	add_child(grp)

	var lamp_spots := [
		[Vector3(-6.2, 0.0, -18.0), -90.0],
		[Vector3(6.2, 0.0, -18.0), 90.0],
		[Vector3(-6.2, 0.0, 18.0), -90.0],
		[Vector3(6.2, 0.0, 18.0), 90.0],
		[Vector3(-22.0, 0.0, 34.0), 180.0],
		[Vector3(22.0, 0.0, 34.0), 180.0],
		[Vector3(-22.0, 0.0, -34.0), 0.0],
		[Vector3(22.0, 0.0, -34.0), 0.0],
	]
	for s in lamp_spots:
		var inst := _place_glb(grp, "res://assets/models/streetlight.glb", s[0], s[1], 1.0, Vector3(0.4, 6.8, 0.4), 150.0)
		if inst:
			var l := OmniLight3D.new()
			l.position = Vector3(0.0, 6.65, 1.65)
			l.light_color = Color(1.0, 0.87, 0.64)
			l.light_energy = 4.2
			l.omni_range = 18.0
			l.shadow_enabled = false
			l.visible = false
			inst.add_child(l)
			street_light_nodes.append(l)

	# Park benches facing central avenue & lake shore
	_place_glb(grp, "res://assets/models/bench_park.glb", Vector3(-9.5, 0.14, 12.0), 90.0, 1.0, Vector3(1.9, 0.8, 0.6), 110.0)
	_place_glb(grp, "res://assets/models/bench_park.glb", Vector3(9.5, 0.14, 12.0), -90.0, 1.0, Vector3(1.9, 0.8, 0.6), 110.0)
	_place_glb(grp, "res://assets/models/bench_park.glb", Vector3(0.0, 0.0, 48.0), 0.0, 1.0, Vector3(1.9, 0.8, 0.6), 110.0)

func _place_forest() -> void:
	var grp := Node3D.new()
	grp.name = "WhisperingPines"
	add_child(grp)

	var rng := RandomNumberGenerator.new()
	rng.seed = 9001

	# Scatter pine & broadleaf trees outside road corridors & lake
	for i in range(68):
		var x := rng.randf_range(-108.0, 108.0)
		var z := rng.randf_range(-108.0, 46.0)
		# Keep town interior & loop road clear
		if absf(x) < 48.0 and absf(z) < 48.0:
			continue
		# Keep village houses clear
		if x < -48.0 and x > -72.0 and absf(z) < 34.0:
			continue
		var sc := rng.randf_range(0.85, 1.38)
		var path := "res://assets/models/tree_pine.glb" if rng.randf() > 0.25 else "res://assets/models/tree_broadleaf.glb"
		_place_glb(grp, path, Vector3(x, 0.0, z), rng.randf_range(0.0, 360.0), sc, Vector3(0.75, 5.5, 0.75), 185.0)

	# Lake shoreline rocks
	for i in range(14):
		var x := rng.randf_range(-48.0, 48.0)
		var z := rng.randf_range(47.0, 52.0)
		_place_glb(grp, "res://assets/models/rock_boulder.glb", Vector3(x, -0.15, z), rng.randf_range(0.0, 360.0), rng.randf_range(0.65, 1.45), Vector3(1.6, 1.0, 1.4), 140.0)

func _spawn_entities() -> void:
	# Player spawn on Harborview sidewalk near the GT Coupe
	var player := CharacterBody3D.new()
	player.name = "Player"
	player.set_script(load("res://characters/ThirdPersonPlayer.gd"))
	player.position = Vector3(-4.5, 0.15, 11.0)
	add_child(player)

	# Drivable Meridian GT Coupe parked cleanly on the avenue facing North (-Z -> +Z or straight down avenue)
	var car := VehicleBody3D.new()
	car.name = "MeridianGTCoupe"
	car.set_script(load("res://vehicles/DrivableVehicle.gd"))
	car.position = Vector3(2.2, 0.48, 12.0)
	car.rotation_degrees = Vector3(0.0, 180.0, 0.0)
	add_child(car)

	# Sidewalk-patrolling NPC citizens
	var npc_defs := [
		["Maya", Vector3(-8.5, 0.2, 16.0), [Vector3(-8.5, 0.2, 26.0), Vector3(-8.5, 0.2, 8.0)]],
		["Devon", Vector3(8.5, 0.2, -12.0), [Vector3(8.5, 0.2, -26.0), Vector3(8.5, 0.2, -8.0)]],
		["Rohan", Vector3(-24.0, 0.2, 33.0), [Vector3(-24.0, 0.2, 33.0), Vector3(24.0, 0.2, 33.0)]],
	]
	for d in npc_defs:
		var npc := CharacterBody3D.new()
		npc.name = "NPC_" + str(d[0])
		npc.set_script(load("res://characters/NPCPedestrian.gd"))
		npc.npc_name = str(d[0])
		var pts: Array[Vector3] = []
		for p in d[2]:
			pts.append(p)
		npc.patrol_points = pts
		npc.position = d[1]
		add_child(npc)
