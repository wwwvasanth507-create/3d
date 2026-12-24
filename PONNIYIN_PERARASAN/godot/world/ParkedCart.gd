extends CharacterBody3D
## Parked & pushable V7 Chola wooden bullock cart with exact compound collision,
## rear push-handle alignment outside wheel/bed geometry, and rolling creak audio.

var _creak_audio: AudioStreamPlayer3D = null
var _pusher: Node3D = null
var _wheel_spin_accum: float = 0.0
var _roll_speed: float = 0.0
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)

func _ready() -> void:
	collision_layer = 1
	collision_mask = 1
	floor_snap_length = 0.35
	add_to_group("chola_cart")

	if ResourceLoader.exists("res://assets/models/bullock_cart.glb"):
		var mesh_inst := (load("res://assets/models/bullock_cart.glb") as PackedScene).instantiate() as Node3D
		mesh_inst.name = "BullockCartMesh"
		# GLB lowest iron-rim extent is -0.024 -> +0.024 rests wheel flush on terrain y=0
		mesh_inst.position = Vector3(0.0, 0.024, 0.0)
		add_child(mesh_inst)

	CartCollisionHelper.add_cart_colliders(self)

	if is_instance_valid(AudioManager):
		_creak_audio = AudioManager.create_3d_emitter(self, "res://audio/ambience/cart_creak.ogg", 18.0, -32.0, "Ambience", true)
		if _creak_audio:
			_creak_audio.stop()

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= _gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.15
	if _pusher == null:
		velocity.x = 0.0
		velocity.z = 0.0
		move_and_slide()
		if _creak_audio and _creak_audio.playing:
			_creak_audio.stop()

func get_push_slot_world() -> Vector3:
	# 0.50m cleanly behind rear push handle (Z=-1.36 -> slot Z=-1.86) outside all cart bounds!
	var p := to_global(Vector3(0.0, 0.0, -1.86))
	return _snap_to_ground(p)

func get_side_stand_world() -> Vector3:
	var p := to_global(Vector3(1.52, 0.0, -0.25))
	return _snap_to_ground(p)

func _snap_to_ground(p: Vector3) -> Vector3:
	var par := get_parent()
	if par and par.has_method("_terrain_height"):
		p.y = float(par.call("_terrain_height", p.x, p.z))
	else:
		p.y = global_position.y
	return p

func start_push(player_node: Node3D) -> void:
	_pusher = player_node
	if _creak_audio and not _creak_audio.playing and DisplayServer.get_name() != "headless":
		_creak_audio.volume_db = -36.0
		_creak_audio.play()

func stop_push() -> void:
	_pusher = null
	_roll_speed = 0.0
	velocity = Vector3.ZERO
	if _creak_audio and _creak_audio.playing:
		_creak_audio.stop()

func step_push(forward_input: float, steer_input: float, delta: float) -> Vector3:
	var fwd := global_transform.basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 0.001:
		fwd = Vector3.BACK
	fwd = fwd.normalized()

	var target_spd := clampf(forward_input, -1.0, 1.0) * 1.65
	_roll_speed = lerpf(_roll_speed, target_spd, 8.0 * delta)
	if absf(_roll_speed) > 0.06 and absf(steer_input) > 0.05:
		rotation.y -= steer_input * 0.65 * delta * signf(_roll_speed)

	velocity.x = fwd.x * _roll_speed
	velocity.z = fwd.z * _roll_speed
	move_and_slide()

	# Keep cart within drivable village boundaries and out of the river bed
	global_position.x = clampf(global_position.x, -15.5, 11.5)
	global_position.z = clampf(global_position.z, -41.0, 32.0)

	if _creak_audio and DisplayServer.get_name() != "headless":
		var norm := clampf(absf(_roll_speed) / 1.65, 0.0, 1.0)
		_creak_audio.volume_db = lerpf(-38.0, -5.0, norm)
		_creak_audio.pitch_scale = lerpf(0.86, 1.08, norm)

	return get_push_slot_world()
