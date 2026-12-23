extends SceneTree
## Deeper physics + Blender animation + vehicle driving integration test.

var _ticks := 0
var _main: Node = null
var _player: CharacterBody3D = null
var _car: VehicleBody3D = null
var _start_car_pos := Vector3.ZERO
var _start_player_pos := Vector3.ZERO
var _failed := false

func _fail(msg: String) -> void:
	printerr("[DEEP FAIL] " + msg)
	_failed = true

func _initialize() -> void:
	var packed := load("res://scenes/MainWorld.tscn") as PackedScene
	_main = packed.instantiate()
	root.add_child(_main)

func _physics_process(_delta: float) -> bool:
	_ticks += 1
	if _ticks == 10:
		_player = _main.get_node_or_null("Player") as CharacterBody3D
		_car = _main.get_node_or_null("MeridianGTCoupe") as VehicleBody3D
		if not _player or not _car:
			_fail("Missing player or car")
			quit(1)
			return true
		# Check Blender skeletal animation import
		var ap := _find_ap(_player)
		if ap == null:
			_fail("No AnimationPlayer found in player_character.glb")
		else:
			var anims := ap.get_animation_list()
			print("[DEEP] Player animations: " + str(anims))
			for expected in ["Idle", "Walk", "Run", "Jump"]:
				var found := false
				for a in anims:
					if a.to_lower().contains(expected.to_lower()):
						found = true
				if not found:
					_fail("Missing animation action in player_character.glb: " + expected)
		_start_player_pos = _player.global_position
		_start_car_pos = _car.global_position
		print("[DEEP] Start player pos: %s | grounded=%s" % [str(_start_player_pos), str(_player.is_on_floor())])
		print("[DEEP] Start car pos: %s" % str(_start_car_pos))
		# Drive car forward with virtual move vector
		_car.enter_vehicle(_player)
		var gs := root.get_node("GameState")
		gs.virtual_move_vec = Vector2(0.0, -1.0) # Full throttle forward
	if _ticks == 90:
		var gs := root.get_node("GameState")
		gs.virtual_move_vec = Vector2.ZERO
		var end_car_pos := _car.global_position
		var moved := end_car_pos.distance_to(_start_car_pos)
		var fwd_dot := (end_car_pos - _start_car_pos).dot(_car.global_transform.basis.z)
		print("[DEEP] After 80 ticks throttle: car moved %.2fm (fwd_dot=%.2f, speed=%.1f km/h, y=%.2f)" % [moved, fwd_dot, _car.get_speed_kmh(), end_car_pos.y])
		if moved < 1.5:
			_fail("Vehicle did not accelerate properly (moved %.2fm)" % moved)
		if end_car_pos.y < -1.0:
			_fail("Vehicle fell through world (y=%.2f)" % end_car_pos.y)
		if fwd_dot < 0.0:
			_fail("Vehicle drove BACKWARD instead of forward (fwd_dot=%.2f)" % fwd_dot)
		_car.exit_vehicle()
		if _failed:
			print("[DEEP] RESULT: FAILED")
			quit(1)
		else:
			print("[DEEP] RESULT: ALL PHYSICS & ANIMATION CHECKS PASSED")
			quit(0)
		return true
	return false

func _find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r := _find_ap(c)
		if r:
			return r
	return null
