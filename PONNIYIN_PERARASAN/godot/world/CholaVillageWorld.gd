extends Node3D
## Graphics V3 — Reconstructed Chola-era Thanjavur village & Kaveri canal (~1008 CE [B]).
## V3 Upgrades:
## - Expanded 440x440 m sculpted terrain with rolling distant horizon hills behind the temple
## - Continuous 430 m Kaveri canal with true vertex-baked water depth (COLOR.r) & smooth wet-mud bank (ZERO sharp edge!)
## - Cart-rut darkened tracks blended into earthen avenue
## - Upgraded V3 temple (pilasters, devakoshta niches, kudu arches, dvarapala, colonnade wing walls, granite Nandi)
## - Flickering oil-lamp flames, courtyard incense smoke wisps, floating warm dust motes
## - Full 3D positional audio (river, temple bell, market murmur, cart creak) + crossfading Mohanam music!

var _lamp_lights: Array[Light3D] = []
var _lamp_flames: Array[MeshInstance3D] = []
var _flame_t: float = 0.0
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
	_place_lamps_and_atmosphere()
	_spawn_player()
	_setup_world_audio()

	QualityManager.register_scene(env_n, sun_n, sky_mat, rp, _lamp_lights)
	QualityManager.time_preset_changed.connect(_on_time_changed)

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

func _setup_world_audio() -> void:
	if not is_instance_valid(AudioManager):
		return
	AudioManager.play_music("village_exploration", 1.2)
	AudioManager.play_ambience("village_day")
	# 3D positional river stream along the Kaveri bank
	var riv := Node3D.new(); riv.position = Vector3(_canal_center_x(2.0), 0.2, 2.0)
	add_child(riv)
	AudioManager.create_3d_emitter(riv, "res://audio/ambience/kaveri_river.ogg", 44.0, 2.0, "Ambience")
	# 3D sacred temple bell ambience at Rajarajan Tiruvasal
	var t_aud := Node3D.new(); t_aud.position = Vector3(0.0, 3.0, -52.0)
	add_child(t_aud)
	AudioManager.create_3d_emitter(t_aud, "res://audio/ambience/temple_sacred.ogg", 48.0, -1.0, "Ambience")
	# 3D market bazaar murmur + distant villager voices
	var m_aud := Node3D.new(); m_aud.position = Vector3(8.5, 1.5, -5.0)
	add_child(m_aud)
	AudioManager.create_3d_emitter(m_aud, "res://audio/ambience/market_murmur.ogg", 26.0, -4.0, "Ambience")
	AudioManager.create_3d_emitter(m_aud, "res://audio/ambience/village_voices.ogg", 28.0, -5.5, "Ambience")
	# 3D agricultural activity near eastern farming plots & NPC_Farmer
	var f_aud := Node3D.new(); f_aud.position = Vector3(7.0, 1.0, 9.5)
	add_child(f_aud)
	AudioManager.create_3d_emitter(f_aud, "res://audio/ambience/farm_activity.ogg", 22.0, -4.0, "Ambience")
	# 3D delta birdsong & wind breeze across coconut grove & avenue
	var b_aud := Node3D.new(); b_aud.position = Vector3(-12.0, 4.5, 8.0)
	add_child(b_aud)
	AudioManager.create_3d_emitter(b_aud, "res://audio/ambience/birds_dawn.ogg", 42.0, -4.5, "Ambience")
	var w_aud := Node3D.new(); w_aud.position = Vector3(0.0, 4.0, -12.0)
	add_child(w_aud)
	AudioManager.create_3d_emitter(w_aud, "res://audio/ambience/wind_breeze.ogg", 56.0, -6.5, "Ambience")

func _on_time_changed(tp: String) -> void:
	if not is_instance_valid(AudioManager):
		return
	if tp == "Night":
		AudioManager.play_music("night_music", 1.5)
		AudioManager.play_ambience("night_ambience")
	else:
		AudioManager.play_music("village_exploration", 1.5)
		AudioManager.play_ambience("village_day")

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
	env.fog_density = 0.0017
	env.fog_light_color = Color(0.76, 0.79, 0.82)
	env.fog_aerial_perspective = 0.42
	env.glow_enabled = true
	env.glow_intensity = 0.20
	env.glow_bloom = 0.06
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
	sun.directional_shadow_max_distance = 145.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.rotation_degrees = Vector3(-32.0, -48.0, 0.0)
	add_child(sun)
	return sun

func _setup_reflection_probe() -> ReflectionProbe:
	var rp := ReflectionProbe.new()
	rp.name = "VillageReflectionProbe"
	rp.position = Vector3(0.0, 12.0, -10.0)
	rp.size = Vector3(140.0, 48.0, 185.0)
	rp.intensity = 0.65
	rp.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(rp)
	return rp

func _canal_center_x(z: float) -> float:
	# Shifted cleanly west (-35.5) so ALL village houses & prakara walls sit on dry lush ground!
	var bend := -35.5 + sin(z * 0.028) * 3.8
	if z < -38.0:
		bend -= smoothstep(-38.0, -90.0, z) * 14.0
	return bend

func _road_center_x(z: float) -> float:
	return sin(z * 0.035) * 1.1 if z > -42.0 else 0.0

func _terrain_height(x: float, z: float) -> float:
	var h := 0.0
	# Flat central avenue & temple plaza
	var in_plaza := (absf(x) < 30.0 and z > -145.0 and z < -42.0)
	var dist_center := Vector2(x * 0.72, (z + 25.0) * 0.42).length()
	if dist_center > 44.0 and not in_plaza:
		var t := clampf((dist_center - 44.0) / 85.0, 0.0, 1.0)
		h += t * t * (6.5 + 4.8 * sin(x * 0.038) * cos(z * 0.032) + 3.2 * sin((x - z) * 0.024))
	# Rolling natural distant hills beyond z = -148 so horizon NEVER shows a flat cut shelf!
	if z < -144.0:
		var ht := clampf((-144.0 - z) / 70.0, 0.0, 1.0)
		h += ht * ht * (14.0 + 6.0 * sin(x * 0.032 + 0.7) + 3.5 * cos(x * 0.068))
	var rcx := _road_center_x(z)
	var d_road := absf(x - rcx)
	if d_road > 6.5 and not in_plaza:
		h += 0.14 * sin(x * 0.18) * cos(z * 0.16)
	# Subtle cart-wheel ruts on village road
	if d_road < 4.5 and z > -40.0 and z < 36.0:
		var rut := exp(-pow((absf(x - (rcx + 2.5)) - 0.92) / 0.22, 2.0))
		h -= rut * 0.045
	# Smooth gradual Kaveri river bank slope (keeps houses >= -14.6 completely dry!)
	var ccx := _canal_center_x(z)
	var dc := absf(x - ccx)
	if dc < 14.8:
		var bank := smoothstep(4.2, 14.8, dc)
		var bed := -1.85 + 0.12 * sin(z * 0.09)
		h = lerpf(bed, h, bank)
		if dc >= 11.4 and dc < 14.8:
			h += (1.0 - absf(dc - 13.1) / 1.7) * 0.22
	return h

func _load_pbr(name_str: String) -> Texture2D:
	var p := "res://assets/textures/pbr/%s.png" % name_str
	return load(p) as Texture2D if ResourceLoader.exists(p) else null

func _build_sculpted_terrain_and_canal() -> void:
	var span := 440.0
	var segs := 120 if not OS.has_feature("android") else 64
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
			if absf(x) < 26.0 and z > -144.0 and z < -42.0:
				road_w = maxf(road_w, 0.88)
			var d_canal := absf(x - ccx)
			# Smooth damp shoreline mud band transitioning naturally up from the submerged bed
			var mud_w := 1.0 - smoothstep(8.2, 14.5, d_canal)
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
	var _t := func(pack: String, suffix: String, fallback: String) -> Texture2D:
		var cp := "res://assets/textures/cc0_2k/%s/%s_%s.jpg" % [pack, pack, suffix]
		return load(cp) as Texture2D if ResourceLoader.exists(cp) else _load_pbr(fallback)
	tmat.set_shader_parameter("road_albedo", _t.call("muddy_tracks", "Diffuse", "earth_road_albedo"))
	tmat.set_shader_parameter("road_normal", _t.call("muddy_tracks", "nor_gl", "earth_road_normal"))
	tmat.set_shader_parameter("road_rough", _t.call("muddy_tracks", "Rough", "earth_road_roughness"))
	tmat.set_shader_parameter("grass_albedo", _t.call("leafy_grass", "Diffuse", "delta_grass_albedo"))
	tmat.set_shader_parameter("grass_normal", _t.call("leafy_grass", "nor_gl", "delta_grass_normal"))
	tmat.set_shader_parameter("grass_rough", _t.call("leafy_grass", "Rough", "delta_grass_roughness"))
	tmat.set_shader_parameter("mud_albedo", _t.call("brown_mud_rocks_01", "Diffuse", "river_mud_albedo"))
	tmat.set_shader_parameter("mud_normal", _t.call("brown_mud_rocks_01", "nor_gl", "river_mud_normal"))
	tmat.set_shader_parameter("mud_rough", _t.call("brown_mud_rocks_01", "Rough", "river_mud_roughness"))
	tmat.set_shader_parameter("tile_scale", 0.24)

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

	# Continuous Kaveri water ribbon extending z = -215..+215 with TRUE world-space depth baked into COLOR.r!
	var wy := -0.34
	var hw := 12.2
	var z_segs := 88
	var x_segs := 14
	var z_min := -215.0
	var z_max := 215.0
	var wst := SurfaceTool.new()
	wst.begin(Mesh.PRIMITIVE_TRIANGLES)

	var wverts: Array[Vector3] = []
	var wcols: Array[Color] = []
	var wstride := x_segs + 1
	wverts.resize((z_segs + 1) * wstride)
	wcols.resize((z_segs + 1) * wstride)

	for iz in range(z_segs + 1):
		var z := lerpf(z_min, z_max, float(iz) / float(z_segs))
		var cx := _canal_center_x(z)
		for ix in range(wstride):
			var u := float(ix) / float(x_segs)
			var x := cx + lerpf(-hw, hw, u)
			var ty := _terrain_height(x, z)
			var depth := clampf((wy - ty) / 1.40, 0.0, 1.0)
			var idx := iz * wstride + ix
			wverts[idx] = Vector3(x, wy, z)
			wcols[idx] = Color(depth, 0.0, 0.0, 1.0)

	for iz in range(z_segs):
		for ix in range(x_segs):
			var i0 := iz * wstride + ix
			var i1 := i0 + 1
			var i2 := i0 + wstride + 1
			var i3 := i0 + wstride
			for k in [i0, i1, i2, i0, i2, i3]:
				wst.set_normal(Vector3.UP)
				wst.set_color(wcols[k])
				wst.add_vertex(wverts[k])

	var wmat := ShaderMaterial.new()
	wmat.shader = load("res://shaders/water_kaveri.gdshader") as Shader
	var canal := MeshInstance3D.new()
	canal.name = "KaveriCanal"
	canal.mesh = wst.commit()
	canal.material_override = wmat
	canal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(canal)

func _attach_trimesh_collision(node: Node) -> void:
	if node is MeshInstance3D and node.mesh:
		# Per-mesh exact static triangle collision prevents walking through temple/gopuram/houses or sinking into plinths/stairs!
		node.create_trimesh_collision()
		for ch in node.get_children():
			if ch is StaticBody3D:
				ch.collision_layer = 1
	for c in node.get_children():
		_attach_trimesh_collision(c)

func _place_glb(path: String, pos: Vector3, yaw_deg: float = 0.0, sc: float = 1.0, col_mode: Variant = Vector3.ZERO, vis_end: float = 380.0, add_wind: bool = false) -> Node3D:
	var use_lod1: bool = (QualityManager.current_preset == "LOW" or OS.has_feature("android"))
	var lod_p := path.replace(".glb", "_lod1.glb")
	var chosen := lod_p if (use_lod1 and path.ends_with(".glb") and ResourceLoader.exists(lod_p)) else path
	if not ResourceLoader.exists(chosen):
		return null
	var packed := load(chosen) as PackedScene
	if not packed:
		return null
	var inst := packed.instantiate() as Node3D
	inst.position = pos
	inst.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
	inst.scale = Vector3.ONE * sc
	_set_vis_range(inst, vis_end)
	if add_wind:
		_apply_wind_to_leaves(inst)
	add_child(inst)
	if typeof(col_mode) == TYPE_STRING and col_mode == "trimesh":
		_attach_trimesh_collision(inst)
	elif typeof(col_mode) == TYPE_VECTOR3 and col_mode != Vector3.ZERO:
		var col_size := col_mode as Vector3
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

func _apply_wind_to_leaves(node: Node) -> void:
	if node is MeshInstance3D and node.mesh:
		for si in range(node.mesh.get_surface_count()):
			var m: Material = node.mesh.surface_get_material(si)
			if m is StandardMaterial3D and m.albedo_texture:
				var mn: String = m.resource_name.to_lower()
				if mn.contains("leaf") or mn.contains("frond") or mn.contains("canopy") or mn.contains("palm") or mn.contains("shrub"):
					var sm := ShaderMaterial.new()
					sm.shader = load("res://shaders/foliage_wind.gdshader") as Shader
					sm.set_shader_parameter("albedo_tex", m.albedo_texture)
					sm.set_shader_parameter("tint", m.albedo_color)
					node.set_surface_override_material(si, sm)
	for c in node.get_children():
		_apply_wind_to_leaves(c)

func _set_vis_range(n: Node, end_d: float) -> void:
	if n is GeometryInstance3D:
		n.visibility_range_end = end_d
	for c in n.get_children():
		_set_vis_range(c, end_d)

func _place_architecture_and_sacred_precinct() -> void:
	var houses := [
		["res://assets/models/chola_house_b.glb", Vector3(-13.8, 0.0, 17.5), 84.0, 1.0, Vector3(6.4, 4.4, 6.2)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(-12.6, 0.0, 4.5), 93.0, 1.0, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_c.glb", Vector3(-14.6, 0.0, -9.8), 88.0, 0.96, Vector3(10.0, 6.0, 8.6)],
		["res://assets/models/chola_house_b.glb", Vector3(-13.6, 0.0, -28.0), 96.0, 1.04, Vector3(6.4, 4.4, 6.2)],
		["res://assets/models/chola_house_c.glb", Vector3(14.4, 0.0, 19.5), -86.0, 0.98, Vector3(10.0, 6.0, 8.6)],
		["res://assets/models/chola_house_b.glb", Vector3(13.0, 0.0, 7.2), -94.0, 1.02, Vector3(6.4, 4.4, 6.2)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(13.6, 0.0, -5.8), -89.0, 1.0, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_thinnai.glb", Vector3(14.4, 0.0, -20.5), -95.0, 0.96, Vector3(8.5, 5.2, 7.6)],
		["res://assets/models/chola_house_b.glb", Vector3(13.8, 0.0, -33.2), -84.0, 1.05, Vector3(6.4, 4.4, 6.2)],
	]
	for h in houses:
		var pos: Vector3 = h[1]
		pos.y = _terrain_height(pos.x, pos.z)
		# Exact trimesh collision ensures veranda steps work cleanly without invisible wall overhang!
		_place_glb(str(h[0]), pos, float(h[2]), float(h[3]), "trimesh")

	# Compound prakara walls flanking the modest Rajarajan Tiruvasal entrance gateway (clear of river bank!)
	for wx: float in [-12.2, -18.6, 12.2, 18.6, 25.0]:
		_place_glb("res://assets/models/stone_wall.glb", Vector3(wx, 0.0, -46.0), 0.0, 1.0, "trimesh")

	# Granite Padithurai bathing ghat descending smoothly into Kaveri canal (exact walkable steps!)
	_place_glb("res://assets/models/ghat_steps.glb", Vector3(_canal_center_x(2.0) + 12.6, -0.06, 2.0), -90.0, 1.25, "trimesh")

	# Exact trimesh collision for Gopuram piers, Prakara colonnades, stairs, plinths, and Nandi Mandapam!
	_place_glb("res://assets/models/gopuram_rajarajan.glb", Vector3(0.0, 0.0, -46.0), 0.0, 0.85, "trimesh")
	_place_glb("res://assets/models/brihadeeswarar_temple.glb", Vector3(0.0, 0.0, -110.0), 180.0, 1.05, "trimesh", 420.0)

	# Warm sanctuary vestibule amber lamp light inside Mahamandapa doorway
	var sl := OmniLight3D.new()
	sl.position = Vector3(0.0, 6.2, -84.0)
	sl.light_color = Color(1.0, 0.68, 0.28)
	sl.light_energy = 4.2
	sl.omni_range = 14.0
	add_child(sl)
	_lamp_lights.append(sl)

func _place_market_and_street_props() -> void:
	_place_glb("res://assets/models/market_stall.glb", Vector3(8.6, _terrain_height(8.6, -1.5), -1.5), -92.0, 1.0, Vector3(3.6, 2.6, 1.4))
	_place_glb("res://assets/models/market_stall.glb", Vector3(8.9, _terrain_height(8.9, -14.2), -14.2), -82.0, 1.0, Vector3(3.6, 2.6, 1.4))
	_place_glb("res://assets/models/weighing_scale.glb", Vector3(7.1, _terrain_height(7.1, -0.8), -0.8), -18.0, 1.0)
	_place_glb("res://assets/models/cloth_bundles.glb", Vector3(7.0, _terrain_height(7.0, -3.1), -3.1), 24.0, 1.0)
	_place_glb("res://assets/models/cloth_bundles.glb", Vector3(7.5, _terrain_height(7.5, -15.4), -15.4), -38.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(6.6, _terrain_height(6.6, 0.2), 0.2), 14.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(7.2, _terrain_height(7.2, -12.6), -12.6), -28.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(-7.0, _terrain_height(-7.0, 1.8), 1.8), 64.0, 0.96)
	_place_glb("res://assets/models/wood_bench.glb", Vector3(-6.8, _terrain_height(-6.8, 12.6), 12.6), 88.0, 1.0)
	_place_glb("res://assets/models/wood_bench.glb", Vector3(7.1, _terrain_height(7.1, 11.4), 11.4), -90.0, 1.0)
	var pcart := CharacterBody3D.new()
	pcart.name = "ParkedBullockCart"
	pcart.position = Vector3(-5.8, _terrain_height(-5.8, -11.5), -11.5)
	pcart.rotation_degrees = Vector3(0.0, 6.0, 0.0)
	pcart.set_script(load("res://world/ParkedCart.gd"))
	add_child(pcart)
	var pcart_trig := Node3D.new()
	pcart_trig.name = "ParkedCart_Interact"
	# Trigger sits behind/beside handle OUTSIDE wheel & bed colliders (Z=-1.86)
	pcart_trig.position = Vector3(0.0, 0.9, -1.65)
	pcart_trig.add_to_group("interactable")
	pcart_trig.set_meta("prompt_text", "மாட்டு வண்டி — தள்ள / Push or Guide Cart")
	pcart_trig.set_script(preload("res://scripts/InteractTrigger.gd"))
	pcart_trig.on_interact_cb = func():
		if is_instance_valid(_player) and _player.has_method("enter_push_cart"):
			_player.enter_push_cart(pcart)
	pcart.add_child(pcart_trig)
	_place_glb("res://assets/models/village_well.glb", Vector3(-9.0, _terrain_height(-9.0, 21.8), 21.8), 18.0, 1.0, Vector3(2.8, 2.6, 2.8))
	_place_glb("res://assets/models/grain_storage.glb", Vector3(-9.8, _terrain_height(-9.8, -22.5), -22.5), 25.0, 1.0, Vector3(2.5, 3.6, 2.5))
	# Scanned CC0 Photo-Scanned Street Ceramics, Copper/Brass Pots, Wooden Tables & Barrels
	_place_glb("res://assets/cc0_models/ceramic_pot/ceramic_pot.gltf", Vector3(6.8, _terrain_height(6.8, 13.4), 13.4), 15.0, 1.25)
	_place_glb("res://assets/cc0_models/brass_pot_01/brass_pot_01.gltf", Vector3(-7.4, _terrain_height(-7.4, 6.2), 6.2), 110.0, 1.20)
	_place_glb("res://assets/cc0_models/antique_ceramic_vase_01/antique_ceramic_vase_01.gltf", Vector3(7.4, _terrain_height(7.4, -18.5), -18.5), 42.0, 1.35)
	_place_glb("res://assets/cc0_models/planter_pot_clay/planter_pot_clay.gltf", Vector3(-8.4, _terrain_height(-8.4, 15.0), 15.0), 30.0, 1.40)
	_place_glb("res://assets/cc0_models/WoodenTable_01/WoodenTable_01.gltf", Vector3(8.5, _terrain_height(8.5, 9.2), 9.2), -88.0, 1.0, Vector3(1.8, 0.58, 0.68))
	_place_glb("res://assets/cc0_models/Barrel_01/Barrel_01.gltf", Vector3(9.4, _terrain_height(9.4, -17.5), -17.5), 22.0, 1.0, Vector3(0.6, 0.88, 0.6))
	_place_glb("res://assets/cc0_models/Barrel_01/Barrel_01.gltf", Vector3(-9.5, _terrain_height(-9.5, -13.0), -13.0), -40.0, 0.95, Vector3(0.6, 0.88, 0.6))
	# Grounded village agricultural & household clusters (agricultural containers, baskets, pots, roadside stepping stones)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(6.8, _terrain_height(6.8, 10.6), 10.6), 28.0, 1.0)
	_place_glb("res://assets/models/produce_baskets.glb", Vector3(-7.4, _terrain_height(-7.4, -22.2), -22.2), -45.0, 1.05)
	_place_glb("res://assets/models/cloth_bundles.glb", Vector3(11.0, _terrain_height(11.0, -5.8), -5.8), 90.0, 0.92)
	_place_glb("res://assets/cc0_models/ceramic_pot/ceramic_pot.gltf", Vector3(-10.2, _terrain_height(-10.2, 20.4), 20.4), 75.0, 1.2)
	_place_glb("res://assets/cc0_models/brass_pot_01/brass_pot_01.gltf", Vector3(10.6, _terrain_height(10.6, 7.6), 7.6), -30.0, 1.15)
	_place_glb("res://assets/models/wood_bench.glb", Vector3(-9.8, _terrain_height(-9.8, -8.8), -8.8), 86.0, 1.0)

	var mcart := AnimatableBody3D.new()
	mcart.name = "MovingBullockCart"
	mcart.set_script(load("res://world/MovingCart.gd"))
	add_child(mcart)
	if is_instance_valid(AudioManager):
		mcart._creak_audio = AudioManager.create_3d_emitter(mcart, "res://audio/ambience/cart_creak.ogg", 22.0, -4.5, "Ambience")
	var mcart_trig := Node3D.new()
	mcart_trig.name = "MovingCart_Interact"
	mcart_trig.position = Vector3(-1.35, 0.9, -0.35)
	mcart_trig.add_to_group("interactable")
	mcart_trig.set_meta("prompt_text", "சரக்கு வண்டி — பார்வையிடு / Inspect Grain Cart")
	mcart_trig.set_script(preload("res://scripts/InteractTrigger.gd"))
	mcart_trig.on_interact_cb = func():
		mcart.pause_for_inspection(5.0)
		SubtitleManager.show_line("canal_fact")
	mcart.add_child(mcart_trig)

func _place_roadside_stones() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 4096
	for z in range(-40, 34, 6):
		for sx: float in [-1.0, 1.0]:
			var rz: float = float(z) + rng.randf_range(-1.8, 1.8)
			var rx: float = _road_center_x(rz) + sx * rng.randf_range(4.6, 5.6)
			var y: float = _terrain_height(rx, rz) - 0.10
			_place_glb("res://assets/cc0_models/boulder_01/boulder_01.gltf", Vector3(rx, y, rz), rng.randf_range(0, 360), rng.randf_range(0.22, 0.42))

func _make_living_npc(node_name: String, model_path: String, pos: Vector3, yaw_deg: float, waypoints: Array[Vector3], walk_spd: float = 1.35, wait_t: float = 3.2, role: String = "villager", carry_prop: String = "", sched_m: Array[Vector3] = [], sched_d: Array[Vector3] = [], sched_e: Array[Vector3] = []) -> CharacterBody3D:
	var npc := CharacterBody3D.new()
	npc.name = node_name
	npc.set_script(load("res://world/LivingNPC.gd"))
	npc.model_path = model_path
	npc.npc_name = node_name
	npc.npc_role = role
	npc.carry_prop_path = carry_prop
	npc.waypoints = waypoints
	npc.schedule_morning = sched_m
	npc.schedule_day = sched_d
	npc.schedule_evening = sched_e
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

func _make_interact_trigger(node_name: String, pos: Vector3, prompt: String, callback: Callable, model_path: String = "", yaw_deg: float = 0.0, col_box: Vector3 = Vector3.ZERO) -> Node3D:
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
	if col_box != Vector3.ZERO:
		var sb := StaticBody3D.new()
		sb.collision_layer = 1
		sb.position = Vector3(0.0, col_box.y * 0.5, 0.0)
		sb.rotation_degrees = Vector3(0.0, yaw_deg, 0.0)
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = col_box
		cs.shape = bs
		sb.add_child(cs)
		n.add_child(sb)
	add_child(n)
	return n

func _place_interactables_and_living_npcs() -> void:
	_captain = _make_living_npc("NPC_Veerapandi", "res://assets/models/chola_guard.glb", Vector3(-2.6, 0.02, 16.5), 142.0, [])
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

	var farmer_pts: Array[Vector3] = [Vector3(6.4, 0.02, 10.6), Vector3(6.2, 0.02, 7.6)]
	var farmer_ev: Array[Vector3] = [Vector3(10.8, 0.02, 7.2), Vector3(6.4, 0.02, 10.6)]
	var farmer := _make_living_npc("NPC_Farmer", "res://assets/models/npc_farmer.glb", farmer_pts[0], -110.0, farmer_pts, 1.05, 6.0, "farmer", "", farmer_pts, farmer_pts, farmer_ev)
	_attach_interact(farmer, "ஊர் உழவர் — பேச / Talk with Village Farmer", func():
		if is_instance_valid(_cinematic) and is_instance_valid(_player) and DisplayServer.get_name() != "headless":
			_cinematic.play_npc_dialogue(_player, farmer, [
				{"line": "villager_concern", "speaker": "captain"},
				{"line": "rajaraja_farmer_reply", "speaker": "player"},
				{"line": "farmer_daily_2", "speaker": "captain"},
			], "village_exploration", func():
				if GameState.mission_stage <= 1:
					GameState.advance_mission(2)
			)
		else:
			SubtitleManager.show_line("villager_concern")
			if GameState.mission_stage <= 1:
				GameState.advance_mission(2)
	)

	var merch_pts: Array[Vector3] = [Vector3(7.4, 0.02, -1.6), Vector3(7.5, 0.02, -3.2)]
	var merch_ev: Array[Vector3] = [Vector3(10.8, 0.02, -5.8), Vector3(7.4, 0.02, -1.6)]
	_make_living_npc("NPC_Merchant", "res://assets/models/npc_merchant.glb", merch_pts[0], -92.0, merch_pts, 1.15, 7.5, "merchant", "", merch_pts, merch_pts, merch_ev)
	var merch2_pts: Array[Vector3] = [Vector3(7.7, 0.02, -14.2), Vector3(7.8, 0.02, -16.0)]
	_make_living_npc("NPC_Merchant2", "res://assets/models/npc_merchant.glb", merch2_pts[0], -86.0, merch2_pts, 1.10, 7.0, "merchant")

	var wc_pts: Array[Vector3] = [Vector3(_canal_center_x(2.0) + 14.0, 0.04, 2.0), Vector3(-11.0, 0.02, 16.0), Vector3(-7.4, 0.02, 21.8)]
	_make_living_npc("NPC_WaterCarrier", "res://assets/models/npc_water_carrier.glb", wc_pts[1], 165.0, wc_pts, 1.15, 4.0, "water_carrier")

	# Basket carrier walking between grain storage and stalls; worker hauling clay jar near cart/yard
	var bc_pts: Array[Vector3] = [Vector3(-7.4, 0.02, -21.0), Vector3(-5.0, 0.02, -14.5), Vector3(6.8, 0.02, -13.6)]
	_make_living_npc("NPC_BasketCarrier", "res://assets/models/npc_villager_a.glb", bc_pts[0], 120.0, bc_pts, 1.20, 4.2, "basket_carrier", "res://assets/models/carry_basket.glb")
	var wk_pts: Array[Vector3] = [Vector3(-5.2, 0.02, -6.2), Vector3(-5.0, 0.02, -1.6), Vector3(-6.8, 0.02, 1.8)]
	_make_living_npc("NPC_Worker", "res://assets/models/npc_farmer.glb", wk_pts[0], 25.0, wk_pts, 1.15, 4.8, "worker", "res://assets/models/carry_basket.glb")

	# Patrolling Chola guards & small village conversation pair
	var g1_pts: Array[Vector3] = [Vector3(-4.2, 0.02, 18.0), Vector3(-4.2, 0.02, -8.0), Vector3(-4.2, 0.02, -32.0)]
	_make_living_npc("NPC_Guard1", "res://assets/models/chola_guard.glb", g1_pts[1], 0.0, g1_pts, 1.25, 4.5, "guard")
	var g2_pts: Array[Vector3] = [Vector3(4.2, 0.02, -12.0), Vector3(4.2, 0.02, -38.5)]
	_make_living_npc("NPC_Guard2", "res://assets/models/chola_guard.glb", g2_pts[1], 180.0, g2_pts, 1.20, 5.5, "guard")

	var vil_pts: Array[Vector3] = [Vector3(-6.2, 0.02, 11.5), Vector3(-5.6, 0.02, 7.6), Vector3(-5.4, 0.02, -10.5)]
	_make_living_npc("NPC_Villager", "res://assets/models/npc_villager_a.glb", vil_pts[0], 95.0, vil_pts, 1.30, 5.0, "villager")
	_make_living_npc("NPC_VillagerB", "res://assets/models/npc_villager_a.glb", Vector3(-6.2, 0.02, 12.9), 175.0, [], 1.0, 6.0, "merchant")

	var elder := _make_living_npc("NPC_ElderKandan", "res://assets/models/npc_character.glb", Vector3(3.8, 0.02, -37.5), -18.0, [], 1.0, 4.0, "elder")
	_attach_interact(elder, "பெரியவர் கந்தன் — பேச / Elder Kandan", func():
		if is_instance_valid(_cinematic) and is_instance_valid(_player) and DisplayServer.get_name() != "headless":
			_cinematic.play_npc_dialogue(_player, elder, [{"line": "elder_complete", "speaker": "captain"}], "mission_complete", func():
				if GameState.mission_stage >= 5:
					GameState.advance_mission(6)
			)
		else:
			SubtitleManager.show_line("elder_complete")
			if GameState.mission_stage >= 5:
				GameState.advance_mission(6)
	)

	_make_interact_trigger("KaveriBankAnchor", Vector3(_canal_center_x(2.0) + 13.6, 0.12, 2.0), "காவிரி வாய்க்கால் / Kaveri Canal Bank [B]", func():
		SubtitleManager.show_line("canal_fact")
		if GameState.mission_stage <= 2:
			GameState.advance_mission(3)
	)

	_make_interact_trigger("InscriptionStele", Vector3(-5.6, _terrain_height(-5.6, -16.0), -16.0), "கல்வெட்டு [A] / Read Inscription Stele", func():
		SubtitleManager.show_line("stele_fact")
		if GameState.mission_stage <= 3:
			GameState.advance_mission(4)
	, "res://assets/models/chola_inscription_stele.glb", 35.0, Vector3(1.5, 2.6, 1.1))

	var post := Node3D.new()
	post.name = "TrainingPost"
	post.position = Vector3(5.6, _terrain_height(5.6, 4.0), 4.0)
	post.set_script(load("res://combat/TrainingPost.gd"))
	add_child(post)

func _place_varied_foliage_and_grass() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 2026
	var palm_paths := ["res://assets/models/coconut_palm.glb", "res://assets/models/coconut_palm_b.glb"]
	var tree_paths := [
		"res://assets/cc0_models/island_tree_01/island_tree_01.gltf",
		"res://assets/cc0_models/island_tree_02/island_tree_02.gltf",
	]

	for z in range(-92, 42, 12):
		var pz := float(z) + rng.randf_range(-2.2, 2.2)
		var px := _canal_center_x(pz) + 14.8 + rng.randf_range(-0.6, 1.8)
		_place_glb(palm_paths[absi(z) % 2], Vector3(px, _terrain_height(px, pz) - 0.12, pz), rng.randf_range(0, 360), rng.randf_range(0.88, 1.24), Vector3(0.5, 6.0, 0.5), 320.0, true)
		var rx := _canal_center_x(pz) - 15.2 + rng.randf_range(-1.8, 1.0)
		_place_glb(palm_paths[(absi(z) + 1) % 2], Vector3(rx, _terrain_height(rx, pz) - 0.12, pz), rng.randf_range(0, 360), rng.randf_range(0.85, 1.28), Vector3(0.5, 6.0, 0.5), 320.0, true)

	# Outer horizon photo-scanned coastal/island broadleaf & palm grove framing distant skyline cleanly!
	for i in range(28):
		var ang := float(i) / 28.0 * TAU
		var d := rng.randf_range(44.0, 128.0)
		var x := cos(ang) * d
		var z := sin(ang) * d - 45.0
		if absf(x) < 22.0 and z > -138.0 and z < 38.0:
			continue
		if absf(x - _canal_center_x(z)) < 14.0:
			continue
		var is_palm := (i % 2 == 0)
		var path: String = palm_paths[i % 2] if is_palm else tree_paths[i % 2]
		var sc: float = rng.randf_range(0.95, 1.35) if is_palm else rng.randf_range(1.25, 1.85)
		_place_glb(path, Vector3(x, _terrain_height(x, z) - 0.15, z), rng.randf_range(0, 360), sc, Vector3.ZERO, 240.0, true)

	# Dense shoreline rocks, boulders, ferns & reed beds softening the Kaveri river bank naturally
	for i in range(36):
		var rz := rng.randf_range(-88.0, 42.0)
		var side := 1.0 if i % 2 == 0 else -1.0
		var rx := _canal_center_x(rz) + side * rng.randf_range(10.2, 14.6)
		if i % 4 == 0:
			_place_glb("res://assets/cc0_models/coast_land_rocks_02/coast_land_rocks_02.gltf", Vector3(rx, _terrain_height(rx, rz) - 0.25, rz), rng.randf_range(0, 360), rng.randf_range(0.35, 0.55))
		elif i % 2 == 0:
			_place_glb("res://assets/cc0_models/boulder_01/boulder_01.gltf", Vector3(rx, _terrain_height(rx, rz) - 0.16, rz), rng.randf_range(0, 360), rng.randf_range(0.45, 0.85))
		else:
			_place_glb("res://assets/cc0_models/fern_02/fern_02.gltf", Vector3(rx, _terrain_height(rx, rz) - 0.04, rz), rng.randf_range(0, 360), rng.randf_range(0.95, 1.45))

	var shrub_spots := [
		Vector3(-10.5, 0, 14.5), Vector3(11.0, 0, 15.5), Vector3(-11.2, 0, -4.5),
		Vector3(11.5, 0, -16.5), Vector3(-9.8, 0, -42.5), Vector3(9.8, 0, -42.5),
		Vector3(-16.0, 0, -43.5), Vector3(16.0, 0, -43.5),
	]
	for s in shrub_spots:
		_place_glb("res://assets/cc0_models/shrub_03/shrub_03.gltf", Vector3(s.x, _terrain_height(s.x, s.z), s.z), rng.randf_range(0, 360), rng.randf_range(2.6, 3.6))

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
	# Lush multi-blade green grass_tuft.glb + photo-scanned fern_02.gltf MultiMesh (fast 70-110 FPS!)
	var specs := [
		["GrassMultiMesh", "res://assets/models/grass_tuft.glb", 2600 if not OS.has_feature("android") else 420, 0.85, 1.55],
		["FernMultiMesh", "res://assets/cc0_models/fern_02/fern_02.gltf", 240 if not OS.has_feature("android") else 60, 0.70, 1.25],
	]
	for sp in specs:
		var gm := _extract_mesh(str(sp[1]))
		if gm == null:
			continue
		var count: int = int(sp[2])
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = gm
		mm.instance_count = count

		var placed := 0
		var tries := 0
		while placed < count and tries < count * 5:
			tries += 1
			var x := rng.randf_range(-68.0, 68.0)
			var z := rng.randf_range(-88.0, 44.0)
			if absf(x - _road_center_x(z)) < 5.3:
				continue
			if absf(x - _canal_center_x(z)) < 11.2:
				continue
			if absf(x) < 24.0 and z < -42.0:
				continue
			var y := _terrain_height(x, z)
			var b := Basis().rotated(Vector3.UP, rng.randf_range(0, TAU)).scaled(Vector3.ONE * rng.randf_range(float(sp[3]), float(sp[4])))
			mm.set_instance_transform(placed, Transform3D(b, Vector3(x, y - 0.03, z)))
			placed += 1
		mm.visible_instance_count = placed

		var mmi := MultiMeshInstance3D.new()
		mmi.name = str(sp[0])
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.visibility_range_end = 78.0 if not OS.has_feature("android") else 42.0
		if str(sp[0]) == "GrassMultiMesh":
			var gm_mat := StandardMaterial3D.new()
			gm_mat.vertex_color_use_as_albedo = true
			gm_mat.roughness = 0.76
			gm_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			mmi.material_override = gm_mat
		add_child(mmi)

func _place_lamps_and_atmosphere() -> void:
	var flame_mesh := SphereMesh.new()
	flame_mesh.radius = 0.065; flame_mesh.height = 0.19
	var flame_mat := StandardMaterial3D.new()
	flame_mat.albedo_color = Color(1.0, 0.82, 0.32)
	flame_mat.emission_enabled = true
	flame_mat.emission = Color(1.0, 0.65, 0.18)
	flame_mat.emission_energy_multiplier = 4.0

	for z in [14.0, -3.5, -22.0, -39.5]:
		for sx: float in [-5.4, 5.4]:
			var lmp := _place_glb("res://assets/models/oil_lamp_vilakku.glb", Vector3(sx, _terrain_height(sx, z), z))
			if lmp:
				var ol := OmniLight3D.new()
				ol.position = Vector3(0.0, 1.85, 0.0)
				ol.light_color = Color(1.0, 0.72, 0.32)
				ol.light_energy = 1.8
				ol.omni_range = 10.5
				lmp.add_child(ol)
				_lamp_lights.append(ol)
				var fm := MeshInstance3D.new()
				fm.mesh = flame_mesh; fm.material_override = flame_mat
				fm.position = Vector3(0.0, 1.72, 0.0)
				lmp.add_child(fm)
				_lamp_flames.append(fm)

	# Subtle floating warm sunlit dust motes along village street
	var dust := CPUParticles3D.new()
	dust.name = "VillageDustMotes"
	dust.position = Vector3(0.0, 2.2, 0.0)
	dust.amount = 42 if not OS.has_feature("android") else 12
	dust.lifetime = 5.5
	dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents = Vector3(14.0, 2.2, 32.0)
	dust.gravity = Vector3(0.08, 0.02, 0.04)
	dust.initial_velocity_min = 0.05; dust.initial_velocity_max = 0.18
	dust.scale_amount_min = 0.03; dust.scale_amount_max = 0.06
	var pm := SphereMesh.new(); pm.radius = 0.4; pm.height = 0.8
	var pmat := StandardMaterial3D.new()
	pmat.albedo_color = Color(1.0, 0.92, 0.72, 0.42)
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pm.material = pmat; dust.mesh = pm
	add_child(dust)

	# Gentle temple courtyard incense/smoke wisp near Rajarajan Tiruvasal
	var smoke := CPUParticles3D.new()
	smoke.name = "CourtyardSmoke"
	smoke.position = Vector3(-5.2, 1.85, -39.5)
	smoke.amount = 18
	smoke.lifetime = 3.8
	smoke.gravity = Vector3(0.18, 0.45, 0.05)
	smoke.initial_velocity_min = 0.1; smoke.initial_velocity_max = 0.25
	smoke.scale_amount_min = 0.22; smoke.scale_amount_max = 0.65
	var sm := SphereMesh.new(); sm.radius = 0.35; sm.height = 0.7
	var smat := StandardMaterial3D.new()
	smat.albedo_color = Color(0.84, 0.80, 0.74, 0.16)
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.material = smat; smoke.mesh = sm
	add_child(smoke)

func _process(delta: float) -> void:
	_flame_t += delta
	for i in range(_lamp_flames.size()):
		var fl := _lamp_flames[i]
		if is_instance_valid(fl):
			var sc := 0.88 + 0.22 * sin(_flame_t * 9.5 + float(i) * 1.7)
			fl.scale = Vector3(sc, 0.92 + 0.25 * cos(_flame_t * 13.0 + float(i)), sc)

func _spawn_player() -> void:
	_player = CharacterBody3D.new()
	_player.name = "RajarajaPlayer"
	_player.set_script(load("res://characters/RajarajaPlayer.gd"))
	_player.position = Vector3(0.0, _terrain_height(0.0, 22.0) + 0.12, 22.0)
	add_child(_player)
