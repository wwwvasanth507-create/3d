extends CharacterBody3D
## Rajaraja Chola I (Arulmozhi Varman) V3 third-person controller:
## - 3 swappable historical appearance variants (F2) with 21 animations (incl. Speak & Listen!)
## - Real-time audio-amplitude Jaw-bone lip-sync during spoken dialogue
## - Surface-aware footsteps (dirt / stone / wood) + sword draw/swing/shield block/cloth foley
## - Smooth damped camera, sprint FOV boost, cinematic lock/unlock API

@export var walk_speed: float = 4.4
@export var sprint_speed: float = 7.9
@export var jump_velocity: float = 6.8
@export var mouse_sensitivity: float = 0.0026

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)
var cinematic_locked: bool = false
var nearby_interactable: Node = null

var _cam_yaw: float = 0.0
var _cam_pitch: float = -0.16
var _smooth_yaw: float = 0.0
var _smooth_pitch: float = -0.16
var _spring_arm: SpringArm3D = null
var _camera: Camera3D = null
var _pivot: Node3D = null
var _model_root: Node3D = null
var _anim_player: AnimationPlayer = null
var _skel: Skeleton3D = null
var _jaw_idx: int = -1
var _dialogue_role: String = "none" # "none", "speak", "listen"
var _current_anim: String = ""
var _action_timer: float = 0.0
var _footstep_timer: float = 0.0
var _combo_step: int = 0
var _mouse_captured: bool = false
var _camera_mode: int = 0
var _push_cart: Node3D = null
var _sword_ready_timer: float = 0.0
var _sword_drawn: bool = false

func is_pushing_cart() -> bool:
	return is_instance_valid(_push_cart)

func enter_push_cart(cart: Node3D) -> void:
	if not is_instance_valid(cart) or cinematic_locked:
		return
	if _push_cart == cart:
		exit_push_cart()
		return
	_push_cart = cart
	if _push_cart.has_method("start_push"):
		_push_cart.call("start_push", self)
	if _push_cart.has_method("get_push_slot_world"):
		global_position = _push_cart.call("get_push_slot_world")
	var fwd := _push_cart.global_transform.basis.z
	if is_instance_valid(_model_root) and Vector2(fwd.x, fwd.z).length() > 0.05:
		_model_root.rotation.y = atan2(fwd.x, fwd.z)
	_play("PushCart" if _has_anim("PushCart") else "Interact", 0.16, true)
	AudioManager.play_cloth_rustle()
	GameState.toast_requested.emit("வண்டியைத் தள்ள W/S அழுத்தவும் — [E] விடவும் / W/S to push cart, [E] to release")

func exit_push_cart() -> void:
	if is_instance_valid(_push_cart) and _push_cart.has_method("stop_push"):
		_push_cart.call("stop_push")
	_push_cart = null
	_play("Idle", 0.2)

func _has_anim(anim_name: String) -> bool:
	if not is_instance_valid(_anim_player):
		return false
	for n in _anim_player.get_animation_list():
		if n.to_lower() == anim_name.to_lower():
			return true
	return false

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 0.35
	GameState.player_node = self
	GameState.appearance_changed.connect(swap_appearance)
	_build()

func _build() -> void:
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.78
	cs.shape = cap
	cs.position = Vector3(0.0, 0.89, 0.0)
	add_child(cs)

	swap_appearance(GameState.appearance_variant, PI)

	_pivot = Node3D.new()
	_pivot.name = "CameraPivot"
	_pivot.position = Vector3(0.0, 1.56, 0.0)
	add_child(_pivot)

	_spring_arm = SpringArm3D.new()
	_spring_arm.spring_length = 4.0
	_spring_arm.margin = 0.25
	_spring_arm.collision_mask = 1
	_pivot.add_child(_spring_arm)

	_camera = Camera3D.new()
	_camera.name = "MainCamera"
	_camera.fov = 56.0
	_camera.near = 0.08
	_camera.far = 520.0
	_camera.current = true
	_spring_arm.add_child(_camera)

func swap_appearance(variant_idx: int, forced_yaw: float = NAN) -> void:
	var keep_yaw := forced_yaw if not is_nan(forced_yaw) else (_model_root.rotation.y if is_instance_valid(_model_root) else PI)
	if is_instance_valid(_model_root):
		_model_root.queue_free()
		_model_root = null
		_anim_player = null
		_skel = null
		_jaw_idx = -1
		_current_anim = ""
	var mp: String = GameState.APPEARANCE_MODELS[clampi(variant_idx, 0, GameState.APPEARANCE_MODELS.size() - 1)]
	var use_lod1: bool = (QualityManager.current_preset == "LOW" or OS.has_feature("android"))
	var lod_p := mp.replace(".glb", "_lod1.glb")
	if use_lod1 and ResourceLoader.exists(lod_p):
		mp = lod_p
	if not ResourceLoader.exists(mp):
		return
	var packed := load(mp) as PackedScene
	if packed == null:
		return
	_model_root = packed.instantiate() as Node3D
	_model_root.name = "RajarajaModel"
	_model_root.rotation.y = keep_yaw
	add_child(_model_root)
	_anim_player = _find_node(_model_root, "AnimationPlayer") as AnimationPlayer
	_skel = _find_node(_model_root, "Skeleton3D") as Skeleton3D
	_jaw_idx = _skel.find_bone("Jaw") if _skel else -1
	_enhance_character_materials(_model_root)
	if _anim_player:
		for n in _anim_player.get_animation_list():
			var lo := n.to_lower()
			if lo == "idle" or lo == "walk" or lo == "run" or lo == "block" or lo == "speak" or lo == "listen" or lo == "pushcart" or lo == "swordidle":
				_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
		_play("Idle", 0.0, true)

func _enhance_character_materials(node: Node) -> void:
	var mi := node as MeshInstance3D
	if mi and mi.mesh:
		for si in range(mi.mesh.get_surface_count()):
			var mat: Material = mi.mesh.surface_get_material(si)
			if mat is StandardMaterial3D:
				var smat := mat as StandardMaterial3D
				var mn: String = smat.resource_name.to_lower()
				if mn.contains("skinv5"):
					smat.subsurf_scatter_enabled = true
					smat.subsurf_scatter_strength = 0.36
					smat.subsurf_scatter_skin_mode = true
					smat.roughness = 0.68
					smat.metallic_specular = 0.32
				elif mn.contains("eye") or mi.name.to_lower().contains("high-poly"):
					smat.clearcoat_enabled = true
					smat.clearcoat = 0.90
					smat.clearcoat_roughness = 0.04
				elif mn.contains("silkv5") or mn.contains("veshtiv5"):
					smat.rim_enabled = true
					smat.rim = 0.28
					smat.rim_tint = 0.65
	for c in node.get_children():
		_enhance_character_materials(c)

func _find_node(node: Node, type_name: String) -> Node:
	if node.get_class() == type_name:
		return node
	for c in node.get_children():
		var r := _find_node(c, type_name)
		if r:
			return r
	return null

func set_cinematic_lock(locked: bool) -> void:
	cinematic_locked = locked
	if locked:
		velocity.x = 0.0
		velocity.z = 0.0
		nearby_interactable = null
		_play("Idle", 0.2)
	else:
		_dialogue_role = "none"
		_reset_jaw()
		activate_camera()

func set_dialogue_role(role: String) -> void:
	_dialogue_role = role
	if role == "speak":
		_play("Speak", 0.18, true)
	elif role == "listen":
		_reset_jaw()
		_play("Listen", 0.18, true)
	else:
		_reset_jaw()
		_play("Idle", 0.2)

func _reset_jaw() -> void:
	if _skel and _jaw_idx >= 0:
		_skel.set_bone_pose_rotation(_jaw_idx, Quaternion.IDENTITY)

func activate_camera() -> void:
	if is_instance_valid(_camera):
		_camera.current = true

func get_camera() -> Camera3D:
	return _camera

func face_point(world_pos: Vector3) -> void:
	if not is_instance_valid(_model_root):
		return
	var d := world_pos - global_position
	if Vector2(d.x, d.z).length() > 0.05:
		_model_root.rotation.y = atan2(d.x, d.z)

func get_model_yaw() -> float:
	return _model_root.rotation.y if is_instance_valid(_model_root) else PI

func play_gesture(anim_name: String, blend: float = 0.2) -> void:
	_play(anim_name, blend, true)

func _play(target: String, blend: float = 0.18, force: bool = false) -> void:
	if not is_instance_valid(_anim_player):
		return
	for n in _anim_player.get_animation_list():
		if n.to_lower() == target.to_lower():
			if force or _current_anim != n:
				_current_anim = n
				_anim_player.play(n, blend)
			return
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(target.to_lower()):
			if force or _current_anim != n:
				_current_anim = n
				_anim_player.play(n, blend)
			return

func get_animation_names() -> PackedStringArray:
	return _anim_player.get_animation_list() if is_instance_valid(_anim_player) else PackedStringArray()

func capture_mouse(c: bool) -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("android"):
		return
	_mouse_captured = c
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if c else Input.MOUSE_MODE_VISIBLE

func _detect_surface() -> String:
	var p := global_position
	# Temple precinct / granite Padithurai steps -> stone
	if p.z < -42.0 or p.x < -17.0:
		return "stone"
	# House raised thinnai verandas / market planks -> wood
	if absf(p.x) > 9.8 and absf(p.x) < 14.5:
		return "wood"
	# Roadside grassy village verges -> grass
	if absf(p.x) > 5.4:
		return "grass"
	return "dirt"

func _unhandled_input(event: InputEvent) -> void:
	if get_tree().paused:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_L:
			QualityManager.cycle_time_preset()
			AudioManager.play_ui_click()
			return
		elif event.physical_keycode == KEY_F2:
			GameState.cycle_appearance()
			AudioManager.play_sword_draw()
			return
	if cinematic_locked:
		return
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			if not _mouse_captured and not OS.has_feature("android"):
				capture_mouse(true)
			else:
				perform_sword_slash()
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			perform_block_or_parry()
	if event is InputEventMouseMotion and _mouse_captured:
		_cam_yaw -= event.relative.x * mouse_sensitivity
		_cam_pitch = clampf(_cam_pitch - event.relative.y * mouse_sensitivity, -0.88, 0.42)
	if event.is_action_pressed("attack"):
		perform_sword_slash()
	if event.is_action_pressed("interact"):
		_try_interact()
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_C:
			_camera_mode = (_camera_mode + 1) % 3
			AudioManager.play_ui_click()
		elif event.physical_keycode == KEY_Q:
			perform_dodge()
		elif event.physical_keycode == KEY_K:
			perform_block_or_parry()
		elif event.physical_keycode == KEY_R:
			toggle_sword_stance()

func toggle_sword_stance() -> void:
	if is_pushing_cart() or cinematic_locked or _action_timer > 0.0:
		return
	_sword_drawn = not _sword_drawn
	_action_timer = 0.44
	if _sword_drawn:
		_sword_ready_timer = 4.5
		_play("SwordDraw", 0.12, true)
		AudioManager.play_sword_draw()
	else:
		_sword_ready_timer = 0.0
		_play("SwordSheath", 0.12, true)
		AudioManager.play_cloth_rustle()

func perform_sword_slash() -> void:
	if is_pushing_cart():
		exit_push_cart()
		return
	if cinematic_locked or _action_timer > 0.0 or GameState.stamina < 8.0:
		return
	_action_timer = 0.46
	_sword_drawn = true
	_sword_ready_timer = 3.2
	GameState.stamina = maxf(0.0, GameState.stamina - 10.0)
	_combo_step = (_combo_step + 1) % 2
	_play("Slash" if _combo_step == 1 else "Slash2", 0.08, true)
	AudioManager.play_sword_slash()
	for tgt in get_tree().get_nodes_in_group("combat_target"):
		if tgt is Node3D and global_position.distance_to(tgt.global_position) < 3.8:
			if tgt.has_method("on_hit"):
				tgt.on_hit()

func perform_block_or_parry() -> void:
	if cinematic_locked or _action_timer > 0.0:
		return
	_action_timer = 0.40
	_sword_drawn = true
	_sword_ready_timer = 2.8
	_play("Parry", 0.08, true)
	AudioManager.play_shield_block()

func perform_dodge() -> void:
	if cinematic_locked or _action_timer > 0.0 or GameState.stamina < 14.0:
		return
	_action_timer = 0.48
	GameState.stamina = maxf(0.0, GameState.stamina - 14.0)
	var fwd := _model_root.global_transform.basis.z if is_instance_valid(_model_root) else -global_transform.basis.z
	velocity.x += fwd.x * 8.8
	velocity.z += fwd.z * 8.8
	_play("Dodge", 0.08, true)
	AudioManager.play_cloth_rustle()

func _try_interact() -> void:
	if cinematic_locked:
		return
	if is_pushing_cart():
		exit_push_cart()
		AudioManager.play_interact()
		return
	if is_instance_valid(nearby_interactable) and nearby_interactable.has_method("interact"):
		_action_timer = 0.45
		_play("Interact", 0.14, true)
		AudioManager.play_interact()
		nearby_interactable.interact()

func get_prompt_text() -> String:
	if cinematic_locked:
		return ""
	if is_pushing_cart():
		return "[E] வண்டியை விடு / Release Cart"
	if is_instance_valid(nearby_interactable):
		return "[E] " + str(nearby_interactable.get_meta("prompt_text", "பேச / Speak"))
	return ""

func _process(_delta: float) -> void:
	# Real-time amplitude-driven Jaw lip-sync while Rajaraja speaks!
	if _skel and _jaw_idx >= 0 and _dialogue_role == "speak":
		var e: float = AudioManager.get_dialogue_energy()
		_skel.set_bone_pose_rotation(_jaw_idx, Quaternion(Vector3.RIGHT, e * 0.28))

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.15

	if cinematic_locked:
		velocity.x = lerpf(velocity.x, 0.0, 12.0 * delta)
		velocity.z = lerpf(velocity.z, 0.0, 12.0 * delta)
		move_and_slide()
		return

	if GameState.virtual_look_delta.length_squared() > 0.0:
		_cam_yaw -= GameState.virtual_look_delta.x * 0.0052
		_cam_pitch = clampf(_cam_pitch - GameState.virtual_look_delta.y * 0.0052, -0.88, 0.42)
		GameState.virtual_look_delta = Vector2.ZERO

	if GameState.virtual_attack:
		GameState.virtual_attack = false
		perform_sword_slash()
	if GameState.virtual_interact:
		GameState.virtual_interact = false
		_try_interact()

	_smooth_yaw = lerp_angle(_smooth_yaw, _cam_yaw, clampf(14.0 * delta, 0.0, 1.0))
	_smooth_pitch = lerpf(_smooth_pitch, _cam_pitch, clampf(14.0 * delta, 0.0, 1.0))
	if _pivot:
		_pivot.rotation = Vector3(_smooth_pitch, _smooth_yaw, 0.0)
	if _spring_arm:
		var target_len := 4.0 if _camera_mode == 0 else (2.35 if _camera_mode == 1 else 6.2)
		_spring_arm.spring_length = lerpf(_spring_arm.spring_length, target_len, 8.0 * delta)

	if _action_timer > 0.0:
		_action_timer -= delta

	var jump_now := Input.is_action_just_pressed("jump") or GameState.virtual_jump
	GameState.virtual_jump = false
	if jump_now and is_on_floor():
		velocity.y = jump_velocity
		_play("Jump", 0.10)
		AudioManager.play_cloth_rustle()

	var iv := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if GameState.virtual_move_vec.length() > 0.05:
		iv = GameState.virtual_move_vec

	if is_pushing_cart():
		if jump_now:
			exit_push_cart()
			return
		var forward_push := -iv.y
		var slot: Vector3 = _push_cart.call("step_push", forward_push, iv.x, delta)
		global_position = slot
		velocity = Vector3.ZERO
		var fwd_c := _push_cart.global_transform.basis.z
		if is_instance_valid(_model_root) and Vector2(fwd_c.x, fwd_c.z).length() > 0.05:
			_model_root.rotation.y = lerp_angle(_model_root.rotation.y, atan2(fwd_c.x, fwd_c.z), 10.0 * delta)
		if absf(forward_push) > 0.1:
			_play("PushCart" if _has_anim("PushCart") else "Walk", 0.18)
			_footstep_timer -= delta
			if _footstep_timer <= 0.0:
				_footstep_timer = 0.48
				AudioManager.play_footstep(_detect_surface(), false)
		else:
			_play("Interact", 0.22)
		return

	var dir := (Basis(Vector3.UP, _cam_yaw) * Vector3(iv.x, 0.0, iv.y))
	if dir.length() > 1.0:
		dir = dir.normalized()

	var sprinting := (Input.is_action_pressed("sprint") or GameState.virtual_sprint) and dir.length() > 0.1 and GameState.stamina > 2.0
	if sprinting:
		GameState.stamina = maxf(0.0, GameState.stamina - 15.0 * delta)
	else:
		GameState.stamina = minf(GameState.max_stamina, GameState.stamina + 16.0 * delta)

	var spd := sprint_speed if sprinting else walk_speed
	velocity.x = lerpf(velocity.x, dir.x * spd, 11.0 * delta)
	velocity.z = lerpf(velocity.z, dir.z * spd, 11.0 * delta)
	move_and_slide()

	if _camera:
		var target_fov := 64.0 if sprinting else 56.0
		_camera.fov = lerpf(_camera.fov, target_fov, 6.0 * delta)

	if dir.length() > 0.1 and is_instance_valid(_model_root):
		var tgt_yaw := atan2(dir.x, dir.z)
		var yaw_diff := angle_difference(_model_root.rotation.y, tgt_yaw)
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, tgt_yaw, 10.0 * delta)
		_model_root.rotation.z = lerpf(_model_root.rotation.z, clampf(yaw_diff * 0.12, -0.10, 0.10), 8.0 * delta)
	elif is_instance_valid(_model_root):
		_model_root.rotation.z = lerpf(_model_root.rotation.z, 0.0, 8.0 * delta)

	var hs := Vector2(velocity.x, velocity.z).length()
	if _sword_ready_timer > 0.0:
		_sword_ready_timer = maxf(0.0, _sword_ready_timer - delta)
		if _sword_ready_timer == 0.0 and _sword_drawn:
			_sword_drawn = false
			if hs < 0.4 and _action_timer <= 0.0:
				_action_timer = 0.38
				_play("SwordSheath", 0.14, true)
				AudioManager.play_cloth_rustle()

	if is_instance_valid(_anim_player):
		if _current_anim.to_lower() == "run" and hs > 0.5:
			_anim_player.speed_scale = clampf(hs / maxf(sprint_speed * 0.86, 1.0), 0.78, 1.35)
		elif _current_anim.to_lower() == "walk" and hs > 0.2:
			_anim_player.speed_scale = clampf(hs / maxf(walk_speed * 0.88, 1.0), 0.75, 1.32)
		else:
			_anim_player.speed_scale = 1.0
	var is_stride := _action_timer <= 0.0 and is_on_floor() and hs > 0.45
	if is_stride and is_instance_valid(_anim_player) and _anim_player.current_animation_length > 0.1 and (_current_anim.to_lower() == "walk" or _current_anim.to_lower() == "run"):
		var phase := fposmod(_anim_player.current_animation_position / _anim_player.current_animation_length, 1.0)
		var crossed_a := (_footstep_timer < 0.25 and phase >= 0.25)
		var crossed_b := (_footstep_timer < 0.75 and phase >= 0.75)
		if crossed_a or crossed_b:
			AudioManager.play_footstep(_detect_surface(), sprinting)
		_footstep_timer = phase
	elif is_stride:
		_footstep_timer -= delta
		if _footstep_timer <= 0.0:
			_footstep_timer = 0.28 if sprinting else 0.44
			AudioManager.play_footstep(_detect_surface(), sprinting)
	else:
		_footstep_timer = 0.0

	if _action_timer <= 0.0:
		if not is_on_floor():
			_play("Jump", 0.12)
		elif hs > 5.6:
			_play("Run", 0.16)
		elif hs > 0.32:
			_play("Walk", 0.18)
		elif _sword_drawn and _has_anim("SwordIdle"):
			_play("SwordIdle", 0.20)
		else:
			_play("Idle", 0.22)

	nearby_interactable = null
	var best_d := 4.4
	for node in get_tree().get_nodes_in_group("interactable"):
		if node is Node3D:
			var d := global_position.distance_to(node.global_position)
			if d < best_d:
				best_d = d
				nearby_interactable = node
