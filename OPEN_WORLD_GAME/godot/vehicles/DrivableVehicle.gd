extends VehicleBody3D
## Drivable Meridian GT Coupe with suspension, steering, headlights, brake lights, and enter/exit.

@export var max_engine_force: float = 3800.0
@export var max_brake_force: float = 85.0
@export var max_steer_angle: float = 0.44
@export var steer_speed: float = 4.2

var has_driver: bool = false
var driver_node: CharacterBody3D = null
var headlights_on: bool = false

var _chase_camera: Camera3D = null
var _cam_yaw_offset: float = 0.0
var _headlight_l: SpotLight3D = null
var _headlight_r: SpotLight3D = null
var _exit_cooldown: float = 0.0
var _camera_mode: int = 0

func _ready() -> void:
	collision_layer = 3
	collision_mask = 1 | 2 | 3 | 4
	mass = 1320.0
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0.0, -0.22, 0.05)
	GameState.vehicle_node = self
	_build_vehicle()

func _build_vehicle() -> void:
	# Chassis collision box (slightly raised so bottom clears ground above wheels)
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.88, 0.92, 4.32)
	col.shape = box
	col.position = Vector3(0.0, 0.72, 0.0)
	add_child(col)

	# Visual chassis exported from Blender (Royal Chola Chariot Ratham!)
	var chassis_path := "res://assets/models/chola_chariot_chassis.glb"
	if not ResourceLoader.exists(chassis_path):
		chassis_path = "res://assets/models/car_chassis.glb"
	if ResourceLoader.exists(chassis_path):
		var packed := load(chassis_path) as PackedScene
		if packed:
			var mesh_root := packed.instantiate() as Node3D
			mesh_root.name = "ChassisMesh"
			add_child(mesh_root)

	# 4 VehicleWheel3D nodes using Blender spoked chariot wheels
	var wheel_packed: PackedScene = null
	var wheel_path := "res://assets/models/chola_chariot_wheel.glb"
	if not ResourceLoader.exists(wheel_path):
		wheel_path = "res://assets/models/car_wheel.glb"
	if ResourceLoader.exists(wheel_path):
		wheel_packed = load(wheel_path) as PackedScene

	var specs := [
		["WheelFL", Vector3(-1.02, 0.50, 1.38), true, false],
		["WheelFR", Vector3(1.02, 0.50, 1.38), true, false],
		["WheelRL", Vector3(-1.04, 0.50, -1.36), false, true],
		["WheelRR", Vector3(1.04, 0.50, -1.36), false, true],
	]
	for s in specs:
		var w := VehicleWheel3D.new()
		w.name = s[0]
		w.position = s[1]
		w.use_as_steering = s[2]
		w.use_as_traction = s[3]
		w.wheel_radius = 0.42
		w.wheel_rest_length = 0.18
		w.wheel_friction_slip = 3.4
		w.suspension_travel = 0.24
		w.suspension_stiffness = 62.0
		w.suspension_max_force = 14000.0
		w.damping_compression = 3.2
		w.damping_relaxation = 3.8
		w.wheel_roll_influence = 0.10
		if wheel_packed:
			var wm := wheel_packed.instantiate() as Node3D
			w.add_child(wm)
		add_child(w)

	# Headlights (front is +Z)
	_headlight_l = _create_headlight(Vector3(-0.64, 0.68, 2.25))
	_headlight_r = _create_headlight(Vector3(0.64, 0.68, 2.25))
	set_headlights(false)

	# Chase camera
	_chase_camera = Camera3D.new()
	_chase_camera.name = "VehicleCamera"
	_chase_camera.fov = 72.0
	_chase_camera.far = 480.0
	_chase_camera.current = false
	add_child(_chase_camera)

func _create_headlight(pos: Vector3) -> SpotLight3D:
	var light := SpotLight3D.new()
	light.position = pos
	# Default SpotLight3D points along -Z; rotate 180 deg to point +Z forward
	light.rotation_degrees = Vector3(-6.0, 180.0, 0.0)
	light.light_color = Color(1.0, 0.95, 0.84)
	light.light_energy = 7.5
	light.spot_range = 42.0
	light.spot_angle = 36.0
	light.shadow_enabled = false
	add_child(light)
	return light

func set_headlights(enabled: bool) -> void:
	headlights_on = enabled
	if _headlight_l:
		_headlight_l.visible = enabled
	if _headlight_r:
		_headlight_r.visible = enabled

func get_speed_kmh() -> float:
	return linear_velocity.length() * 3.6

func enter_vehicle(player: CharacterBody3D) -> void:
	if has_driver:
		return
	driver_node = player
	has_driver = true
	_exit_cooldown = 0.35
	GameState.in_vehicle = true
	player.is_driving = true
	player.visible = false
	player.set_physics_process(false)
	var pcs := player.get_node_or_null("CollisionShape3D") as CollisionShape3D
	if pcs:
		pcs.disabled = true
	if _chase_camera:
		_chase_camera.current = true
	GameState.notify("Commanding the Royal Chola Chariot — [E] to dismount")

func exit_vehicle() -> void:
	if not has_driver or not is_instance_valid(driver_node):
		return
	engine_force = 0.0
	brake = max_brake_force * 0.6
	steering = 0.0
	var exit_pos := global_position + global_transform.basis.x * -2.2 + Vector3(0.0, 0.8, 0.0)
	driver_node.global_position = exit_pos
	driver_node.visible = true
	driver_node.is_driving = false
	driver_node.set_physics_process(true)
	var pcs := driver_node.get_node_or_null("CollisionShape3D") as CollisionShape3D
	if pcs:
		pcs.disabled = false
	if driver_node.has_method("activate_camera"):
		driver_node.activate_camera()
	has_driver = false
	driver_node = null
	GameState.in_vehicle = false
	AudioSynth.set_engine_state(false, 0.0)

func _unhandled_input(event: InputEvent) -> void:
	if not has_driver or get_tree().paused:
		return
	if event.is_action_pressed("interact") and _exit_cooldown <= 0.0:
		exit_vehicle()
	if event.is_action_pressed("cycle_camera"):
		_camera_mode = (_camera_mode + 1) % 2
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_cam_yaw_offset = clampf(_cam_yaw_offset - event.relative.x * 0.002, -1.2, 1.2)

func _physics_process(delta: float) -> void:
	if _exit_cooldown > 0.0:
		_exit_cooldown -= delta

	if not has_driver:
		engine_force = 0.0
		brake = 18.0
		steering = lerpf(steering, 0.0, 4.0 * delta)
		return

	if GameState.virtual_interact_pressed and _exit_cooldown <= 0.0:
		GameState.virtual_interact_pressed = false
		exit_vehicle()
		return

	# Steering & throttle from keyboard or mobile controls
	var input_vec := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if GameState.virtual_move_vec.length() > 0.05:
		input_vec = GameState.virtual_move_vec

	var throttle := -input_vec.y # W = move_forward -> input_vec.y = -1 -> throttle = +1
	var steer_target := -input_vec.x * max_steer_angle
	steering = lerpf(steering, steer_target, steer_speed * delta)

	var handbrake := Input.is_action_pressed("jump") or GameState.virtual_jump_pressed
	if handbrake:
		engine_force = 0.0
		brake = max_brake_force * 1.4
	elif throttle > 0.05:
		engine_force = throttle * max_engine_force
		brake = 0.0
	elif throttle < -0.05:
		var fwd_speed := linear_velocity.dot(global_transform.basis.z)
		if fwd_speed > 1.5:
			engine_force = 0.0
			brake = max_brake_force * absf(throttle)
		else:
			engine_force = throttle * max_engine_force * 0.58
			brake = 0.0
	else:
		engine_force = 0.0
		brake = 6.0

	# Keep driver synced for save/load, GPS & HUD
	if is_instance_valid(driver_node):
		driver_node.global_position = global_position + Vector3(0.0, 0.8, 0.0)
		GameState.update_gps_from_pos(global_position)

	# Audio synthesizer RPM
	AudioSynth.set_engine_state(true, get_speed_kmh())

	# Smooth chase camera
	if _chase_camera:
		var dist := 6.6 if _camera_mode == 0 else 4.2
		var height := 2.45 if _camera_mode == 0 else 1.75
		_cam_yaw_offset = lerpf(_cam_yaw_offset, 0.0, 1.8 * delta)
		var back_dir := (-global_transform.basis.z).rotated(Vector3.UP, _cam_yaw_offset)
		back_dir.y = 0.0
		if back_dir.length() > 0.01:
			back_dir = back_dir.normalized()
		var desired_pos := global_position + back_dir * dist + Vector3(0.0, height, 0.0)
		_chase_camera.global_position = _chase_camera.global_position.lerp(desired_pos, clampf(8.5 * delta, 0.0, 1.0))
		_chase_camera.look_at(global_position + Vector3(0.0, 1.05, 0.0), Vector3.UP)
