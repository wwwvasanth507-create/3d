extends Node
## Skippable V3 multi-angle CinematicDirector for Mission 001 (காவிரியின் மைந்தன்).
## Synchronizes every dialogue shot with actual decoded AI voice duration,
## switches speaker lip-sync roles (Speak vs Listen), and transitions original music cleanly.

signal cinematic_started(kind: String)
signal cinematic_finished(kind: String)

var _cam: Camera3D = null
var _hud: Node = null
var _mode: String = ""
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
	_cam.far = 520.0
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
		elif event.physical_keycode == KEY_E and _mode == "dialogue":
			advance_shot()
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _mode == "dialogue":
		advance_shot()
		get_viewport().set_input_as_handled()

func advance_shot() -> void:
	if _mode == "" or _shots.is_empty():
		return
	if is_instance_valid(AudioManager):
		AudioManager.stop_dialogue()
	_shot_idx += 1
	_t = 0.0
	if _shot_idx >= _shots.size():
		_finish()
	else:
		_enter_shot(_shot_idx)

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
	if is_instance_valid(AudioManager):
		AudioManager.play_music("royal_entry", 0.9)

	var p := player.global_position
	_shots = [
		{
			"dur": 4.2,
			"pos_a": Vector3(3.6, 5.0, 36.0),
			"pos_b": Vector3(-1.6, 3.6, 26.5),
			"look_a": Vector3(0.0, 2.2, -16.0),
			"look_b": Vector3(0.0, 2.0, -8.0),
			"fov": 52.0,
			"line": "",
			"speaker": "none",
			"title": false,
		},
		{
			"dur": 3.4,
			"pos_a": Vector3(-1.6, 3.6, 26.5),
			"pos_b": p + Vector3(0.0, 2.45, 4.1),
			"look_a": Vector3(0.0, 2.0, -8.0),
			"look_b": p + Vector3(0.0, 1.48, -1.8),
			"fov": 54.0,
			"line": "",
			"speaker": "none",
			"title": true,
		},
	]
	_cam.current = true
	_apply_shot_pose(0, 0.0)
	cinematic_started.emit("intro")

func _shot_dur_for(line_id: String, fallback: float) -> float:
	if is_instance_valid(AudioManager):
		var d: float = AudioManager.get_voice_duration(line_id)
		if d > 0.4:
			return d + 0.55
	return fallback

func play_npc_dialogue(player: CharacterBody3D, npc_node: Node3D, lines_arr: Array, music_cue: String = "story_emotional", on_done: Callable = Callable()) -> void:
	if not is_instance_valid(player) or not is_instance_valid(npc_node):
		if on_done.is_valid():
			on_done.call()
		return
	if _mode != "":
		skip_active()
	_player = player
	_captain = npc_node
	_on_done = on_done
	_mode = "dialogue"
	_shot_idx = 0
	_t = 0.0

	_player.set_cinematic_lock(true)
	_player.face_point(_captain.global_position)
	if _captain.has_method("face_point"):
		_captain.face_point(_player.global_position)
	if is_instance_valid(AudioManager) and music_cue != "":
		AudioManager.play_music(music_cue, 1.1)

	var pp := _player.global_position
	var cp := _captain.global_position
	var mid := (pp + cp) * 0.5 + Vector3(0.0, 1.46, 0.0)
	var axis := cp - pp; axis.y = 0.0
	if axis.length() < 0.05:
		axis = Vector3(0, 0, -1)
	var fwd := axis.normalized()
	var right := fwd.cross(Vector3.UP).normalized()
	var dist_pair := maxf(3.8, axis.length() * 1.15 + 1.8)

	_shots = []
	for i in range(lines_arr.size()):
		var item: Dictionary = lines_arr[i]
		var lid: String = str(item.get("line", ""))
		var spk: String = str(item.get("speaker", "captain"))
		var d: float = _shot_dur_for(lid, 5.0)
		if i == 0 and lines_arr.size() >= 2:
			_shots.append({
				"dur": d,
				"pos_a": mid + right * dist_pair + Vector3(0.0, 0.42, 0.0),
				"pos_b": mid + right * (dist_pair - 0.55) + Vector3(0.0, 0.34, 0.0),
				"look_a": mid, "look_b": mid, "fov": 50.0, "line": lid, "speaker": spk, "title": false,
			})
		elif spk == "player":
			_shots.append({
				"dur": d,
				"pos_a": cp + fwd * 1.15 - right * 0.96 + Vector3(0.0, 1.66, 0.0),
				"pos_b": cp + fwd * 0.95 - right * 0.88 + Vector3(0.0, 1.64, 0.0),
				"look_a": pp + Vector3(0.0, 1.54, 0.0), "look_b": pp + Vector3(0.0, 1.56, 0.0),
				"fov": 44.0, "line": lid, "speaker": "player", "title": false,
			})
		else:
			_shots.append({
				"dur": d,
				"pos_a": pp - fwd * 1.15 + right * 0.65 + Vector3(0.0, 1.66, 0.0),
				"pos_b": pp - fwd * 0.95 + right * 0.60 + Vector3(0.0, 1.64, 0.0),
				"look_a": cp + Vector3(0.0, 1.52, 0.0), "look_b": cp + Vector3(0.0, 1.52, 0.0),
				"fov": 44.0, "line": lid, "speaker": "captain", "title": false,
			})
	_shots.append({
		"dur": 0.85,
		"pos_a": mid + right * 2.8 + Vector3(0.0, 0.6, 0.0),
		"pos_b": pp - fwd * 3.8 + Vector3(0.0, 2.35, 0.0),
		"look_a": mid, "look_b": pp + Vector3(0.0, 1.5, 0.0),
		"fov": 54.0, "line": "", "speaker": "none", "title": false,
	})
	_cam.current = true
	_enter_shot(0)
	cinematic_started.emit("dialogue")

func play_captain_dialogue(player: CharacterBody3D, captain_node: Node3D, on_done: Callable = Callable()) -> void:
	play_npc_dialogue(player, captain_node, [
		{"line": "veerapandi_1", "speaker": "captain"},
		{"line": "rajaraja_1", "speaker": "player"},
		{"line": "veerapandi_2", "speaker": "captain"},
	], "story_emotional", on_done)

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
	var spk := str(s.get("speaker", "none"))
	if is_instance_valid(_player) and _player.has_method("set_dialogue_role"):
		_player.set_dialogue_role("speak" if spk == "player" else ("listen" if spk == "captain" else "none"))
	if is_instance_valid(_captain) and _captain.has_method("set_talking"):
		_captain.set_talking(spk != "none", spk == "captain")
	var line_id := str(s.get("line", ""))
	if line_id != "":
		SubtitleManager.show_line(line_id, float(s["dur"]))
	if bool(s.get("title", false)) and is_instance_valid(_hud) and _hud.has_method("show_mission_title"):
		_hud.show_mission_title("காவிரியின் மைந்தன்", "THE SON OF KAVERI")

func _apply_shot_pose(idx: int, alpha: float) -> void:
	var s := _shots[idx]
	var smooth := alpha * alpha * (3.0 - 2.0 * alpha)
	var desired_pos := (s["pos_a"] as Vector3).lerp(s["pos_b"] as Vector3, smooth)
	var look_pt := (s["look_a"] as Vector3).lerp(s["look_b"] as Vector3, smooth)
	# Raycast clamp prevents cutscene cameras from clipping behind houses, trees, or walls!
	var world3d := _cam.get_world_3d()
	if world3d:
		var q := PhysicsRayQueryParameters3D.create(look_pt, desired_pos, 1)
		var hit := world3d.direct_space_state.intersect_ray(q)
		if not hit.is_empty():
			var hp: Vector3 = hit["position"]
			desired_pos = look_pt.lerp(hp, 0.86)
	_cam.global_position = desired_pos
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
	if finished_mode in ["captain", "dialogue", "intro"]:
		SubtitleManager.clear_subtitle()
		if is_instance_valid(AudioManager):
			AudioManager.play_music("night_music" if QualityManager.current_time_preset == "Night" else "village_exploration", 1.3)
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
	var line_id := str(s.get("line", ""))
	# Never advance to next dialogue shot before spoken voice line finishes playing!
	var waiting_voice := (line_id != "" and is_instance_valid(AudioManager) and AudioManager.is_dialogue_playing() and _t < dur + 3.0)
	var alpha := clampf(_t / dur, 0.0, 1.0)
	_apply_shot_pose(_shot_idx, alpha)
	if _t >= dur and not waiting_voice:
		_shot_idx += 1
		_t = 0.0
		if _shot_idx >= _shots.size():
			_finish()
		else:
			_enter_shot(_shot_idx)
