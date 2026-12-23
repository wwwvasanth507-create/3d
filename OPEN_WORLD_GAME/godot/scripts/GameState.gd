extends Node

signal toast_requested(message: String)
signal state_loaded(data: Dictionary)
signal weather_changed(weather_name: String)
signal time_changed(hour: float)

const SAVE_PATH := "user://save_slot_1.json"

var player_node: Node3D = null
var vehicle_node: Node3D = null
var day_night_node: Node = null
var weather_node: Node = null

var health: float = 100.0
var max_health: float = 100.0
var stamina: float = 100.0
var max_stamina: float = 100.0
var cash: int = 250
var active_district: String = "Harborview Core"
var in_vehicle: bool = false
var current_weather: String = "Clear"
var time_of_day: float = 10.5
var touch_mode_override: bool = false

var virtual_move_vec: Vector2 = Vector2.ZERO
var virtual_look_delta: Vector2 = Vector2.ZERO
var virtual_sprint: bool = false
var virtual_jump_pressed: bool = false
var virtual_interact_pressed: bool = false

func notify(msg: String) -> void:
	toast_requested.emit(msg)

func serialize_state() -> Dictionary:
	var p_pos := Vector3.ZERO
	var p_yaw := 0.0
	if is_instance_valid(player_node):
		p_pos = player_node.global_position
		p_yaw = player_node.rotation.y
	var v_pos := Vector3.ZERO
	var v_yaw := 0.0
	if is_instance_valid(vehicle_node):
		v_pos = vehicle_node.global_position
		v_yaw = vehicle_node.rotation.y
	return {
		"version": 1,
		"player_pos": [p_pos.x, p_pos.y, p_pos.z],
		"player_yaw": p_yaw,
		"vehicle_pos": [v_pos.x, v_pos.y, v_pos.z],
		"vehicle_yaw": v_yaw,
		"time_of_day": time_of_day,
		"weather": current_weather,
		"health": health,
		"stamina": stamina,
		"cash": cash,
		"quality": QualityManager.current_preset,
	}

func save_game(path: String = SAVE_PATH) -> bool:
	var data := serialize_state()
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		notify("Save failed: cannot open file")
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	notify("Game saved")
	return true

func load_game(path: String = SAVE_PATH) -> bool:
	if not FileAccess.file_exists(path):
		notify("No save file found")
		return false
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		notify("Load failed")
		return false
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		notify("Corrupt save file")
		return false
	apply_state(parsed)
	state_loaded.emit(parsed)
	notify("Game loaded")
	return true

func apply_state(data: Dictionary) -> void:
	if data.has("health"):
		health = clampf(float(data["health"]), 0.0, max_health)
	if data.has("stamina"):
		stamina = clampf(float(data["stamina"]), 0.0, max_stamina)
	if data.has("cash"):
		cash = int(data["cash"])
	if data.has("time_of_day"):
		time_of_day = fposmod(float(data["time_of_day"]), 24.0)
		if is_instance_valid(day_night_node) and day_night_node.has_method("set_hour"):
			day_night_node.set_hour(time_of_day)
		time_changed.emit(time_of_day)
	if data.has("weather"):
		current_weather = str(data["weather"])
		if is_instance_valid(weather_node) and weather_node.has_method("set_weather_by_name"):
			weather_node.set_weather_by_name(current_weather)
		weather_changed.emit(current_weather)
	if data.has("quality"):
		QualityManager.apply_preset(str(data["quality"]))
	if data.has("player_pos") and is_instance_valid(player_node):
		var a = data["player_pos"]
		if typeof(a) == TYPE_ARRAY and a.size() == 3:
			player_node.global_position = Vector3(float(a[0]), float(a[1]), float(a[2]))
	if data.has("player_yaw") and is_instance_valid(player_node):
		player_node.rotation.y = float(data["player_yaw"])
	if data.has("vehicle_pos") and is_instance_valid(vehicle_node):
		var b = data["vehicle_pos"]
		if typeof(b) == TYPE_ARRAY and b.size() == 3:
			vehicle_node.global_position = Vector3(float(b[0]), float(b[1]), float(b[2]))
			if vehicle_node is RigidBody3D:
				vehicle_node.linear_velocity = Vector3.ZERO
				vehicle_node.angular_velocity = Vector3.ZERO
	if data.has("vehicle_yaw") and is_instance_valid(vehicle_node):
		vehicle_node.rotation = Vector3(0.0, float(data["vehicle_yaw"]), 0.0)
