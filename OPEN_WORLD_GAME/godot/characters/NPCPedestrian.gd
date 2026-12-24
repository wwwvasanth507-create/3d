extends CharacterBody3D
## Sidewalk-patrolling NPC citizen with animation and greeting dialogue.

@export var npc_name: String = "Alex"
@export var model_asset: String = "res://assets/models/chola_guard.glb"
@export var walk_speed: float = 1.65
@export var patrol_points: Array[Vector3] = []
@export var lines: Array[String] = [
	"Nice weather in Harborview today!",
	"Watch out on the loop road if it starts raining.",
	"That red GT coupe handles the lakefront curves nicely.",
	"Cedar Ridge is just west across the avenue."
]

var _point_idx: int = 0
var _wait_timer: float = 0.0
var _line_idx: int = 0
var _anim_player: AnimationPlayer = null
var _model_root: Node3D = null
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 14.0)

func _ready() -> void:
	add_to_group("npc")
	collision_layer = 4
	collision_mask = 1 | 2 | 3
	_setup_visuals()

func _setup_visuals() -> void:
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.74
	cs.shape = cap
	cs.position = Vector3(0, 0.87, 0)
	add_child(cs)

	var model_path := model_asset
	if not ResourceLoader.exists(model_path):
		model_path = "res://assets/models/npc_character.glb"
	if ResourceLoader.exists(model_path):
		var packed := load(model_path) as PackedScene
		if packed:
			_model_root = packed.instantiate() as Node3D
			add_child(_model_root)
			_anim_player = _find_anim(_model_root)
			if _anim_player:
				for n in _anim_player.get_animation_list():
					var lower := n.to_lower()
					if lower.contains("idle") or lower.contains("walk"):
						_anim_player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
				_play("Walk")

func _find_anim(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r := _find_anim(c)
		if r:
			return r
	return null

func _play(target: String) -> void:
	if not _anim_player:
		return
	for n in _anim_player.get_animation_list():
		if n.to_lower().contains(target.to_lower()):
			if _anim_player.current_animation != n:
				_anim_player.play(n, 0.2)
			return

func greet() -> void:
	var msg := npc_name + ": \"" + lines[_line_idx % lines.size()] + "\""
	_line_idx += 1
	_wait_timer = 3.2
	GameState.notify(msg)
	if is_instance_valid(GameState.player_node) and _model_root:
		var dir := GameState.player_node.global_position - global_position
		_model_root.rotation.y = atan2(dir.x, dir.z)

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta
	if patrol_points.is_empty():
		_play("Idle")
		move_and_slide()
		return

	if _wait_timer > 0.0:
		_wait_timer -= delta
		velocity.x = 0.0
		velocity.z = 0.0
		_play("Idle")
		move_and_slide()
		return

	var target := patrol_points[_point_idx]
	var to_target := Vector3(target.x - global_position.x, 0.0, target.z - global_position.z)
	if to_target.length() < 0.7:
		_point_idx = (_point_idx + 1) % patrol_points.size()
		_wait_timer = 1.6
		return

	var dir := to_target.normalized()
	velocity.x = dir.x * walk_speed
	velocity.z = dir.z * walk_speed
	if _model_root:
		_model_root.rotation.y = lerp_angle(_model_root.rotation.y, atan2(dir.x, dir.z), 6.0 * delta)
	_play("Walk")
	move_and_slide()
