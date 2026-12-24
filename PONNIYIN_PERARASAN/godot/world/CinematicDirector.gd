extends Node
## Skippable multi-angle CinematicDirector for Mission 001 (காவிரியின் மைந்தன்).
## - Scene 01/02: Establishing wide street dolly -> reveal behind Rajaraja + subtle mission title.
## - Scene 05: 4-shot Captain Veerapandi conversation (Establishing -> OTS -> Reverse OTS -> Return).
## Skippable anytime via Space / Enter with guaranteed camera & player unlock restoration.

signal cinematic_started(kind: String)
signal cinematic_finished(kind: String)

var _cam: Camera3D = null
var _hud: Node = null
var _mode: String = "" # "", "intro", "captain"
var _shot_idx: int = 0
var _t: float = 0.0
var _shots: Array[Dictionary] = []
var _player: CharacterBody3D = null
var _captain: Node3D = null
var _on_done: Callable = Callable()

func _ready() -> void:
	_cam = Camera3D.new()
	_cam.name = "CinematicCamera"
	_cam.fov = 50.0
	_cam.near = 0.1
	_cam.far = 450.0
	_cam.current = false
	add_child(_cam)

func set_hud(hud_node: Node) -> void:
	_hud = hud_node

func is_playing() -> bool:
	return _mode != ""

func get_mode() -> String:
	return _mode

func _unhandled_input(event: InputEvent) -> void:
	if _mode == "" or get_tree().paused:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_SPACE or event.physical_keycode == KEY_ENTER or event.physical_keycode == KEY_KP_ENTER:
			skip_active()
			get_viewport().set_input_as_handled()

func play_intro_sequence(player: CharacterBody3D) -> void:
	if not is_instance_valid(player):
		return
	_player = player
	_captain = null
	_on_done = Callable()
	_mode = "intro"
	_shot_idx = 0
	_t = 0.0
	_player.set_cinematic_lock(true)

	# Scene 01 (wide village establishing dolly) -> Scene 02 (reveal behind Rajaraja)
	var p := player.global_position
	_shots = [
		{
			"dur": 4.2,
			"pos_a": Vector3(3.8, 5.2, 37.0),
			"pos_b": Vector3(-1.8, 3.6, 26.5),
			"look_a": Vector3(0.0, 2.2, -16.0),
			"look_b": Vector3(0.0, 2.0, -8.0),
			"fov": 52.0,
			"line": "",
			"title": false,
		},
		{
			"dur": 3.4,
			"pos_a": Vector3(-1.8, 3.6, 26.5),
			"pos_b": p + Vector3(0.0, 2.45, 4.1),
			"look_a": Vector3(0.0, 2.0, -8.0),
			"look_b": p + Vector3(0.0, 1.48, -1.8),
			"fov": 54.0,
			"line": "",
			"title": true,
		},
	]
	_cam.current = true
	_apply_shot_pose(0, 0.0)
	cinematic_started.emit("intro")

func play_captain_dialogue(player: CharacterBody3D, captain_node: Node3D, on_done: Callable = Callable()) -> void:
	if not is_instance_valid(player) or not is_instance_valid(captain_node):
		if on_done.is_valid():
			on_done.call()
		return
	if _mode != "":
		skip_active()
	_player = player
	_captain = captain_node
	_on_done = on_done
	_mode = "captain"
	_shot_idx = 0
	_t = 0.0

	_player.set_cinematic_lock(true)
	_player.face_point(_captain.global_position)
	_player.play_gesture("Interact", 0.22)
	if _captain.has_method("set_talking"):
		_captain.set_talking(true)
	if _captain.has_method("face_point"):
		_captain.face_point(_player.global_position)
	else:
		var d := _player.global_position - _captain.global_position
		_captain.rotation.y = atan2(d.x, d.z)

	var pp := _player.global_position
	var cp := _captain.global_position
	var mid := (pp + cp) * 0.5 + Vector3(0.0, 1.45, 0.0)
	var axis := (cp - pp)
	axis.y = 0.0
	if axis.length() < 0.05:
		axis = Vector3(0, 0, -1)
	var fwd := axis.normalized()
	var right := fwd.cross(Vector3.UP).normalized()

	# 4-shot cinematic coverage matching the 3 exact screenplay lines
	_shots = [
		{
			# Shot 1: Establishing two-shot (Veerapandi speaks line 1)
			"dur": 5.2,
			"pos_a": mid + right * 3.8 + Vector3(0.0, 0.45, 0.0),
			"pos_b": mid + right * 3.2 + Vector3(0.0, 0.35, 0.0),
			"look_a": mid,
			"look_b": mid,
			"fov": 48.0,
			"line": "veerapandi_1",
			"title": false,
		},
		{
			# Shot 2: Over-the-shoulder Captain -> Rajaraja (Rajaraja speaks line 1)
			"dur": 4.8,
			"pos_a": cp + fwd * 1.15 - right * 0.65 + Vector3(0.0, 1.68, 0.0),
			"pos_b": cp + fwd * 0.95 - right * 0.60 + Vector3(0.0, 1.65, 0.0),
			"look_a": pp + Vector3(0.0, 1.52, 0.0),
			"look_b": pp + Vector3(0.0, 1.54, 0.0),
			"fov": 44.0,
			"line": "rajaraja_1",
			"title": false,
		},
		{
			# Shot 3: Reverse over-the-shoulder Rajaraja -> Captain (Veerapandi speaks line 2)
			"dur": 4.2,
			"pos_a": pp - fwd * 1.15 + right * 0.65 + Vector3(0.0, 1.68, 0.0),
			"pos_b": pp - fwd * 0.95 + right * 0.60 + Vector3(0.0, 1.65, 0.0),
			"look_a": cp + Vector3(0.0, 1.50, 0.0),
			"look_b": cp + Vector3(0.0, 1.50, 0.0),
			"fov": 44.0,
			"line": "veerapandi_2",
			"title": false,
		},
		{
			# Shot 4: Gentle pull-back beat returning smoothly to player framing
			"dur": 0.85,
			"pos_a": mid + right * 2.8 + Vector3(0.0, 0.6, 0.0),
			"pos_b": pp - fwd * 3.8 + Vector3(0.0, 2.35, 0.0),
			"look_a": mid,
			"look_b": pp + Vector3(0.0, 1.5, 0.0),
			"fov": 54.0,
			"line": "",
			"title": false,
		},
	]
	_cam.current = true
	_enter_shot(0)
	cinematic_started.emit("captain")

func jump_to_shot(idx: int, alpha: float = 0.5) -> void:
	if idx >= 0 and idx < _shots.size():
		_shot_idx = idx
		_t = float(_shots[idx]["dur"]) * clampf(alpha, 0.0, 1.0)
		_enter_shot(idx)
		_apply_shot_pose(idx, clampf(alpha, 0.0, 1.0))

func skip_active() -> void:
	if _mode == "":
		return
	_finish()

func _enter_shot(idx: int) -> void:
	var s := _shots[idx]
	_apply_shot_pose(idx, 0.0)
	var line_id := str(s.get("line", ""))
	if line_id != "":
		SubtitleManager.show_line(line_id, float(s["dur"]) + 0.3)
	if bool(s.get("title", false)) and is_instance_valid(_hud) and _hud.has_method("show_mission_title"):
		_hud.show_mission_title("காவிரியின் மைந்தன்", "THE SON OF KAVERI")

func _apply_shot_pose(idx: int, alpha: float) -> void:
	var s := _shots[idx]
	var smooth := alpha * alpha * (3.0 - 2.0 * alpha)
	_cam.global_position = (s["pos_a"] as Vector3).lerp(s["pos_b"] as Vector3, smooth)
	var look_pt := (s["look_a"] as Vector3).lerp(s["look_b"] as Vector3, smooth)
	_cam.fov = lerpf(_cam.fov, float(s["fov"]), 0.25 if alpha > 0.0 else 1.0)
	_cam.look_at(look_pt, Vector3.UP)

func _finish() -> void:
	var finished_mode := _mode
	var cb := _on_done
	_mode = ""
	_shots.clear()
	_on_done = Callable()
	if is_instance_valid(_captain) and _captain.has_method("set_talking"):
		_captain.set_talking(false)
	if finished_mode == "captain":
		SubtitleManager.clear_subtitle()
	_cam.current = false
	if is_instance_valid(_player):
		_player.set_cinematic_lock(false)
		_player.activate_camera()
	if cb.is_valid():
		cb.call()
	cinematic_finished.emit(finished_mode)

func _process(delta: float) -> void:
	if _mode == "" or _shots.is_empty():
		return
	var s := _shots[_shot_idx]
	_t += delta
	var dur := maxf(0.1, float(s["dur"]))
	var alpha := clampf(_t / dur, 0.0, 1.0)
	_apply_shot_pose(_shot_idx, alpha)
	if _t >= dur:
		_shot_idx += 1
		_t = 0.0
		if _shot_idx >= _shots.size():
			_finish()
		else:
			_enter_shot(_shot_idx)
