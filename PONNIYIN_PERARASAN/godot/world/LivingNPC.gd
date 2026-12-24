extends Node3D
## Living-world NPC with scheduled patrol paths, idle task gesture, conversation turn,
## and distance-based animation culling (for PC & Android efficiency).

@export var npc_name: String = "Villager"
@export var model_path: String = "res://assets/models/npc_villager_a.glb"
@export var waypoints: Array[Vector3] = []
@export var walk_speed: float = 1.45
@export var task_wait: float = 3.2

var _idx: int = 0
var _wait: float = 0.0
var _anim_player: AnimationPlayer = null
var _model_root: Node3D = null
var _cur_anim: String = ""
var _paused_for_talk: bool = false

func _ready() -> void:
	if ResourceLoader.exists(model_path):
		_model_root = (load(model_path) as PackedScene).instantiate() as Node3D
		add_child(_model_root)
		_anim_player = _find_ap(_model_root)
		if _anim_player:
			for n in _anim_player.get_animation_list():
				var lo := n.to_lower()
				if lo == "idle" or lo == "walk":
					_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
			_play("Idle")

func _find_ap(n: Node) -> AnimationPlayer:
	if n is AnimationPlayer:
		return n
	for c in n.get_children():
		var r := _find_ap(c)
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

func set_talking(talking: bool) -> void:
	_paused_for_talk = talking
	if talking:
		_play("Interact")
	else:
		_play("Idle")

func _process(delta: float) -> void:
	# Distance-based animation culling
	if is_instance_valid(GameState.player_node):
		var d := global_position.distance_to(GameState.player_node.global_position)
		if _anim_player:
			_anim_player.active = (d < 52.0)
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
