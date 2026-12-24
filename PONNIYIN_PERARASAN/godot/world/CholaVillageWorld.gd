extends Node3D
## Graphics Transformation V1 — Reconstructed Chola-era Thanjavur village & Kaveri canal (~1008 CE [B]).
## Features sculpted heightmap terrain, vertex-splatted 1024px PBR ground, sunken Kaveri canal,
## realistic foliage MultiMesh, village storytelling props, cinematic sky/lighting & ZERO obstructing center labels.

var _lamp_lights: Array[Light3D] = []

func _ready() -> void:
	var env_pair := _setup_env_and_sky()
	var env_n: WorldEnvironment = env_pair[0]
	var sky_mat: ShaderMaterial = env_pair[1]
	var sun_n := _setup_sun()
	var rp := _setup_reflection_probe()

	_build_sculpted_terrain_and_canal()
	_place_architecture_and_courtyard()
	_place_story_props()
	_place_interactables()
	_place_varied_foliage_and_grass()
	_place_lamps()
	_spawn_player()

	QualityManager.register_scene(env_n, sun_n, sky_mat, rp, _lamp_lights)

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

	call_deferred("_play_opening")

func _play_opening() -> void:
	SubtitleManager.show_line("intro_guard")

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
	env.ambient_light_energy = 0.44
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.90
	env.fog_enabled = true
	env.fog_density = 0.0030
	env.fog_light_color = Color(0.82, 0.64, 0.48)
	env.fog_aerial_perspective = 0.42
	env.glow_enabled = true
	env.glow_intensity = 0.25
	env.glow_bloom = 0.08
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.0
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 1.06
	we.environment = env
	add_child(we)
	return [we, sm]

func _setup_sun() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.name = "SunLight"
	sun.light_color = Color(1.0, 0.78, 0.48)
	sun.light_energy = 1.48
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.4
	sun.directional_shadow_max_distance = 140.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.rotation_degrees = Vector3(-19.0, -56.0, 0.0)
	add_child(sun)
	return sun

func _setup_reflection_probe() -> ReflectionProbe:
	var rp := ReflectionProbe.new()
	rp.name = "VillageReflectionProbe"
	rp.position = Vector3(0.0, 12.0, -10.0)
	rp.size = Vector3(130.0, 42.0, 160.0)
	rp.intensity = 0.75
	rp.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(rp)
	return rp

func _canal_center_x(z: float) -> float:
	return -28.0 + sin(z * 0.032) * 3.8

func _road_center_x(z: float) -> float:
	return sin(z * 0.035) * 1.4 if z > -42.0 else 0.0

func _terrain_height(x: float, z: float) -> float:
	# Flat central avenue & temple plaza for clean architecture & walking
	var dist_center := Vector2(x * 0.8, (z + 20.0) * 0.45).length()
	var h := 0.0
	# Gentle rolling outer Kaveri valley horizon mounds
	if dist_center > 38.0:
		var t := clampf((dist_center - 38.0) / 55.0, 0.0, 1.0)
		h += t * t * (2.6 + 1.8 * sin(x * 0.065) * cos(z * 0.055) + 1.1 * sin((x + z) * 0.04))
	# Slight organic micro-undulation outside road/plaza
	var rcx := _road_center_x(z)
	var d_road := absf(x - rcx)
	if d_road > 6.5 and not (absf(x) < 34.0 and z < -45.0):
		h += 0.14 * sin(x * 0.18) * cos(z * 0.16)
	# Sunken Kaveri irrigation canal bed!
	var ccx := _canal_center_x(z)
	var dc := absf(x - ccx)
	if dc < 13.5:
		var bank := smoothstep(6.2, 13.5, dc)
		h = lerpf(-1.75, h, bank)
		if dc >= 8.5 and dc < 13.5:
			h += (1.0 - absf(dc - 11.0) / 2.5) * 0.32 # Slight raised earthen bund
	return h

func _load_pbr(name_str: String) -> Texture2D:
	var p := "res://assets/textures/pbr/%s.png" % name_str
	return load(p) as Texture2D if ResourceLoader.exists(p) else null

func _build_sculpted_terrain_and_canal() -> void:
	var span := 240.0
	var segs := 88 if not OS.has_feature("android") else 56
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

			# Vertex splat weights: R=earth_road, G=delta_grass, B=wet river_mud
			var d_road := absf(x - rcx)
			var road_w := 1.0 - smoothstep(3.8, 7.6, d_road)
			if z < -96.0 or z > 48.0:
				road_w *= 1.0 - smoothstep(46.0, 56.0, absf(z + 24.0))
			# Temple courtyard compacted earth/stone blend
			if absf(x) < 22.0 and z > -110.0 and z < -42.0:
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
	var wsegs := 48
	var wstep := 220.0 / float(wsegs)
	for i in range(wsegs):
		var z0 := -110.0 + i * wstep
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

func _place_glb(path: String, pos: Vector3, yaw_deg: float = 0.0, sc: float = 1.0, col_size: Vector3 = Vector3.ZERO, vis_end: float = 240.0) -> Node3D:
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

func _place_architecture_and_courtyard() -> void:
	# Reconstructed Chola Thinnai houses framing the avenue cleanly ([B])
	var houses := [
		[Vector3(-12.8, _terrain_height(-12.8, 12.0), 12.0), 90.0],
		[Vector3(13.2, _terrain_height(13.2, 11.0), 11.0), -90.0],
		[Vector3(-13.2, _terrain_height(-13.2, -10.0), -10.0), 86.0],
		[Vector3(13.8, _terrain_height(13.8, -11.5), -11.5), -88.0],
		[Vector3(15.2, _terrain_height(15.2, -29.0), -29.0), -94.0],
		[Vector3(-14.6, _terrain_height(-14.6, -31.0), -31.0), 92.0],
	]
	for h in houses:
		_place_glb("res://assets/models/chola_house_thinnai.glb", h[0], h[1], 1.0, Vector3(8.5, 5.2, 7.6))

	# Stone boundary compound walls flanking the Gopuram entrance
	for wx in [-13.5, -20.2, 13.5, 20.2]:
		_place_glb("res://assets/models/stone_wall.glb", Vector3(wx, 0.0, -45.0), 0.0, 1.0, Vector3(6.4, 2.3, 0.8))

	# Granite Padithurai bathing ghat descending into the Kaveri canal!
	_place_glb("res://assets/models/ghat_steps.glb", Vector3(_canal_center_x(2.0) + 9.8, 0.06, 2.0), -90.0, 1.15)

	# Monumental Gopuram gateway & Brihadeeswarar-inspired temple vista ([B])
	_place_glb("res://assets/models/gopuram_chola.glb", Vector3(0.0, 0.0, -45.0), 0.0, 0.92)
	_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.0, -90.0), 0.0, 0.82, Vector3(26.0, 28.0, 44.0))

func _place_story_props() -> void:
	# Authentic Chola village storytelling props (carts, market stalls, well, pots, granaries!)
	_place_glb("res://assets/models/bullock_cart.glb", Vector3(7.4, _terrain_height(7.4, 18.0), 18.0), -28.0, 1.0, Vector3(2.0, 1.8, 4.2))
	_place_glb("res://assets/models/market_stall.glb", Vector3(9.4, _terrain_height(9.4, -2.0), -2.0), -90.0, 1.0, Vector3(3.6, 2.6, 1.4))
	_place_glb("res://assets/models/market_stall.glb", Vector3(9.6, _terrain_height(9.6, -21.0), -21.0), -82.0, 1.0, Vector3(3.6, 2.6, 1.4))
	_place_glb("res://assets/models/village_well.glb", Vector3(-9.2, _terrain_height(-9.2, 22.0), 22.0), 18.0, 1.0, Vector3(2.8, 2.6, 2.8))
	_place_glb("res://assets/models/grain_storage.glb", Vector3(-9.5, _terrain_height(-9.5, -23.0), -23.0), 25.0, 1.0, Vector3(2.5, 3.6, 2.5))
	_place_glb("res://assets/models/clay_pots.glb", Vector3(6.8, _terrain_height(6.8, 12.2), 12.2), 15.0)
	_place_glb("res://assets/models/clay_pots.glb", Vector3(-7.6, _terrain_height(-7.6, 6.4), 6.4), 110.0)
	_place_glb("res://assets/models/clay_pots.glb", Vector3(7.6, _terrain_height(7.6, -15.5), -15.5), 42.0)

	# Ambient background villagers (varied models, zero clones!)
	_place_glb("res://assets/models/npc_merchant.glb", Vector3(11.4, _terrain_height(11.4, -2.0), -2.0), -90.0, 1.0)
	_place_glb("res://assets/models/npc_villager_a.glb", Vector3(-7.2, _terrain_height(-7.2, 20.5), 20.5), 115.0, 1.0)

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
	# NO giant floating center Label3D! Crisp prompts appear neatly in the bottom HUD pill when close.
	_make_interact_trigger("NPC_Veerapandi", Vector3(-4.2, 0.02, 16.0), "தளபதி வீரபாண்டி / Captain Veerapandi", func():
		SubtitleManager.show_line("intro_guard")
		GameState.advance_mission(1)
	, "res://assets/models/chola_guard.glb", 145.0)

	_make_interact_trigger("KaveriBankAnchor", Vector3(_canal_center_x(2.0) + 10.6, 0.12, 2.0), "காவிரி வாய்க்கால் / Kaveri Canal Bank [B]", func():
		SubtitleManager.show_line("canal_fact")
		GameState.advance_mission(2)
	)

	# Stele positioned respectfully on the left edge of the avenue so Gopuram vista is 100% unobstructed!
	_make_interact_trigger("InscriptionStele", Vector3(-5.0, _terrain_height(-5.0, -16.0), -16.0), "கல்வெட்டு [A] / Read Inscription Stele", func():
		SubtitleManager.show_line("stele_fact")
		GameState.advance_mission(3)
	, "res://assets/models/chola_inscription_stele.glb", 35.0)

	var post := Node3D.new()
	post.name = "TrainingPost"
	post.position = Vector3(5.8, _terrain_height(5.8, 3.5), 3.5)
	post.set_script(load("res://combat/TrainingPost.gd"))
	add_child(post)

	_make_interact_trigger("NPC_ElderKandan", Vector3(3.8, 0.02, -37.0), "பெரியவர் கந்தன் / Elder Kandan", func():
		SubtitleManager.show_line("elder_complete")
		if GameState.mission_stage >= 4:
			GameState.advance_mission(5)
	, "res://assets/models/npc_character.glb", -18.0)

func _place_varied_foliage_and_grass() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 2026
	var palm_paths := ["res://assets/models/coconut_palm.glb", "res://assets/models/coconut_palm_b.glb"]
	var tree_paths := ["res://assets/models/tree_broadleaf.glb", "res://assets/models/tree_neem_b.glb"]

	# Riverbank palms framing the Kaveri canal organically
	for z in range(-48, 34, 11):
		var pz := float(z) + rng.randf_range(-2.2, 2.2)
		var px := _canal_center_x(pz) + 11.4 + rng.randf_range(-0.6, 1.4)
		_place_glb(palm_paths[z % 2], Vector3(px, _terrain_height(px, pz) - 0.1, pz), rng.randf_range(0, 360), rng.randf_range(0.88, 1.24))
		var rx := _canal_center_x(pz) - 12.2 + rng.randf_range(-1.5, 1.0)
		_place_glb(palm_paths[(z + 1) % 2], Vector3(rx, _terrain_height(rx, pz) - 0.1, pz), rng.randf_range(0, 360), rng.randf_range(0.85, 1.28))

	# Outer varied neem & palm grove framing the village skyline
	for i in range(30):
		var ang := float(i) / 30.0 * TAU
		var d := rng.randf_range(34.0, 74.0)
		var x := cos(ang) * d
		var z := sin(ang) * d - 20.0
		if absf(x) < 16.0 and z > -108.0 and z < 34.0:
			continue
		if absf(x - _canal_center_x(z)) < 11.0:
			continue
		var path: String = tree_paths[i % 2] if i % 3 != 0 else palm_paths[i % 2]
		_place_glb(path, Vector3(x, _terrain_height(x, z) - 0.12, z), rng.randf_range(0, 360), rng.randf_range(0.86, 1.32))

	# Riverbank boulders & reeds
	for i in range(18):
		var rz := rng.randf_range(-42.0, 32.0)
		var side := 1.0 if i % 2 == 0 else -1.0
		var rx := _canal_center_x(rz) + side * rng.randf_range(7.2, 10.6)
		if i % 3 == 0:
			_place_glb("res://assets/models/rock_boulder.glb", Vector3(rx, _terrain_height(rx, rz) - 0.15, rz), rng.randf_range(0, 360), rng.randf_range(0.55, 1.25))
		else:
			_place_glb("res://assets/models/canal_reed.glb", Vector3(rx, _terrain_height(rx, rz) - 0.08, rz), rng.randf_range(0, 360), rng.randf_range(0.85, 1.35))

	# Shrub clusters along house & wall bases
	var shrub_spots := [Vector3(-10.5, 0, 17.5), Vector3(11.0, 0, 16.5), Vector3(-11.2, 0, -4.5), Vector3(11.5, 0, -16.5), Vector3(-9.8, 0, -42.5), Vector3(9.8, 0, -42.5)]
	for s in shrub_spots:
		_place_glb("res://assets/models/shrub_cluster.glb", Vector3(s.x, _terrain_height(s.x, s.z), s.z), rng.randf_range(0, 360), rng.randf_range(0.85, 1.25))

	# Dense single-draw-call GPU MultiMesh grass tufts!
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
	var count := 1400 if not OS.has_feature("android") else 260
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = gm
	mm.instance_count = count

	var placed := 0
	var tries := 0
	while placed < count and tries < count * 5:
		tries += 1
		var x := rng.randf_range(-56.0, 56.0)
		var z := rng.randf_range(-62.0, 38.0)
		# Keep road, courtyard & canal bed clear of grass
		if absf(x - _road_center_x(z)) < 5.6:
			continue
		if absf(x - _canal_center_x(z)) < 8.6:
			continue
		if absf(x) < 20.0 and z < -42.0:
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
	mat.albedo_color = Color(0.28, 0.36, 0.14)
	mat.roughness = 0.82
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mmi.material_override = mat
	add_child(mmi)

func _place_lamps() -> void:
	for z in [12.0, -4.0, -22.0, -39.0]:
		for sx in [-5.6, 5.6]:
			var lmp := _place_glb("res://assets/models/oil_lamp_vilakku.glb", Vector3(sx, _terrain_height(sx, z), z))
			if lmp:
				var ol := OmniLight3D.new()
				ol.position = Vector3(0.0, 1.85, 0.0)
				ol.light_color = Color(1.0, 0.72, 0.30)
				ol.light_energy = 4.2
				ol.omni_range = 11.0
				lmp.add_child(ol)
				_lamp_lights.append(ol)

func _spawn_player() -> void:
	var player := CharacterBody3D.new()
	player.name = "RajarajaPlayer"
	player.set_script(load("res://characters/RajarajaPlayer.gd"))
	player.position = Vector3(0.0, _terrain_height(0.0, 22.0) + 0.15, 22.0)
	add_child(player)
