extends Node3D
## Interactive timber sparring post for basic sword combat practice in Mission 001.

var _shake_timer: float = 0.0
var _base_rot := Vector3.ZERO
var hit_count: int = 0

func _ready() -> void:
	add_to_group("combat_target")
	_base_rot = rotation
	var packed := load("res://assets/models/training_post.glb") as PackedScene
	if packed:
		add_child(packed.instantiate())
	var sb := StaticBody3D.new()
	sb.collision_layer = 1
	sb.position = Vector3(0.0, 0.85, 0.0)
	var cs := CollisionShape3D.new()
	var cy := CylinderShape3D.new()
	cy.radius = 0.24
	cy.height = 1.70
	cs.shape = cy
	sb.add_child(cs)
	add_child(sb)

func on_hit() -> void:
	hit_count += 1
	_shake_timer = 0.32
	if is_instance_valid(AudioManager):
		AudioManager.play_sword_impact()
	GameState.register_training_hit()
	GameState.toast_requested.emit("வாள் தாக்கம்! / Strike #%d" % hit_count)

func _process(delta: float) -> void:
	if _shake_timer > 0.0:
		_shake_timer -= delta
		rotation.z = _base_rot.z + sin(_shake_timer * 48.0) * 0.22 * (_shake_timer / 0.32)
	else:
		rotation.z = _base_rot.z
