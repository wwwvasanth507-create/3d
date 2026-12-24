extends AnimatableBody3D
## Living-world V7 wooden bullock cart rolling smoothly along the earthen avenue with:
## - Full compound collision (bed, canopy, spoked wheels, draft pole, yoke crossbeam)
## - Forward obstacle detection so it yields cleanly instead of clipping through Rajaraja or villagers
## - Synchronized spinning iron-rimmed wheels and velocity-modulated wooden creak audio.

@export var z_start: float = 34.0
@export var z_end: float = -34.0
@export var x_lane: float = 2.5
@export var speed: float = 1.15

var _wheel_l: Node3D = null
var _wheel_r: Node3D = null
var _creak_audio: AudioStreamPlayer3D = null
var _cur_speed: float = 1.15
var _inspect_pause_timer: float = 0.0
var _dir: float = -1.0

func _ready() -> void:
	collision_layer = 1
	collision_mask = 1
	sync_to_physics = true
	add_to_group("chola_cart")

	if ResourceLoader.exists("res://assets/models/bullock_cart_frame.glb"):
		var fr := (load("res://assets/models/bullock_cart_frame.glb") as PackedScene).instantiate() as Node3D
		fr.name = "MovingCartFrameMesh"
		add_child(fr)
	if ResourceLoader.exists("res://assets/models/bullock_cart_wheel.glb"):
		var wp := load("res://assets/models/bullock_cart_wheel.glb") as PackedScene
		_wheel_l = wp.instantiate() as Node3D
		_wheel_l.position = Vector3(-0.90, 0.704, -0.15)
		add_child(_wheel_l)
		_wheel_r = wp.instantiate() as Node3D
		_wheel_r.position = Vector3(0.90, 0.704, -0.15)
		_wheel_r.rotation.y = PI
		add_child(_wheel_r)

	CartCollisionHelper.add_cart_colliders(self)

	var par := get_parent()
	var y0 := float(par.call("_terrain_height", _road_x(z_start), z_start)) if (par and par.has_method("_terrain_height")) else 0.0
	position = Vector3(_road_x(z_start), y0, z_start)
	rotation.y = PI

func _road_x(z: float) -> float:
	return x_lane + sin(z * 0.035) * 1.1

func pause_for_inspection(sec: float = 4.5) -> void:
	_inspect_pause_timer = maxf(_inspect_pause_timer, sec)

func is_yielding() -> bool:
	return _cur_speed < 0.15

func _is_forward_blocked() -> bool:
	if _inspect_pause_timer > 0.0:
		return true
	if is_instance_valid(GameState.player_node):
		var lp := to_local(GameState.player_node.global_position)
		if absf(lp.x) < 1.35 and lp.z > 0.45 and lp.z < 5.0 and absf(lp.y) < 2.2:
			return true
	for npc in get_tree().get_nodes_in_group("living_npc"):
		if npc is Node3D:
			var ln := to_local((npc as Node3D).global_position)
			if absf(ln.x) < 1.25 and ln.z > 0.45 and ln.z < 4.5 and absf(ln.y) < 2.2:
				return true
	return false

func _physics_process(delta: float) -> void:
	if _inspect_pause_timer > 0.0:
		_inspect_pause_timer = maxf(0.0, _inspect_pause_timer - delta)

	var target_spd := 0.0 if _is_forward_blocked() else speed
	_cur_speed = lerpf(_cur_speed, target_spd, 4.5 * delta)

	if _cur_speed > 0.01:
		var prev_x := position.x
		var prev_z := position.z
		position.z += _dir * _cur_speed * delta
		if position.z < z_end:
			position.z = z_start
			prev_z = position.z - _dir * _cur_speed * delta
		position.x = _road_x(position.z)
		var par := get_parent()
		if par and par.has_method("_terrain_height"):
			position.y = float(par.call("_terrain_height", position.x, position.z))
		var dx := position.x - prev_x
		var dz := position.z - prev_z
		if Vector2(dx, dz).length_squared() > 1e-6:
			# Front yoke is +Z local, so face velocity vector directly!
			rotation.y = lerp_angle(rotation.y, atan2(dx, dz), 6.0 * delta)

	var spin := (_cur_speed / 0.704) * delta
	if _wheel_l:
		_wheel_l.rotation.x += spin
	if _wheel_r:
		# Right wheel rotated 180° around Y so spin sign negates around local X
		_wheel_r.rotation.x -= spin

	if is_instance_valid(_creak_audio) and DisplayServer.get_name() != "headless":
		var norm := clampf(_cur_speed / maxf(speed, 0.1), 0.0, 1.0)
		_creak_audio.volume_db = lerpf(-34.0, -4.5, norm)
		_creak_audio.pitch_scale = lerpf(0.84, 1.04, norm)
