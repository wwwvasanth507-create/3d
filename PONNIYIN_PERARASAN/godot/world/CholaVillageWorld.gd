extends Node3D
## Graphics V2 — Reconstructed Chola-era Thanjavur village & Kaveri canal (~1008 CE [B]).
## Upgrades:
## - Asymmetric living village street using 3 distinct house architectures (A/B/C) + granite curb stones
## - Researched sacred precinct: modest 3-tier Rajarajan Tiruvasal Gopuram foreground + soaring 13-tier Sri Vimana behind
## - Living market street (stalls, scales, cloth bundles, produce baskets, benches) + moving rolling bullock cart
## - 6 distinct LivingNPC roles with scheduled patrols, idle tasks & distance animation culling
## - Skippable multi-angle CinematicDirector for Mission 001 (காவிரியின் மைந்தன்)
## - Balanced Late Afternoon default lighting (ACES, saturation 0.96, zero orange wash)
## - Developer-only F3 DebugPanel (clean player HUD)

var _lamp_lights: Array[Light3D] = []
var _player: CharacterBody3D = null
var _captain: Node3D = null
var _cinematic: Node = null
var _hud: CanvasLayer = null

func _ready() -> void:
	var env_pair := _setup_env_and_sky()
	var env_n: WorldEnvironment = env_pair[0]
	var sky_mat: ShaderMaterial = env_pair[1]
	var sun_n := _setup_sun()
	var rp := _setup_reflection_probe()

	_build_sculpted_terrain_and_canal()
	_place_architecture_and_sacred_precinct()
	_place_market_and_street_props()
	_place_roadside_stones()
	_place_interactables_and_living_npcs()
	_place_varied_foliage_and_grass()
	_place_lamps()
	_spawn_player()

	QualityManager.register_scene(env_n, sun_n, sky_mat, rp, _lamp_lights)

	_hud = CanvasLayer.new()
	_hud.name = "HUD"
	_hud.set_script(load("res://ui/HUD.gd"))
	add_child(_hud)

	var pm := CanvasLayer.new()
	pm.name = "PauseMenu"
	pm.set_script(load("res://ui/PauseMenu.gd"))
	add_child(pm)

	var tc := CanvasLayer.new()
	tc.name = "TouchControls"
	tc.set_script(load("res://ui/TouchControls.gd"))
	add_child(tc)

	var dbg := CanvasLayer.new()
	dbg.name = "DebugPanel"
	dbg.set_script(load("res://ui/DebugPanel.gd"))
	add_child(dbg)

	_cinematic = Node.new()
	_cinematic.name = "CinematicDirector"
	_cinematic.set_script(load("res://world/CinematicDirector.gd"))
	add_child(_cinematic)
	_cinematic.set_hud(_hud)

	call_deferred("_start_opening")

func _start_opening() -> void:
	if GameState.skip_intro_once:
		GameState.skip_intro_once = false
		return
	if DisplayServer.get_name() == "headless":
		return
	if is_instance_valid(_cinematic) and is_instance_valid(_player):
		_cinematic.play_intro_sequence(_player)

func _setup_env_and_sky() -> Array:
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/sky_chola.gdshader") as Shader
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.52
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.88
	env.fog_enabled = true
	env.fog_density = 0.0019
	env.fog_light_color = Color(0.76, 0.79, 0.82)
	env.fog_aerial_perspective = 0.45
	env.glow_enabled = true
	env.glow_intensity = 0.18
	env.glow_bloom = 0.05
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.0
	env.adjustment_contrast = 1.05
	env.adjustment_saturation = 0.96
	we.environment = env
	add_child(we)
	return [we, sm]

func _setup_sun() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.name = "SunLight"
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.light_energy = 1.34
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.4
	sun.directional_shadow_max_distance = 140.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.rotation_degrees = Vector3(-32.0, -48.0, 0.0)
	add_child(sun)
	return sun

func _setup_reflection_probe() -> ReflectionProbe:
	var rp := ReflectionProbe.new()
	rp.name = "VillageReflectionProbe"
	rp.position = Vector3(0.0, 12.0, -10.0)
	rp.size = Vector3(135.0, 48.0, 175.0)
	rp.intensity = 0.70
	rp.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(rp)
	return rp

func _canal_center_x(z: float) -> float:
	return -28.0 + sin(z * 0.032) * 3.8

func _road_center_x(z: float) -> float:
	return sin(z * 0.035) * 1.1 if z > -42.0 else 0.0

func _terrain_height(x: float, z: float) -> float:
	var dist_center := Vector2(x * 0.8, (z + 20.0) * 0.45).length()
	var h := 0.0
	if dist_center > 38.0:
		var t := clampf((dist_center - 38.0) / 55.0, 0.0, 1.0)
		h += t * t * (2.6 + 1.8 * sin(x * 0.065) * cos(z * 0.055) + 1.1 * sin((x + z) * 0.04))
	var rcx := _road_center_x(z)
	var d_road := absf(x - rcx)
	if d_road > 6.5 and not (absf(x) < 34.0 and z < -45.0):
		h += 0.14 * sin(x * 0.18) * cos(z * 0.16)
	var ccx := _canal_center_x(z)
	var dc := absf(x - ccx)
	if dc < 13.5:
		var bank := smoothstep(6.2, 13.5, dc)
		h = lerpf(-1.75, h, bank)
		if dc >= 8.5 and dc < 13.5:
			h += (1.0 - absf(dc - 11.0) / 2.5) * 0.32
	return h

func _load_pbr(name_str: String) -> Texture2D:
	var p := "res://assets/textures/pbr/%s.png" % name_str
	return load(p) as Texture2D if ResourceLoader.exists(p) else null

func _build_sculpted_terrain_and_canal() -> void:
	var span := 320.0
	var segs := 96 if not OS.has_feature("android") else 56
	var step := span / float(segs)
	var half := span * 0.5

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var verts: Array[Vector3] = []
	var cols: Array[Color] = []
	var uvs: Array[Vector2] = []
	var stride := segs + 1
	verts.resize(stride * stride)
	cols.resize(stride * stride)
	uvs.resize(stride * stride)

	for iz in range(stride):
		var z := -half + iz * step
		var ccx := _canal_center_x(z)
		var rcx := _road_center_x(z)
		for ix in range(stride):
			var x := -half + ix * step
			var y := _terrain_height(x, z)
			var idx := iz * stride + ix
			verts[idx] = Vector3(x, y, z)
			uvs[idx] = Vector2(x, z)

			var d_road := absf(x - rcx)
			var road_w := 1.0 - smoothstep(3.6, 7.2, d_road)
			if z < -142.0 or z > 48.0:
				road_w *= 1.0 - smoothstep(50.0, 62.0, absf(z + 32.0))
			if absf(x) < 26.0 and z > -145.0 and z < -42.0:
				road_w = maxf(road_w, 0.85)
			var d_canal := absf(x - ccx)
			var mud_w := 1.0 - smoothstep(7.2, 12.2, d_canal)
			var grass_w := maxf(0.0, 1.0 - maxf(road_w, mud_w))
			cols[idx] = Color(road_w, grass_w, mud_w, 1.0)

	for iz in range(segs):
		for ix in range(segs):
			var i0 := iz * stride + ix
			var i1 := i0 + 1
			var i2 := i0 + stride + 1
			var i3 := i0 + stride
			for k in [i0, i1, i2, i0, i2, i3]:
				st.set_color(cols[k])
				st.set_uv(uvs[k])
				st.add_vertex(verts[k])
	st.generate_normals()
	var mesh := st.commit()

	var tmat := ShaderMaterial.new()
	tmat.shader = load("res://shaders/terrain_chola.gdshader") as Shader
	tmat.set_shader_parameter("road_albedo", _load_pbr("earth_road_albedo"))
	tmat.set_shader_parameter("road_normal", _load_pbr("earth_road_normal"))
	tmat.set_shader_parameter("road_rough", _load_pbr("earth_road_roughness"))
	tmat.set_shader_parameter("grass_albedo", _load_pbr("delta_grass_albedo"))
	tmat.set_shader_parameter("grass_normal", _load_pbr("delta_grass_normal"))
	tmat.set_shader_parameter("grass_rough", _load_pbr("delta_grass_roughness"))
	tmat.set_shader_parameter("mud_albedo", _load_pbr("river_mud_albedo"))
	tmat.set_shader_parameter("mud_normal", _load_pbr("river_mud_normal"))
	tmat.set_shader_parameter("mud_rough", _load_pbr("river_mud_roughness"))
	tmat.set_shader_parameter("tile_scale", 0.22)

	var sb := StaticBody3D.new()
	sb.name = "DeltaGround"
	sb.collision_layer = 1
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = tmat
	sb.add_child(mi)
	var cs := CollisionShape3D.new()
	cs.shape = mesh.create_trimesh_shape()
	sb.add_child(cs)
	add_child(sb)

	# Sunken Kaveri River Water Ribbon following canal curve
	var wst := SurfaceTool.new()
	wst.begin(Mesh.PRIMITIVE_TRIANGLES)
	var wsegs := 52
	var wstep := 240.0 / float(wsegs)
	for i in range(wsegs):
		var z0 := -120.0 + i * wstep
		var z1 := z0 + wstep
		var cx0 := _canal_center_x(z0)
		var cx1 := _canal_center_x(z1)
		var hw := 10.6
		var wy := -0.32
		var v0 := Vector3(cx0 - hw, wy, z0)
		var v1 := Vector3(cx0 + hw, wy, z0)
		var v2 := Vector3(cx1 + hw, wy, z1)
		var v3 := Vector3(cx1 - hw, wy, z1)
		var tv0 := float(i) / wsegs
		var tv1 := float(i + 1) / wsegs
		wst.set_normal(Vector3.UP)
		wst.set_uv(Vector2(0.0, tv0)); wst.add_vertex(v0)
		wst.set_uv(Vector2(1.0, tv0)); wst.add_vertex(v1)
		wst.set_uv(Vector2(1.0, tv1)); wst.add_vertex(v2)
		wst.set_uv(Vector2(0.0, tv0)); wst.add_vertex(v0)
		wst.set_uv(Vector2(1.0, tv1)); wst.add_vertex(v2)
		wst.set_uv(Vector2(0.0, tv1)); wst.add_vertex(v3)
	var wmat := ShaderMaterial.new()
	wmat.shader = load("res://shaders/water_kaveri.gdshader") as Shader
	var canal := MeshInstance3D.new()
	canal.name = "KaveriCanal"
	canal.mesh = wst.commit()
	canal.material_override = wmat
	canal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(canal)

func _place_glb(path: String, pos: Vector3, yaw_deg: float = 0.0, sc: float = 1.0, col_size: Vector3 = Vector3.ZERO, vis_end: float = 260.0) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var packed := load(path) as PackedScene
	if not packed:
		return null
	var inst := packed.instantiate() as Node3D
	inst.position = pos
	inst.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	inst.scale = Vector3.ONE * sc
	_set_vis_range(inst, vis_end)
	add_child(inst)
	if col_size != Vector3.ZERO:
		var sb := StaticBody3D.new()
		sb.collision_layer = 1
		sb.position = pos + Vector3(0.0, col_size.y * 0.5 * sc, 0.0)
		sb.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = col_size * sc
		cs.shape = bs
		sb.add_child(cs)
		add_child(sb)
	return inst

func _set_vis_range(n: Node, end_d: float) -> void:
	if n is GeometryInstance3D:
		n.visibility_range_end = end_d
	for c in n.get_children():
		_set_vis_range(c, end_d)

func _place_architecture_and_sacred_precinct() -> void:
	# Asymmetric living village street using ALL 3 varied Chola house types ([B])
	var houses := [
		# West side (facing +X toward avenue)
		["res://assets/models/chola_house_b.glb", Vector3(-13.8, 0.0, 17.5), 84.0, 1.0, Vector3(6.4, 4.4, 6.2)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(-12.6, 0.0, 4.5), 93.0, 1.0, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_c.glb", Vector3(-14.6, 0.0, -9.8), 88.0, 0.96, Vector3(10.0, 6.0, 8.6)],
		["res://assets/models/chola_house_b.glb", Vector3(-13.6, 0.0, -28.0), 96.0, 1.04, Vector3(6.4, 4.4, 6.2)],
		# East side (facing -X toward avenue)
		["res://assets/models/chola_house_c.glb", Vector3(14.4, 0.0, 19.5), -86.0, 0.98, Vector3(10.0, 6.0, 8.6)],
		["res://assets/models/chola_house_b.glb", Vector3(13.0, 0.0, 7.2), -94.0, 1.02, Vector3(6.4, 4.4, 6.2)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(13.6, 0.0, -5.8), -89.0, 1.0, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(14.4, 0.0, -20.5), -95.0, 0.96, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_b.glb", Vector3(13.8, 0.0, -33.2), -84.0, 1.05, Vector3(6.4, 4.4, 6.2)],
	]
	for h in houses:
		var pos: Vector3 = h[1]
		pos.y = _terrain_height(pos.x, pos.z)
		_place_glb(str(h[0]), pos, float(h[2]), float(h[3]), h[4] as Vector3)

	# Compound prakara walls flanking the modest Rajarajan Tiruvasal entrance gateway
	for wx in [-12.8, -19.4, -26.0, 12.8, 19.4, 26.0]:
		_place_glb("res://assets/models/stone_wall.glb", Vector3(wx, 0.0, -46.0), 0.0, 1.0, Vector3(6.4, 2.3, 0.8))

	# Granite Padithurai bathing ghat descending into the Kaveri canal
	_place_glb("res://assets/models/ghat_steps.glb", Vector3(_canal_center_x(2.0) + 9.8, 0.06, 2.0), -90.0, 1.15)

	# Historically grounded temple axial distinction ([A] Brihadisvara plan, c. 1008 CE near-completion [B]):
	# 1. Modest 3-tier Rajarajan Tiruvasal entrance Gopuram (~15 m tall)
	_place_glb("res://assets/models/gopuram_rajarajan.glb", Vector3(0.0, 0.0, -46.0), 0.0, 0.85)
	# 2. Soaring 13-tier Sri Vimana (~50 m tall) set cleanly behind an open 9.5 m inner prakara courtyard!
	_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.0, -110.0), 180.0, 1.05, Vector3(28.0, 32.0, 48.0), 380.0)

func _place_market_and_street_props() -> void:
	# Living market district along the east side of the street (z = -15 to +2)
	_place_glb("res://assets/models/market_stall.glb", Vector3(8.6, _terrain_height(8.6, -1.5), -1.5), -92.0, 1.0, Vector3(3.6, 2.6, 1.4))
	_place_glb("res://assets/models/market_stall.glb", Vector3(8.9, _terrain_height(8.9, -14.2), -14.2), -82.0, 1.0, Vector3(3.6, 2.6, 1.4))

	# Market props (scales, cloth bundles, produce baskets, wooden benches)
	_place_glb("res://assets/models/weighing_scale.glb", Vector3(7.1, _terrain_height(7.1, -0.8), -0.8), -18.0, 1.0)
	_place_glb("res://assets/models/cloth_bundles.glb", Vector3(7.0, _terrain_height(7.0, -3.1), -3.1), 24.0, 1.0)
	_place_glb("res://assets/models/cloth_bundles.glb", Vector3(7.5, _terrain_height(7.5, -15.4), -15.4), -38.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(6.6, _terrain_height(6.6, 0.2), 0.2), 14.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(7.2, _terrain_height(7.2, -12.6), -12.6), -28.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(-7.0, _terrain_height(-7.0, 1.8), 1.8), 64.0, 0.96)
	_place_glb("res://assets/models/wood_bench.glb", Vector3(-6.8, _terrain_height(-6.8, 12.6), 12.6), 88.0, 1.0)
	_place_glb("res://assets/models/wood_bench.glb", Vector3(7.1, _terrain_height(7.1, 11.4), 11.4), -90.0, 1.0)

	# Village landmarks & pottery clusters
	_place_glb("res://assets/models/bullock_cart.glb", Vector3(-8.4, _terrain_height(-8.4, -4.0), -4.0), 16.0, 1.0, Vector3(2.0, 1.8, 4.2))
	_place_glb("res://assets/models/village_well.glb", Vector3(-9.0, _terrain_height(-9.0, 21.8), 21.8), 18.0, 1.0, Vector3(2.8, 2.6, 2.8))
	_place_glb("res://assets/models/grain_storage.glb", Vector3(-9.8, _terrain_height(-9.8, -22.5), -22.5), 25.0, 1.0, Vector3(2.5, 3.6, 2.5))
	_place_glb("res://assets/models/clay_pots.glb", Vector3(6.8, _terrain_height(6.8, 13.4), 13.4), 15.0)
	_place_glb("res://assets/models/clay_pots.glb", Vector3(-7.4, _terrain_height(-7.4, 6.2), 6.2), 110.0)
	_place_glb("res://assets/models/clay_pots.glb", Vector3(7.4, _terrain_height(7.4, -18.5), -18.5), 42.0)

	# Animated rolling wooden bullock cart along the village road
	var mcart := Node3D.new()
	mcart.name = "MovingBullockCart"
	mcart.set_script(load("res://world/MovingCart.gd"))
	add_child(mcart)

func _place_roadside_stones() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 4096
	for z in range(-40, 34, 5):
		for sx: float in [-1.0, 1.0]:
			var rz: float = float(z) + rng.randf_range(-1.8, 1.8)
			var rx: float = _road_center_x(rz) + sx * rng.randf_range(4.3, 5.2)
			var y: float = _terrain_height(rx, rz) - 0.14
			_place_glb("res://assets/models/rock_boulder.glb", Vector3(rx, y, rz), rng.randf_range(0, 360), rng.randf_range(0.18, 0.36))

func _make_living_npc(node_name: String, model_path: String, pos: Vector3, yaw_deg: float, waypoints: Array[Vector3], walk_spd: float = 1.35, wait_t: float = 3.2) -> Node3D:
	var npc := Node3D.new()
	npc.name = node_name
	npc.set_script(load("res://world/LivingNPC.gd"))
	npc.model_path = model_path
	npc.npc_name = node_name
	npc.waypoints = waypoints
	npc.walk_speed = walk_spd
	npc.task_wait = wait_t
	npc.position = pos
	npc.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	add_child(npc)
	return npc

func _attach_interact(target: Node3D, prompt: String, callback: Callable) -> void:
	target.set_meta("prompt_text", prompt)
	var trig := Node3D.new()
	trig.name = target.name + "_Interact"
	trig.add_to_group("interactable")
	trig.set_meta("prompt_text", prompt)
	trig.set_script(preload("res://scripts/InteractTrigger.gd"))
	trig.on_interact_cb = callback
	target.add_child(trig)

func _make_interact_trigger(node_name: String, pos: Vector3, prompt: String, callback: Callable, model_path: String = "", yaw_deg: float = 0.0) -> Node3D:
	var n := Node3D.new()
	n.name = node_name
	n.position = pos
	n.add_to_group("interactable")
	n.set_meta("prompt_text", prompt)
	n.set_script(preload("res://scripts/InteractTrigger.gd"))
	n.on_interact_cb = callback
	if model_path != "" and ResourceLoader.exists(model_path):
		var m := (load(model_path) as PackedScene).instantiate() as Node3D
		m.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
		n.add_child(m)
	add_child(n)
	return n

func _place_interactables_and_living_npcs() -> void:
	# 1. Captain Veerapandi (Chola officer — triggers skippable Scene 05 4-shot dialogue cinematic!)
	_captain = _make_living_npc(
		"NPC_Veerapandi",
		"res://assets/models/chola_guard.glb",
		Vector3(-2.6, 0.02, 16.5),
		142.0,
		[]
	)
	_attach_interact(_captain, "தளபதி வீரபாண்டி — பேச / Captain Veerapandi", func():
		if is_instance_valid(_cinematic) and is_instance_valid(_player) and DisplayServer.get_name() != "headless":
			_cinematic.play_captain_dialogue(_player, _captain, func():
				GameState.advance_mission(1)
				GameState.toast_requested.emit("புதிய குறிக்கோள்: ஊர்மக்களிடம் பேசுங்கள் / Speak with the villagers")
			)
		else:
			SubtitleManager.show_line("veerapandi_1")
			GameState.advance_mission(1)
	)

	# 2. Village Farmer (interactable villager — advances stage 1 -> 2!)
	var farmer_pts: Array[Vector3] = [Vector3(5.6, 0.02, 10.6), Vector3(5.2, 0.02, 7.2)]
	var farmer := _make_living_npc("NPC_Farmer", "res://assets/models/npc_farmer.glb", farmer_pts[0], -110.0, farmer_pts, 1.05, 5.5)
	_attach_interact(farmer, "ஊர் உழவர் — பேச / Village Farmer", func():
		SubtitleManager.show_line("villager_concern")
		if GameState.mission_stage <= 1:
			GameState.advance_mission(2)
	)

	# 3. Merchant tending market stalls
	var merch_pts: Array[Vector3] = [Vector3(7.6, 0.02, -2.5), Vector3(7.9, 0.02, -13.0)]
	_make_living_npc("NPC_Merchant", "res://assets/models/npc_merchant.glb", merch_pts[0], -92.0, merch_pts, 1.25, 6.0)

	# 4. Water Carrier walking between Kaveri Padithurai steps and the village well
	var wc_pts: Array[Vector3] = [Vector3(_canal_center_x(2.0) + 11.4, 0.04, 2.0), Vector3(-11.0, 0.02, 16.0), Vector3(-8.4, 0.02, 20.4)]
	_make_living_npc("NPC_WaterCarrier", "res://assets/models/npc_water_carrier.glb", wc_pts[1], 165.0, wc_pts, 1.15, 4.0)

	# 5. Patrolling Villager walking down the west edge of the street
	var vil_pts: Array[Vector3] = [Vector3(-4.8, 0.02, 11.5), Vector3(-4.6, 0.02, -9.5), Vector3(-4.8, 0.02, -24.0)]
	_make_living_npc("NPC_Villager", "res://assets/models/npc_villager_a.glb", vil_pts[0], 180.0, vil_pts, 1.35, 3.8)

	# 6. Elder Kandan standing before Rajarajan Tiruvasal gateway (completes Mission 001!)
	var elder := _make_living_npc("NPC_ElderKandan", "res://assets/models/npc_character.glb", Vector3(3.8, 0.02, -37.5), -18.0, [])
	_attach_interact(elder, "பெரியவர் கந்தன் — பேச / Elder Kandan", func():
		SubtitleManager.show_line("elder_complete")
		if GameState.mission_stage >= 5:
			GameState.advance_mission(6)
	)

	# Mission 001 physical anchors (NO giant floating Label3D!)
	_make_interact_trigger("KaveriBankAnchor", Vector3(_canal_center_x(2.0) + 10.6, 0.12, 2.0), "காவிரி வாய்க்கால் / Kaveri Canal Bank [B]", func():
		SubtitleManager.show_line("canal_fact")
		if GameState.mission_stage <= 2:
			GameState.advance_mission(3)
	)

	_make_interact_trigger("InscriptionStele", Vector3(-5.6, _terrain_height(-5.6, -16.0), -16.0), "கல்வெட்டு [A] / Read Inscription Stele", func():
		SubtitleManager.show_line("stele_fact")
		if GameState.mission_stage <= 3:
			GameState.advance_mission(4)
	, "res://assets/models/chola_inscription_stele.glb", 35.0)

	var post := Node3D.new()
	post.name = "TrainingPost"
	post.position = Vector3(5.6, _terrain_height(5.6, 4.0), 4.0)
	post.set_script(load("res://combat/TrainingPost.gd"))
	add_child(post)

func _place_varied_foliage_and_grass() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 2026
	var palm_paths := ["res://assets/models/coconut_palm.glb", "res://assets/models/coconut_palm_b.glb"]
	var tree_paths := ["res://assets/models/tree_broadleaf.glb", "res://assets/models/tree_neem_b.glb"]

	for z in range(-52, 36, 11):
		var pz := float(z) + rng.randf_range(-2.2, 2.2)
		var px := _canal_center_x(pz) + 11.4 + rng.randf_range(-0.6, 1.4)
		_place_glb(palm_paths[absi(z) % 2], Vector3(px, _terrain_height(px, pz) - 0.1, pz), rng.randf_range(0, 360), rng.randf_range(0.88, 1.24))
		var rx := _canal_center_x(pz) - 12.2 + rng.randf_range(-1.5, 1.0)
		_place_glb(palm_paths[(absi(z) + 1) % 2], Vector3(rx, _terrain_height(rx, pz) - 0.1, pz), rng.randf_range(0, 360), rng.randf_range(0.85, 1.28))

	for i in range(34):
		var ang := float(i) / 34.0 * TAU
		var d := rng.randf_range(35.0, 82.0)
		var x := cos(ang) * d
		var z := sin(ang) * d - 24.0
		if absf(x) < 17.5 and z > -128.0 and z < 36.0:
			continue
		if absf(x - _canal_center_x(z)) < 11.0:
			continue
		var path: String = tree_paths[i % 2] if i % 3 != 0 else palm_paths[i % 2]
		_place_glb(path, Vector3(x, _terrain_height(x, z) - 0.12, z), rng.randf_range(0, 360), rng.randf_range(0.86, 1.32))

	for i in range(20):
		var rz := rng.randf_range(-46.0, 34.0)
		var side := 1.0 if i % 2 == 0 else -1.0
		var rx := _canal_center_x(rz) + side * rng.randf_range(7.2, 10.6)
		if i % 3 == 0:
			_place_glb("res://assets/models/rock_boulder.glb", Vector3(rx, _terrain_height(rx, rz) - 0.15, rz), rng.randf_range(0, 360), rng.randf_range(0.55, 1.25))
		else:
			_place_glb("res://assets/models/canal_reed.glb", Vector3(rx, _terrain_height(rx, rz) - 0.08, rz), rng.randf_range(0, 360), rng.randf_range(0.85, 1.35))

	var shrub_spots := [
		Vector3(-10.5, 0, 14.5), Vector3(11.0, 0, 15.5), Vector3(-11.2, 0, -4.5),
		Vector3(11.5, 0, -16.5), Vector3(-9.8, 0, -42.5), Vector3(9.8, 0, -42.5),
		Vector3(-16.0, 0, -43.5), Vector3(16.0, 0, -43.5),
	]
	for s in shrub_spots:
		_place_glb("res://assets/models/shrub_cluster.glb", Vector3(s.x, _terrain_height(s.x, s.z), s.z), rng.randf_range(0, 360), rng.randf_range(0.85, 1.25))

	_scatter_grass_multimesh(rng)

func _extract_mesh(glb_path: String) -> Mesh:
	if not ResourceLoader.exists(glb_path):
		return null
	var sc := (load(glb_path) as PackedScene).instantiate()
	var found: Mesh = null
	var stack := [sc]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D and cur.mesh:
			found = cur.mesh
			break
		for c in cur.get_children():
			stack.append(c)
	sc.queue_free()
	return found

func _scatter_grass_multimesh(rng: RandomNumberGenerator) -> void:
	var gm := _extract_mesh("res://assets/models/grass_tuft.glb")
	if gm == null:
		return
	var count := 1600 if not OS.has_feature("android") else 280
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = gm
	mm.instance_count = count

	var placed := 0
	var tries := 0
	while placed < count and tries < count * 5:
		tries += 1
		var x := rng.randf_range(-58.0, 58.0)
		var z := rng.randf_range(-64.0, 38.0)
		if absf(x - _road_center_x(z)) < 5.3:
			continue
		if absf(x - _canal_center_x(z)) < 8.6:
			continue
		if absf(x) < 22.0 and z < -42.0:
			continue
		var y := _terrain_height(x, z)
		var b := Basis().rotated(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3.ONE * rng.randf_range(0.75, 1.55))
		mm.set_instance_transform(placed, Transform3D(b, Vector3(x, y - 0.04, z)))
		placed += 1
	mm.visible_instance_count = placed

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "GrassMultiMesh"
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.28, 0.35, 0.15)
	mat.roughness = 0.84
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mmi.material_override = mat
	add_child(mmi)

func _place_lamps() -> void:
	for z in [14.0, -3.5, -22.0, -39.5]:
		for sx in [-5.4, 5.4]:
			var lmp := _place_glb("res://assets/models/oil_lamp_vilakku.glb", Vector3(sx, _terrain_height(sx, z), z))
			if lmp:
				var ol := OmniLight3D.new()
				ol.position = Vector3(0.0, 1.85, 0.0)
				ol.light_color = Color(1.0, 0.72, 0.32)
				ol.light_energy = 1.8
				ol.omni_range = 10.5
				lmp.add_child(ol)
				_lamp_lights.append(ol)

func _spawn_player() -> void:
	_player = CharacterBody3D.new()
	_player.name = "RajarajaPlayer"
	_player.set_script(load("res://characters/RajarajaPlayer.gd"))
	_player.position = Vector3(0.0, _terrain_height(0.0, 22.0) + 0.12, 22.0)
	add_child(_player)
