extends CharacterBody3D
## Third-person player controller with orbit camera, skeletal animation, vehicle & NPC interaction.

@export var walk_speed: float = 4.6
@export var sprint_speed: float = 8.4
@export var jump_velocity: float = 6.8
@export var mouse_sensitivity: float = 0.0028
@export var rotation_speed: float = 11.0

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)
var is_driving: bool = false
var nearby_vehicle: Node3D = null
var nearby_npc: Node3D = null
var camera_mode: int = 0 # 0 = standard third-person, 1 = close over-shoulder, 2 = far

var _cam_yaw: float = 0.0
var _cam_pitch: float = -0.24
var _anim_player: AnimationPlayer = null
var _model_root: Node3D = null
var _spring_arm: SpringArm3D = null
var _camera: Camera3D = null
var _current_anim: String = ""
var _mouse_captured: bool = false

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 3 | 4
	floor_snap_length = 0.25
	GameState.player_node = self
	_build_visual_and_camera()

func _build_visual_and_camera() -> void:
	if not has_node("CollisionShape3D"):
		var cs := CollisionShape3D.new()
		cs.name = "CollisionShape3D"
		var cap := CapsuleShape3D.new()
		cap.radius = 0.34
		cap.height = 1.76
		cs.shape = cap
		cs.position = Vector3(0, 0.88, 0)
		add_child(cs)

	var model_path := "res://assets/models/raja_raja_cholan.glb"
	if not ResourceLoader.exists(model_path):
		model_path = "res://assets/models/player_character.glb"
	if ResourceLoader.exists(model_path):
		var packed := load(model_path) as PackedScene
		if packed:
			_model_root = packed.instantiate() as Node3D
			_model_root.name = "Model"
			add_child(_model_root)
			_anim_player = _find_animation_player(_model_root)
			if _anim_player:
				_configure_loops(_anim_player)
				_play_anim("Idle")
	else:
		# Fallback visible capsule if assets have not been exported yet
		var mi := MeshInstance3D.new()
		var cm := CapsuleMesh.new()
		cm.radius = 0.32
		cm.height = 1.72
		mi.mesh = cm
		mi.position = Vector3(0, 0.86, 0)
		add_child(mi)

	var pivot := Node3D.new()
	pivot.name = "CameraPivot"
	pivot.position = Vector3(0, 1.55, 0)
	add_child(pivot)

	_spring_arm = SpringArm3D.new()
	_spring_arm.name = "SpringArm3D"
	_spring_arm.spring_length = 4.6
	_spring_arm.margin = 0.25
	_spring_arm.collision_mask = 1
	pivot.add_child(_spring_arm)

	_camera = Camera3D.new()
	_camera.name = "PlayerCamera"
	_camera.fov = 68.0
	_camera.near = 0.1
	_camera.far = 450.0
	_camera.current = true
	_spring_arm.add_child(_camera)

func _find_animation_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var res := _find_animation_player(c)
		if res:
			return res
	return null

func _configure_loops(ap: AnimationPlayer) -> void:
	for anim_name in ap.get_animation_list():
		var lower := anim_name.to_lower()
		if lower.contains("idle") or lower.contains("walk") or lower.contains("run"):
			ap.get_animation(anim_name).loop_mode = Animation.LOOP_LINEAR

func _play_anim(target: String) -> void:
	if not _anim_player:
		return
	var matched := ""
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(target.to_lower()):
			matched = n
			break
	if matched == "" or matched == _current_anim:
		return
	_current_anim = matched
	_anim_player.play(matched, 0.18)

func activate_camera() -> void:
	if _camera:
		_camera.current = true

func capture_mouse(capture: bool) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if OS.has_feature("android") or GameState.touch_mode_override:
		return
	_mouse_captured = capture
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if capture else Input.MOUSE_MODE_VISIBLE

func _unhandled_input(event: InputEvent) -> void:
	if is_driving or get_tree().paused:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not _mouse_captured and not OS.has_feature("android"):
			capture_mouse(true)
	if event is InputEventMouseMotion and _mouse_captured:
		_cam_yaw -= event.relative.x * mouse_sensitivity
		_cam_pitch = clampf(_cam_pitch - event.relative.y * mouse_sensitivity, -1.15, 0.45)
	if event.is_action_pressed("cycle_camera"):
		camera_mode = (camera_mode + 1) % 3
		match camera_mode:
			0: _spring_arm.spring_length = 4.6
			1: _spring_arm.spring_length = 2.6
			2: _spring_arm.spring_length = 7.2
	if event.is_action_pressed("interact"):
		_try_interact()

func _try_interact() -> void:
	if is_instance_valid(nearby_vehicle) and nearby_vehicle.has_method("enter_vehicle"):
		nearby_vehicle.enter_vehicle(self)
		return
	if is_instance_valid(nearby_npc) and nearby_npc.has_method("greet"):
		nearby_npc.greet()

func get_prompt_text() -> String:
	if is_driving:
		return "[E] Dismount Chariot   [Space] Brake   [C] Camera   [M] Tamil Nadu Map"
	if is_instance_valid(nearby_vehicle):
		return "[E] Ride Royal Chola Chariot (ரதம்)"
	if is_instance_valid(nearby_npc):
		return "[E] Speak with " + str(nearby_npc.npc_name)
	return "[M] Full Tamil Nadu Map (38 Districts)"

func _physics_process(delta: float) -> void:
	if is_driving:
		return

	# Touch look delta
	if GameState.virtual_look_delta.length_squared() > 0.0:
		_cam_yaw -= GameState.virtual_look_delta.x * 0.0055
		_cam_pitch = clampf(_cam_pitch - GameState.virtual_look_delta.y * 0.0055, -1.15, 0.45)
		GameState.virtual_look_delta = Vector2.ZERO

	if GameState.virtual_interact_pressed:
		GameState.virtual_interact_pressed = false
		_try_interact()
		if is_driving:
			return

	var pivot := get_node_or_null("CameraPivot") as Node3D
	if pivot:
		pivot.rotation = Vector3(_cam_pitch, _cam_yaw, 0.0)

	# Gravity
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.1

	# Jump
	var jump_now := Input.is_action_just_pressed("jump") or GameState.virtual_jump_pressed
	GameState.virtual_jump_pressed = false
	if jump_now and is_on_floor():
		velocity.y = jump_velocity
		_play_anim("Jump")

	# Movement input (keyboard + touch joystick)
	var input_vec := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if GameState.virtual_move_vec.length() > 0.05:
		input_vec = GameState.virtual_move_vec

	var cam_basis := Basis(Vector3.UP, _cam_yaw)
	var dir := (cam_basis * Vector3(input_vec.x, 0.0, input_vec.y))
	if dir.length() > 1.0:
		dir = dir.normalized()

	var wants_sprint := Input.is_action_pressed("sprint") or GameState.virtual_sprint
	var sprinting := wants_sprint and dir.length() > 0.1 and GameState.stamina > 2.0
	if sprinting:
		GameState.stamina = maxf(0.0, GameState.stamina - 18.0 * delta)
	else:
		GameState.stamina = minf(GameState.max_stamina, GameState.stamina + 14.0 * delta)

	var target_speed := sprint_speed if sprinting else walk_speed
	var accel := 12.0 if is_on_floor() else 4.5
	velocity.x = lerpf(velocity.x, dir.x * target_speed, accel * delta)
	velocity.z = lerpf(velocity.z, dir.z * target_speed, accel * delta)

	move_and_slide()

	# Rotate character mesh to face travel direction (model faces +Z in Godot)
	if dir.length() > 0.1 and _model_root:
		var target_yaw := atan2(dir.x, dir.z)
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, target_yaw, rotation_speed * delta)

	# Update animations
	var horiz_speed := Vector2(velocity.x, velocity.z).length()
	if not is_on_floor():
		_play_anim("Jump")
	elif horiz_speed > 5.8:
		_play_anim("Run")
	elif horiz_speed > 0.35:
		_play_anim("Walk")
	else:
		_play_anim("Idle")

	# Update real-world GPS coordinates & active street readout
	GameState.update_gps_from_pos(global_position)
	if is_instance_valid(GameState.world_builder_node) and GameState.world_builder_node.has_method("find_nearest_road_name"):
		var sname: String = GameState.world_builder_node.find_nearest_road_name(global_position)
		if sname != "":
			GameState.active_street = sname

	# Check proximity to vehicle & NPCs
	_update_interactables()

func _update_interactables() -> void:
	nearby_vehicle = null
	if is_instance_valid(GameState.vehicle_node):
		if global_position.distance_to(GameState.vehicle_node.global_position) < 4.3:
			nearby_vehicle = GameState.vehicle_node

	nearby_npc = null
	var best_d := 3.4
	for n in get_tree().get_nodes_in_group("npc"):
		if n is Node3D:
			var d := global_position.distance_to(n.global_position)
			if d < best_d:
				best_d = d
				nearby_npc = n
