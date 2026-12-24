extends CharacterBody3D
## Rajaraja Chola I (Arulmozhi Varman) third-person controller with sword combat & interactions.

@export var walk_speed: float = 4.6
@export var sprint_speed: float = 8.2
@export var jump_velocity: float = 6.8
@export var mouse_sensitivity: float = 0.0028

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)
var _cam_yaw: float = 0.0
var _cam_pitch: float = -0.22
var _spring_arm: SpringArm3D = null
var _model_root: Node3D = null
var _anim_player: AnimationPlayer = null
var _current_anim: String = ""
var _attack_timer: float = 0.0
var _mouse_captured: bool = false
var nearby_interactable: Node = null

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 0.25
	GameState.player_node = self
	_build()

func _build() -> void:
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.76
	cs.shape = cap
	cs.position = Vector3(0.0, 0.88, 0.0)
	add_child(cs)

	var mp := "res://assets/models/rajaraja_chola.glb"
	if ResourceLoader.exists(mp):
		var packed := load(mp) as PackedScene
		if packed:
			_model_root = packed.instantiate() as Node3D
			add_child(_model_root)
			_anim_player = _find_ap(_model_root)
			if _anim_player:
				for n in _anim_player.get_animation_list():
					var lo := n.to_lower()
					if lo.contains("idle") or lo.contains("walk") or lo.contains("run"):
						_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
				_play("Idle")

	var pivot := Node3D.new()
	pivot.name = "CameraPivot"
	pivot.position = Vector3(0.0, 1.55, 0.0)
	add_child(pivot)
	_spring_arm = SpringArm3D.new()
	_spring_arm.spring_length = 4.6
	_spring_arm.collision_mask = 1
	pivot.add_child(_spring_arm)
	var cam := Camera3D.new()
	cam.fov = 66.0
	cam.current = true
	_spring_arm.add_child(cam)

func _find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r := _find_ap(c)
		if r:
			return r
	return null

func _play(target: String, force: bool = false) -> void:
	if not _anim_player:
		return
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(target.to_lower()):
			if force or _current_anim != n:
				_current_anim = n
				_anim_player.play(n, 0.14)
			return

func capture_mouse(c: bool) -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("android"):
		return
	_mouse_captured = c
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if c else Input.MOUSE_MODE_VISIBLE

func _unhandled_input(event: InputEvent) -> void:
	if get_tree().paused:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not _mouse_captured and not OS.has_feature("android"):
			capture_mouse(true)
		else:
			perform_sword_slash()
	if event is InputEventMouseMotion and _mouse_captured:
		_cam_yaw -= event.relative.x * mouse_sensitivity
		_cam_pitch = clampf(_cam_pitch - event.relative.y * mouse_sensitivity, -1.1, 0.45)
	if event.is_action_pressed("attack"):
		perform_sword_slash()
	if event.is_action_pressed("interact"):
		_try_interact()

func perform_sword_slash() -> void:
	if _attack_timer > 0.0 or GameState.stamina < 8.0:
		return
	_attack_timer = 0.52
	GameState.stamina = maxf(0.0, GameState.stamina - 10.0)
	_play("Slash", true)
	# Check nearby sparring/combat targets within sword reach
	for tgt in get_tree().get_nodes_in_group("combat_target"):
		if tgt is Node3D and global_position.distance_to(tgt.global_position) < 3.4:
			if tgt.has_method("on_hit"):
				tgt.on_hit()

func _try_interact() -> void:
	if is_instance_valid(nearby_interactable) and nearby_interactable.has_method("interact"):
		nearby_interactable.interact()

func get_prompt_text() -> String:
	if is_instance_valid(nearby_interactable):
		return "[E] " + str(nearby_interactable.get_meta("prompt_text", "பேச / Interact"))
	return ""

func _physics_process(delta: float) -> void:
	if GameState.virtual_look_delta.length_squared() > 0.0:
		_cam_yaw -= GameState.virtual_look_delta.x * 0.0055
		_cam_pitch = clampf(_cam_pitch - GameState.virtual_look_delta.y * 0.0055, -1.1, 0.45)
		GameState.virtual_look_delta = Vector2.ZERO

	if GameState.virtual_attack:
		GameState.virtual_attack = false
		perform_sword_slash()
	if GameState.virtual_interact:
		GameState.virtual_interact = false
		_try_interact()

	var pivot := get_node_or_null("CameraPivot") as Node3D
	if pivot:
		pivot.rotation = Vector3(_cam_pitch, _cam_yaw, 0.0)

	if _attack_timer > 0.0:
		_attack_timer -= delta

	if not is_on_floor():
		velocity.y -= gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.1

	var jump_now := Input.is_action_just_pressed("jump") or GameState.virtual_jump
	GameState.virtual_jump = false
	if jump_now and is_on_floor():
		velocity.y = jump_velocity
		_play("Jump")

	var iv := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if GameState.virtual_move_vec.length() > 0.05:
		iv = GameState.virtual_move_vec

	var dir := (Basis(Vector3.UP, _cam_yaw) * Vector3(iv.x, 0.0, iv.y))
	if dir.length() > 1.0:
		dir = dir.normalized()

	var sprinting := (Input.is_action_pressed("sprint") or GameState.virtual_sprint) and dir.length() > 0.1 and GameState.stamina > 2.0
	if sprinting:
		GameState.stamina = maxf(0.0, GameState.stamina - 16.0 * delta)
	else:
		GameState.stamina = minf(GameState.max_stamina, GameState.stamina + 14.0 * delta)

	var spd := sprint_speed if sprinting else walk_speed
	velocity.x = lerpf(velocity.x, dir.x * spd, 12.0 * delta)
	velocity.z = lerpf(velocity.z, dir.z * spd, 12.0 * delta)
	move_and_slide()

	if dir.length() > 0.1 and _model_root:
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, atan2(dir.x, dir.z), 11.0 * delta)

	if _attack_timer <= 0.0:
		var hs := Vector2(velocity.x, velocity.z).length()
		if not is_on_floor():
			_play("Jump")
		elif hs > 5.6:
			_play("Run")
		elif hs > 0.35:
			_play("Walk")
		else:
			_play("Idle")

	# Nearest Mission 001 interactable
	nearby_interactable = null
	var best_d := 4.2
	for node in get_tree().get_nodes_in_group("interactable"):
		if node is Node3D:
			var d := global_position.distance_to(node.global_position)
			if d < best_d:
				best_d = d
				nearby_interactable = node
