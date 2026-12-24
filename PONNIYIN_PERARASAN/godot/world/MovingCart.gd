extends Node3D
## Living-world wooden bullock cart rolling smoothly along the village avenue with spinning wheels.

@export var z_start: float = 34.0
@export var z_end: float = -34.0
@export var x_lane: float = 3.2
@export var speed: float = 1.15

var _wheel_l: Node3D = null
var _wheel_r: Node3D = null
var _dir: float = -1.0

func _ready() -> void:
	if ResourceLoader.exists("res://assets/models/bullock_cart_frame.glb"):
		add_child((load("res://assets/models/bullock_cart_frame.glb") as PackedScene).instantiate())
	if ResourceLoader.exists("res://assets/models/bullock_cart_wheel.glb"):
		var wp := load("res://assets/models/bullock_cart_wheel.glb") as PackedScene
		_wheel_l = wp.instantiate() as Node3D
		_wheel_l.position = Vector3(-0.96, 0.62, -0.10)
		add_child(_wheel_l)
		_wheel_r = wp.instantiate() as Node3D
		_wheel_r.position = Vector3(0.96, 0.62, -0.10)
		add_child(_wheel_r)
	position = Vector3(x_lane, 0.0, z_start)

func _process(delta: float) -> void:
	position.z += _dir * speed * delta
	# Gentle curve hugging the earthen road
	position.x = x_lane + sin(position.z * 0.035) * 1.1
	var spin := (speed / 0.62) * delta
	if _wheel_l: _wheel_l.rotation.x += spin
	if _wheel_r: _wheel_r.rotation.x += spin
	if position.z < z_end:
		position.z = z_start
