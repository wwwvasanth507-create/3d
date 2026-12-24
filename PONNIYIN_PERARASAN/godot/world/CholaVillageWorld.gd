extends Node3D
## Reconstructed Chola-era Thanjavur village & Kaveri canal environment (~1008 CE [B]).

func _ready() -> void:
	var env_n := _setup_env()
	var sun_n := _setup_sun()
	QualityManager.register_scene(env_n, sun_n)

	_build_ground_and_canal()
	_place_village_architecture()
	_place_interactables()
	_place_foliage_and_lamps()
	_spawn_player()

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

	# Welcome line on spawn (clearly labeled fictional framing [C])
	call_deferred("_play_opening")

func _play_opening() -> void:
	SubtitleManager.show_line("intro_guard")

func _setup_env() -> WorldEnvironment:
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	var env := Environment.new()
	var sky := Sky.new()
	var psm := ProceduralSkyMaterial.new()
	psm.sky_top_color = Color(0.18, 0.42, 0.78)
	psm.sky_horizon_color = Color(0.84, 0.78, 0.68) # Warm golden South Indian morning
	psm.ground_bottom_color = Color(0.18, 0.16, 0.10)
	psm.ground_horizon_color = Color(0.68, 0.62, 0.50)
	sky.sky_material = psm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.68
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.fog_enabled = true
	env.fog_density = 0.0018
	env.glow_enabled = true
	env.glow_intensity = 0.28
	we.environment = env
	add_child(we)
	return we

func _setup_sun() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.name = "SunLight"
	sun.light_color = Color(1.0, 0.94, 0.80)
	sun.light_energy = 1.75
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 135.0
	sun.rotation_degrees = Vector3(-40.0, -32.0, 0.0)
	add_child(sun)
	return sun

func _load_tex(p: String) -> Texture2D:
	return load(p) as Texture2D if ResourceLoader.exists(p) else null

func _place_glb(path: String, pos: Vector3, yaw_deg: float = 0.0, sc: float = 1.0, col_size: Vector3 = Vector3.ZERO) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var packed := load(path) as PackedScene
	if not packed:
		return null
	var inst := packed.instantiate() as Node3D
	inst.position = pos
	inst.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	inst.scale = Vector3.ONE * sc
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

func _build_ground_and_canal() -> void:
	var gmat := StandardMaterial3D.new()
	gmat.albedo_texture = _load_tex("res://assets/textures/grass_albedo.png")
	gmat.uv1_scale = Vector3(24.0, 24.0, 1.0)
	gmat.albedo_color = Color(0.86, 0.90, 0.72)
	gmat.roughness = 0.94

	var sb := StaticBody3D.new()
	sb.name = "DeltaGround"
	sb.collision_layer = 1
	sb.position = Vector3(0.0, -0.5, 0.0)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = Vector3(260.0, 1.0, 260.0)
	mi.mesh = bm; mi.material_override = gmat; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sb.add_child(mi)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new(); bs.size = Vector3(260.0, 1.0, 260.0)
	cs.shape = bs
	sb.add_child(cs)
	add_child(sb)

	# Warm packed-earth ancient village road leading north to the temple
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = Color(0.62, 0.49, 0.34)
	rmat.roughness = 0.95
	var road := MeshInstance3D.new()
	var rbm := BoxMesh.new(); rbm.size = Vector3(9.0, 0.06, 130.0)
	road.mesh = rbm; road.material_override = rmat; road.position = Vector3(0.0, 0.01, -18.0)
	road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(road)

	# Kaveri Irrigation Canal (west side — [B] reconstruction)
	var wmat := ShaderMaterial.new()
	wmat.shader = load("res://shaders/water.gdshader") as Shader
	var canal := MeshInstance3D.new()
	canal.name = "KaveriCanal"
	var pm := PlaneMesh.new(); pm.size = Vector2(22.0, 180.0); pm.subdivide_width = 10; pm.subdivide_depth = 24
	canal.mesh = pm; canal.material_override = wmat; canal.position = Vector3(-28.0, 0.08, -10.0)
	canal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(canal)

func _place_village_architecture() -> void:
	# Reconstructed Chola Thinnai houses lining both sides of the earthen avenue ([B])
	var houses := [
		[Vector3(-12.5, 0.0, 12.0), 90.0],
		[Vector3(12.5, 0.0, 10.0), -90.0],
		[Vector3(-12.5, 0.0, -6.0), 90.0],
		[Vector3(12.5, 0.0, -10.0), -90.0],
		[Vector3(14.5, 0.0, -28.0), -90.0],
	]
	for h in houses:
		_place_glb("res://assets/models/chola_house_thinnai.glb", h[0], h[1], 1.0, Vector3(8.5, 5.2, 7.6))

	# Reconstructed Brihadeeswarar-inspired temple vista north of the village ([B])
	_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.02, -46.0), 0.0, 0.85)
	_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.02, -92.0), 0.0, 0.78, Vector3(24.0, 26.0, 40.0))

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

func _place_interactables() -> void:
	# 1. Captain Veerapandi [C]
	_make_interact_trigger("NPC_Veerapandi", Vector3(-4.2, 0.02, 16.0), "தளபதி வீரபாண்டி / Captain Veerapandi", func():
		SubtitleManager.show_line("intro_guard")
		GameState.advance_mission(1)
	, "res://assets/models/chola_guard.glb", 145.0)

	# 2. Kaveri Canal Bank Marker [B]
	var canal_marker := _make_interact_trigger("KaveriBankAnchor", Vector3(-16.5, 0.02, 2.0), "காவிரி வாய்க்கால் / Kaveri Canal Bank [B]", func():
		SubtitleManager.show_line("canal_fact")
		GameState.advance_mission(2)
	)
	var lbl1 := Label3D.new()
	lbl1.text = "காவிரி கரை\nKaveri Canal [B]"
	lbl1.font = GameState.get_tamil_font(); lbl1.font_size = 28; lbl1.pixel_size = 0.032
	lbl1.modulate = Color(0.56, 0.90, 1.0); lbl1.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	lbl1.position = Vector3(0.0, 2.6, 0.0)
	canal_marker.add_child(lbl1)

	# 3. Granite Inscription Stele (Kalvettu) [A]
	var stele := _make_interact_trigger("InscriptionStele", Vector3(0.0, 0.02, -18.0), "கல்வெட்டு / Read Inscription [A]", func():
		SubtitleManager.show_line("stele_fact")
		GameState.advance_mission(3)
	, "res://assets/models/chola_inscription_stele.glb", 0.0)
	var lbl2 := Label3D.new()
	lbl2.text = "கல்வெட்டு [A]\nInscription Stele"
	lbl2.font = GameState.get_tamil_font(); lbl2.font_size = 28; lbl2.pixel_size = 0.032
	lbl2.modulate = Color(1.0, 0.85, 0.36); lbl2.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	lbl2.position = Vector3(0.0, 3.6, 0.0)
	stele.add_child(lbl2)

	# 4. Training Post (sword combat tutorial [B]/[C])
	var post := Node3D.new()
	post.name = "TrainingPost"
	post.position = Vector3(7.2, 0.02, -2.0)
	post.set_script(load("res://combat/TrainingPost.gd"))
	add_child(post)

	# 5. Elder Kandan near temple gopuram [C]
	_make_interact_trigger("NPC_ElderKandan", Vector3(3.6, 0.02, -37.0), "பெரியவர் கந்தன் / Elder Kandan", func():
		SubtitleManager.show_line("elder_complete")
		if GameState.mission_stage >= 4:
			GameState.advance_mission(5)
	, "res://assets/models/npc_character.glb", -15.0)

func _place_foliage_and_lamps() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 1010
	for z in range(-40, 26, 12):
		_place_glb("res://assets/models/coconut_palm.glb", Vector3(-19.0, 0.0, float(z)), rng.randf_range(0, 360), rng.randf_range(0.9, 1.25))
		_place_glb("res://assets/models/coconut_palm.glb", Vector3(19.0, 0.0, float(z)), rng.randf_range(0, 360), rng.randf_range(0.9, 1.25))
	for i in range(24):
		var ang := float(i) / 24.0 * TAU
		var d := rng.randf_range(38.0, 78.0)
		var p := Vector3(cos(ang) * d, 0.0, sin(ang) * d - 20.0)
		if absf(p.x) < 16.0 and p.z > -110.0:
			continue
		var mdl := "res://assets/models/coconut_palm.glb" if i % 2 == 0 else "res://assets/models/tree_broadleaf.glb"
		_place_glb(mdl, p, rng.randf_range(0, 360), rng.randf_range(0.9, 1.3))

	# Standing bronze oil lamps along the temple approach
	for z in [8.0, -8.0, -24.0, -38.0]:
		for sx in [-5.4, 5.4]:
			var lmp := _place_glb("res://assets/models/oil_lamp_vilakku.glb", Vector3(sx, 0.02, z))
			if lmp:
				var ol := OmniLight3D.new()
				ol.position = Vector3(0.0, 1.85, 0.0)
				ol.light_color = Color(1.0, 0.78, 0.38)
				ol.light_energy = 2.6
				ol.omni_range = 10.0
				lmp.add_child(ol)

func _spawn_player() -> void:
	var player := CharacterBody3D.new()
	player.name = "RajarajaPlayer"
	player.set_script(load("res://characters/RajarajaPlayer.gd"))
	player.position = Vector3(0.0, 0.15, 22.0)
	add_child(player)
