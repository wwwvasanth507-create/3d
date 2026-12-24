extends CharacterBody3D
## Rajaraja Chola I (Arulmozhi Varman) upgraded third-person controller:
## smooth damped camera, sprint FOV kick, camera modes, and full smooth-blended combat animation suite.

@export var walk_speed: float = 4.5
@export var sprint_speed: float = 8.0
@export var jump_velocity: float = 6.8
@export var mouse_sensitivity: float = 0.0026

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)
var _cam_yaw: float = 0.0
var _cam_pitch: float = -0.18
var _smooth_yaw: float = 0.0
var _smooth_pitch: float = -0.18
var _spring_arm: SpringArm3D = null
var _camera: Camera3D = null
var _pivot: Node3D = null
var _model_root: Node3D = null
var _anim_player: AnimationPlayer = null
var _current_anim: String = ""
var _action_timer: float = 0.0
var _combo_step: int = 0
var _mouse_captured: bool = false
var _camera_mode: int = 0 # 0=cinematic mid, 1=close shoulder, 2=wide vista
var nearby_interactable: Node = null

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 0.35
	GameState.player_node = self
	_build()

func _build() -> void:
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.78
	cs.shape = cap
	cs.position = Vector3(0.0, 0.89, 0.0)
	add_child(cs)

	var mp := "res://assets/models/rajaraja_chola.glb"
	if ResourceLoader.exists(mp):
		var packed := load(mp) as PackedScene
		if packed:
			_model_root = packed.instantiate() as Node3D
			_model_root.rotation.y = PI # Face forward toward the Gopuram (-Z) on spawn!
			add_child(_model_root)
			_anim_player = _find_ap(_model_root)
			if _anim_player:
				for n in _anim_player.get_animation_list():
					var lo := n.to_lower()
					if lo == "idle" or lo == "walk" or lo == "run" or lo == "block":
						_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
				_play("Idle", 0.0)

	_pivot = Node3D.new()
	_pivot.name = "CameraPivot"
	_pivot.position = Vector3(0.0, 1.56, 0.0)
	add_child(_pivot)

	_spring_arm = SpringArm3D.new()
	_spring_arm.spring_length = 4.1
	_spring_arm.margin = 0.25
	_spring_arm.collision_mask = 1
	_pivot.add_child(_spring_arm)

	_camera = Camera3D.new()
	_camera.name = "MainCamera"
	_camera.fov = 60.0
	_camera.near = 0.08
	_camera.far = 420.0
	_camera.current = true
	_spring_arm.add_child(_camera)

func _find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r := _find_ap(c)
		if r:
			return r
	return null

func _play(target: String, blend: float = 0.18, force: bool = false) -> void:
	if not _anim_player:
		return
	for n in _anim_player.get_animation_list():
		if n.to_lower() == target.to_lower():
			if force or _current_anim != n:
				_current_anim = n
				_anim_player.play(n, blend)
			return
	# Fallback substring match
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(target.to_lower()):
			if force or _current_anim != n:
				_current_anim = n
				_anim_player.play(n, blend)
			return

func get_animation_names() -> PackedStringArray:
	return _anim_player.get_animation_list() if _anim_player else PackedStringArray()

func capture_mouse(c: bool) -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("android"):
		return
	_mouse_captured = c
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if c else Input.MOUSE_MODE_VISIBLE

func _unhandled_input(event: InputEvent) -> void:
	if get_tree().paused:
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
		elif event.physical_keycode == KEY_L:
			QualityManager.cycle_time_preset()
		elif event.physical_keycode == KEY_Q:
			perform_dodge()
		elif event.physical_keycode == KEY_K:
			perform_block_or_parry()

func perform_sword_slash() -> void:
	if _action_timer > 0.0 or GameState.stamina < 8.0:
		return
	_action_timer = 0.46
	GameState.stamina = maxf(0.0, GameState.stamina - 10.0)
	_combo_step = (_combo_step + 1) % 2
	_play("Slash" if _combo_step == 1 else "Slash2", 0.08, true)
	for tgt in get_tree().get_nodes_in_group("combat_target"):
		if tgt is Node3D and global_position.distance_to(tgt.global_position) < 3.6:
			if tgt.has_method("on_hit"):
				tgt.on_hit()

func perform_block_or_parry() -> void:
	if _action_timer > 0.0:
		return
	_action_timer = 0.40
	_play("Parry", 0.08, true)

func perform_dodge() -> void:
	if _action_timer > 0.0 or GameState.stamina < 14.0:
		return
	_action_timer = 0.48
	GameState.stamina = maxf(0.0, GameState.stamina - 14.0)
	var fwd := _model_root.global_transform.basis.z if _model_root else -global_transform.basis.z
	velocity.x += fwd.x * 9.0
	velocity.z += fwd.z * 9.0
	_play("Dodge", 0.08, true)

func _try_interact() -> void:
	if is_instance_valid(nearby_interactable) and nearby_interactable.has_method("interact"):
		_action_timer = 0.45
		_play("Interact", 0.14, true)
		nearby_interactable.interact()

func get_prompt_text() -> String:
	if is_instance_valid(nearby_interactable):
		return "[E] " + str(nearby_interactable.get_meta("prompt_text", "பேச / Interact"))
	return ""

func _physics_process(delta: float) -> void:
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

	# Smooth camera damping + mode distance + subtle running FOV boost
	_smooth_yaw = lerp_angle(_smooth_yaw, _cam_yaw, clampf(14.0 * delta, 0.0, 1.0))
	_smooth_pitch = lerpf(_smooth_pitch, _cam_pitch, clampf(14.0 * delta, 0.0, 1.0))
	if _pivot:
		_pivot.rotation = Vector3(_smooth_pitch, _smooth_yaw, 0.0)
	if _spring_arm:
		var target_len := 4.1 if _camera_mode == 0 else (2.4 if _camera_mode == 1 else 6.4)
		_spring_arm.spring_length = lerpf(_spring_arm.spring_length, target_len, 8.0 * delta)

	if _action_timer > 0.0:
		_action_timer -= delta

	if not is_on_floor():
		velocity.y -= gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.15

	var jump_now := Input.is_action_just_pressed("jump") or GameState.virtual_jump
	GameState.virtual_jump = false
	if jump_now and is_on_floor():
		velocity.y = jump_velocity
		_play("Jump", 0.10)

	var iv := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if GameState.virtual_move_vec.length() > 0.05:
		iv = GameState.virtual_move_vec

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
		var target_fov := 66.0 if sprinting else 58.0
		_camera.fov = lerpf(_camera.fov, target_fov, 6.0 * delta)

	if dir.length() > 0.1 and _model_root:
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, atan2(dir.x, dir.z), 10.0 * delta)

	if _action_timer <= 0.0:
		var hs := Vector2(velocity.x, velocity.z).length()
		if not is_on_floor():
			_play("Jump", 0.12)
		elif hs > 5.6:
			_play("Run", 0.16)
		elif hs > 0.32:
			_play("Walk", 0.18)
		else:
			_play("Idle", 0.22)

	# Nearest Mission 001 interactable
	nearby_interactable = null
	var best_d := 4.4
	for node in get_tree().get_nodes_in_group("interactable"):
		if node is Node3D:
			var d := global_position.distance_to(node.global_position)
			if d < best_d:
				best_d = d
				nearby_interactable = node
