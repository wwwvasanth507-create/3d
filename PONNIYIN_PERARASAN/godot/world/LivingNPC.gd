extends Node3D
## Living-world NPC V3: scheduled patrol paths, idle pauses, Speak/Listen gestures,
## real-time Jaw-bone lip-sync driven by AudioManager dialogue energy, and distance animation culling.

@export var npc_name: String = "Villager"
@export var model_path: String = "res://assets/models/npc_villager_a.glb"
@export var waypoints: Array[Vector3] = []
@export var walk_speed: float = 1.45
@export var task_wait: float = 3.2

var _idx: int = 0
var _wait: float = 0.0
var _anim_player: AnimationPlayer = null
var _skel: Skeleton3D = null
var _jaw_idx: int = -1
var _model_root: Node3D = null
var _cur_anim: String = ""
var _paused_for_talk: bool = false
var _is_speaker: bool = false

func _ready() -> void:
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
				if lo == "idle" or lo == "walk" or lo == "speak" or lo == "listen":
					_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
			_play("Idle")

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
		_play("Idle")
	elif is_speaker:
		_play("Speak")
	else:
		if _skel and _jaw_idx >= 0:
			_skel.set_bone_pose_rotation(_jaw_idx, Quaternion.IDENTITY)
		_play("Listen")

func _process(delta: float) -> void:
	if is_instance_valid(GameState.player_node):
		var d := global_position.distance_to(GameState.player_node.global_position)
		if _anim_player:
			_anim_player.active = (d < 56.0)
	if _is_speaker and _skel and _jaw_idx >= 0:
		var e: float = AudioManager.get_dialogue_energy()
		_skel.set_bone_pose_rotation(_jaw_idx, Quaternion(Vector3.RIGHT, e * 0.28))

	if _paused_for_talk or waypoints.size() < 2:
		return
	if _wait > 0.0:
		_wait -= delta
		_play("Idle")
		return
	var tgt := waypoints[_idx]
	var delta_v := Vector3(tgt.x - global_position.x, 0.0, tgt.z - global_position.z)
	if delta_v.length() < 0.6:
		_idx = (_idx + 1) % waypoints.size()
		_wait = task_wait
		_play("Idle")
		return
	var dir := delta_v.normalized()
	global_position += dir * walk_speed * delta
	rotation.y = lerp_angle(rotation.y, atan2(dir.x, dir.z), 4.5 * delta)
	_play("Walk")
