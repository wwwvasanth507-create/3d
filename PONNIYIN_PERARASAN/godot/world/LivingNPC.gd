extends CharacterBody3D
## Living-world V7 Chola NPC:
## - Physical CharacterBody3D navigation & obstacle/player avoidance steering (never walks through buildings, carts, or hero!)
## - Morning / Daytime / Evening schedules synchronized with QualityManager.time_changed
## - Role behaviours: farmer tending ("FarmWork"), merchant selling ("Speak"), basket/worker carrying ("CarryHold"), guard patrolling
## - Distance-based animation & visibility optimization for RTX 4050 PC & Android

@export var npc_name: String = "Villager"
@export var npc_role: String = "villager" # farmer, merchant, guard, water_carrier, basket_carrier, worker, villager, elder
@export var model_path: String = "res://assets/models/npc_villager_a.glb"
@export var carry_prop_path: String = ""
@export var waypoints: Array[Vector3] = []
@export var schedule_morning: Array[Vector3] = []
@export var schedule_day: Array[Vector3] = []
@export var schedule_evening: Array[Vector3] = []
@export var walk_speed: float = 1.45
@export var task_wait: float = 3.2

var _idx: int = 0
var _wait: float = 0.0
var _anim_player: AnimationPlayer = null
var _skel: Skeleton3D = null
var _jaw_idx: int = -1
var _model_root: Node3D = null
var _carry_node: Node3D = null
var _cur_anim: String = ""
var _paused_for_talk: bool = false
var _is_speaker: bool = false
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)
var _steer_sign: float = 1.0
var _stuck_t: float = 0.0
var _last_pos: Vector3 = Vector3.ZERO

func _ready() -> void:
	collision_layer = 4
	collision_mask = 1 | 2 | 4
	floor_snap_length = 0.32
	add_to_group("living_npc")

	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.28
	cap.height = 1.72
	cs.shape = cap
	cs.position = Vector3(0.0, 0.86, 0.0)
	add_child(cs)

	var use_lod1: bool = (QualityManager.current_preset == "LOW" or OS.has_feature("android"))
	var lod_p := model_path.replace(".glb", "_lod1.glb")
	var target_p := lod_p if (use_lod1 and ResourceLoader.exists(lod_p)) else model_path
	if ResourceLoader.exists(target_p):
		_model_root = (load(target_p) as PackedScene).instantiate() as Node3D
		add_child(_model_root)
		_anim_player = _find_class(_model_root, "AnimationPlayer") as AnimationPlayer
		_skel = _find_class(_model_root, "Skeleton3D") as Skeleton3D
		_jaw_idx = _skel.find_bone("Jaw") if _skel else -1
		_enhance_npc_materials(_model_root)
		if _anim_player:
			for n in _anim_player.get_animation_list():
				var lo := n.to_lower()
				if lo in ["idle", "walk", "speak", "listen", "farmwork", "carryhold"]:
					_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
			_play(_idle_anim_for_role())

	if carry_prop_path != "" and ResourceLoader.exists(carry_prop_path):
		_carry_node = (load(carry_prop_path) as PackedScene).instantiate() as Node3D
		_carry_node.position = Vector3(0.0, 0.98, 0.42)
		_carry_node.scale = Vector3.ONE * 0.68
		add_child(_carry_node)

	if is_instance_valid(QualityManager) and QualityManager.has_signal("time_changed"):
		QualityManager.time_changed.connect(_on_time_changed)
	_apply_schedule_for_time(QualityManager.current_time_preset if is_instance_valid(QualityManager) else "Golden Evening")
	_last_pos = global_position

func _on_time_changed(tp: String) -> void:
	_apply_schedule_for_time(tp)

func _apply_schedule_for_time(tp: String) -> void:
	var chosen: Array[Vector3] = []
	if tp == "Early Morning" and not schedule_morning.is_empty():
		chosen = schedule_morning
	elif tp == "Bright Daytime" and not schedule_day.is_empty():
		chosen = schedule_day
	elif tp in ["Golden Evening", "Sunset", "Night"] and not schedule_evening.is_empty():
		chosen = schedule_evening
	if not chosen.is_empty():
		waypoints = chosen
		_idx = _idx % waypoints.size()

func get_active_waypoints() -> Array[Vector3]:
	return waypoints

func _idle_anim_for_role() -> String:
	if npc_role == "farmer":
		return "FarmWork"
	elif npc_role == "merchant":
		return "Speak"
	elif npc_role in ["basket_carrier", "worker"] and carry_prop_path != "":
		return "CarryHold"
	return "Idle"

func _walk_anim_for_role() -> String:
	if npc_role in ["basket_carrier", "worker"] and carry_prop_path != "":
		return "CarryHold"
	return "Walk"

func _enhance_npc_materials(node: Node) -> void:
	var mi := node as MeshInstance3D
	if mi and mi.mesh:
		for si in range(mi.mesh.get_surface_count()):
			var mat: Material = mi.mesh.surface_get_material(si)
			if mat is StandardMaterial3D:
				var smat := mat as StandardMaterial3D
				var mn: String = smat.resource_name.to_lower()
				if mn.contains("skinv5"):
					smat.subsurf_scatter_enabled = true
					smat.subsurf_scatter_strength = 0.30
					smat.subsurf_scatter_skin_mode = true
					smat.roughness = 0.68
					smat.metallic_specular = 0.32
				elif mn.contains("eye") or mi.name.to_lower().contains("high-poly"):
					smat.clearcoat_enabled = true
					smat.clearcoat = 0.88
					smat.clearcoat_roughness = 0.05
				elif mn.contains("veshtiv5") or mn.contains("silkv5"):
					smat.rim_enabled = true
					smat.rim = 0.24
	for c in node.get_children():
		_enhance_npc_materials(c)

func _find_class(n: Node, cls: String) -> Node:
	if n.get_class() == cls:
		return n
	for c in n.get_children():
		var r := _find_class(c, cls)
		if r:
			return r
	return null

func _play(nm: String) -> void:
	if not _anim_player:
		return
	for n in _anim_player.get_animation_list():
		if n.to_lower() == nm.to_lower():
			if _cur_anim != n:
				_cur_anim = n
				_anim_player.play(n, 0.22)
			return
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(nm.to_lower()):
			if _cur_anim != n:
				_cur_anim = n
				_anim_player.play(n, 0.22)
			return

func face_point(world_pos: Vector3) -> void:
	var dir := world_pos - global_position
	if Vector2(dir.x, dir.z).length() > 0.05:
		rotation.y = atan2(dir.x, dir.z)

func set_talking(talking: bool, is_speaker: bool = true) -> void:
	_paused_for_talk = talking
	_is_speaker = talking and is_speaker
	if not talking:
		if _skel and _jaw_idx >= 0:
			_skel.set_bone_pose_rotation(_jaw_idx, Quaternion.IDENTITY)
		_play(_idle_anim_for_role())
	elif is_speaker:
		_play("Speak")
	else:
		if _skel and _jaw_idx >= 0:
			_skel.set_bone_pose_rotation(_jaw_idx, Quaternion.IDENTITY)
		_play("Listen")

func _steer_direction(base_dir: Vector3) -> Vector3:
	var d := base_dir.normalized()
	var w3d := get_world_3d()
	if w3d:
		var sp := w3d.direct_space_state
		var orig := global_position + Vector3(0.0, 0.9, 0.0)
		var q_f := PhysicsRayQueryParameters3D.create(orig, orig + d * 1.45, 1)
		q_f.exclude = [get_rid()]
		if not sp.intersect_ray(q_f).is_empty():
			var perp := Vector3(-d.z, 0.0, d.x) * _steer_sign
			d = (d * 0.35 + perp * 0.95).normalized()
	if is_instance_valid(GameState.player_node):
		var away := global_position - GameState.player_node.global_position
		away.y = 0.0
		if away.length() < 1.35 and away.length() > 0.01:
			d = (d + away.normalized() * 1.1).normalized()
	return d

func _process(delta: float) -> void:
	if is_instance_valid(_carry_node):
		_carry_node.position = Vector3(0.0, 0.98, 0.42)
	if is_instance_valid(GameState.player_node):
		var dist := global_position.distance_to(GameState.player_node.global_position)
		if _anim_player:
			_anim_player.active = (dist < 48.0)
		visible = (dist < 105.0)
	if _is_speaker and _skel and _jaw_idx >= 0:
		var e: float = AudioManager.get_dialogue_energy()
		_skel.set_bone_pose_rotation(_jaw_idx, Quaternion(Vector3.RIGHT, e * 0.28))

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= _gravity * delta
	elif velocity.y < 0.0:
		velocity.y = -0.15

	if _paused_for_talk or waypoints.size() < 2:
		velocity.x = 0.0
		velocity.z = 0.0
		move_and_slide()
		if not _paused_for_talk:
			_play(_idle_anim_for_role())
		return

	if _wait > 0.0:
		_wait -= delta
		velocity.x = 0.0
		velocity.z = 0.0
		move_and_slide()
		_play(_idle_anim_for_role())
		return

	var tgt := waypoints[_idx]
	var delta_v := Vector3(tgt.x - global_position.x, 0.0, tgt.z - global_position.z)
	if delta_v.length() < 0.65:
		_idx = (_idx + 1) % waypoints.size()
		_wait = task_wait
		_stuck_t = 0.0
		velocity.x = 0.0
		velocity.z = 0.0
		move_and_slide()
		_play(_idle_anim_for_role())
		return

	var dir := _steer_direction(delta_v)
	velocity.x = lerpf(velocity.x, dir.x * walk_speed, 8.0 * delta)
	velocity.z = lerpf(velocity.z, dir.z * walk_speed, 8.0 * delta)
	move_and_slide()

	if Vector2(global_position.x - _last_pos.x, global_position.z - _last_pos.z).length() < 0.005 * delta:
		_stuck_t += delta
		if _stuck_t > 2.0:
			_steer_sign *= -1.0
			_idx = (_idx + 1) % waypoints.size()
			_stuck_t = 0.0
	else:
		_stuck_t = 0.0
	_last_pos = global_position

	if Vector2(velocity.x, velocity.z).length() > 0.15:
		rotation.y = lerp_angle(rotation.y, atan2(velocity.x, velocity.z), 5.0 * delta)
	_play(_walk_anim_for_role())
