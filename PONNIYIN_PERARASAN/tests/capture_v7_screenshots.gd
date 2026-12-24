extends SceneTree
## V7 Visual Acceptance & RTX 4050 Performance Capture (1280x720 Vulkan Forward+).
## Captures all required V7 gameplay, cart, farmer, NPC, market & walking views into documentation/screenshots_v7/:
##  1. 01_player_beside_cart.png
##  2. 02_player_pushing_cart.png
##  3. 03_cart_front_view.png
##  4. 04_cart_side_view.png
##  5. 05_cart_back_view.png
##  6. 06_farmer_interaction_dialogue.png
##  7. 07_npcs_working_village.png
##  8. 08_village_market_activity.png
##  9. 09_player_walking_village.png

var _main: Node = null
var _cam: Camera3D = null
var _out_dir := "res://../documentation/screenshots_v7"
var _step := 0
var _wait := 0
var _fps_accum: Array[float] = []
var _last_us: int = 0
var _bench_preset := ""

func _initialize() -> void:
	var t0 := Time.get_ticks_usec()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(_out_dir))
	root.get_node("GameState").skip_intro_once = true
	var packed := load("res://scenes/MainVillage.tscn") as PackedScene
	_main = packed.instantiate()
	root.add_child(_main)
	print("[V7_LOAD] MainVillage scene instantiated in %.1f ms" % (float(Time.get_ticks_usec() - t0) / 1000.0))

	_cam = Camera3D.new()
	_cam.name = "CaptureCamV7"
	_cam.fov = 50.0
	_cam.near = 0.08
	_cam.far = 520.0
	_main.add_child(_cam)
	_last_us = Time.get_ticks_usec()
	_wait = 18

func _save_shot(filename: String) -> void:
	var img := root.get_texture().get_image()
	if img:
		img.save_png(ProjectSettings.globalize_path(_out_dir + "/" + filename))
		print("[CAPTURE V7] Saved %s (%dx%d)" % [filename, img.get_width(), img.get_height()])

func _pose_cam(pos: Vector3, look_at_pt: Vector3, fov_v: float = 50.0) -> void:
	_cam.fov = fov_v
	_cam.current = true
	_cam.global_position = pos
	_cam.look_at(look_at_pt, Vector3.UP)

func _report_perf(label: String) -> void:
	var avg_ms := 0.0
	if not _fps_accum.is_empty():
		for v in _fps_accum:
			avg_ms += v
		avg_ms /= float(_fps_accum.size())
	var fps := (1000.0 / avg_ms) if avg_ms > 0.01 else 0.0
	var vram := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0)
	var ram := Performance.get_monitor(Performance.MEMORY_STATIC) / (1024.0 * 1024.0)
	var dc := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	var prim := int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	print("[V7_PERF] preset=%s | avg_fps=%.1f | frame_ms=%.2f | vram_mb=%.1f | static_ram_mb=%.1f | draws=%d | prims=%d" % [
		label, fps, avg_ms, vram, ram, dc, prim
	])
	_fps_accum.clear()

func _process(_delta: float) -> bool:
	var now_us := Time.get_ticks_usec()
	var dt_ms := float(now_us - _last_us) / 1000.0
	_last_us = now_us

	if _bench_preset != "":
		if _wait > 0:
			_wait -= 1
			if _wait < 20:
				_fps_accum.append(dt_ms)
			return false
		_report_perf(_bench_preset)
		_bench_preset = ""

	if _wait > 0:
		_wait -= 1
		return false

	var qm := root.get_node("QualityManager")
	var player := _main.get_node("RajarajaPlayer") as CharacterBody3D
	var pcart := _main.get_node("ParkedBullockCart") as CharacterBody3D
	var farmer := _main.get_node("NPC_Farmer") as Node3D
	var cin := _main.get_node("CinematicDirector")
	var mcart := _main.get_node("MovingBullockCart") as Node3D
	var hud := _main.get_node("HUD")

	match _step:
		0:
			qm.apply_preset("HIGH")
			qm.apply_time_preset("Bright Daytime")
			player.set_cinematic_lock(true)
			var slot_side: Vector3 = pcart.get_side_stand_world()
			player.global_position = slot_side
			player.face_point(pcart.global_position)
			player.play_gesture("Idle", 0.0)
			_pose_cam(pcart.to_global(Vector3(3.4, 1.68, -2.8)), pcart.to_global(Vector3(0.4, 0.95, -0.2)), 50.0)
			_wait = 10
		1:
			_save_shot("01_player_beside_cart.png")
			player.set_cinematic_lock(false)
			player.enter_push_cart(pcart)
			player.play_gesture("PushCart", 0.0)
			_pose_cam(pcart.to_global(Vector3(2.4, 1.70, -3.3)), pcart.to_global(Vector3(0.0, 1.0, -0.3)), 48.0)
			_wait = 10
		2:
			_save_shot("02_player_pushing_cart.png")
			player.exit_push_cart()
			root.get_node("GameState").toast_requested.emit("")
			player.global_position = Vector3(-2.0, 0.0, 22.0)
			player.set_cinematic_lock(true)
			# Clear NPCs momentarily from immediate cart turnaround radius so 3-angle cart geometry is crystal clear
			for n_nm in ["NPC_Guard1", "NPC_BasketCarrier", "NPC_Worker"]:
				var npc_n := _main.get_node_or_null(n_nm) as Node3D
				if npc_n:
					npc_n.global_position = Vector3(2.0, 0.0, -28.0)
			# Front view of yoke, pole, iron-rimmed spoked wheels resting flush on earth
			_pose_cam(pcart.to_global(Vector3(1.25, 1.35, 5.0)), pcart.to_global(Vector3(0.0, 0.78, 0.4)), 46.0)
			_wait = 6
		3:
			_save_shot("03_cart_front_view.png")
			# Side view of arched woven canopy, spokes, brown jute sacks, ground contact
			_pose_cam(pcart.to_global(Vector3(3.8, 1.25, 0.25)), pcart.to_global(Vector3(0.0, 0.85, 0.2)), 46.0)
			_wait = 6
		4:
			_save_shot("04_cart_side_view.png")
			# Back view of push bar & cargo inside bed (clear open road behind!)
			_pose_cam(pcart.to_global(Vector3(0.95, 1.55, -3.6)), pcart.to_global(Vector3(0.0, 0.95, 0.2)), 48.0)
			_wait = 6
		5:
			_save_shot("05_cart_back_view.png")
			qm.apply_time_preset("Golden Evening")
			player.global_position = farmer.global_position + Vector3(-2.1, 0.0, 0.9)
			player.set_cinematic_lock(false)
			cin.play_npc_dialogue(player, farmer, [
				{"line": "villager_concern", "speaker": "captain"},
				{"line": "rajaraja_farmer_reply", "speaker": "player"},
				{"line": "farmer_daily_2", "speaker": "captain"},
			], "village_exploration")
			cin.jump_to_shot(1, 0.5)
			_cam.current = false
			_wait = 10
		6:
			_save_shot("06_farmer_interaction_dialogue.png")
			cin.skip_active()
			player.set_cinematic_lock(true)
			player.global_position = Vector3(-1.0, 0.0, 26.0)
			_pose_cam(Vector3(-0.2, 2.5, 15.5), Vector3(0.0, 1.1, -2.0), 54.0)
			_bench_preset = "HIGH"
			_wait = 24
		7:
			_save_shot("07_npcs_working_village.png")
			_pose_cam(Vector3(2.2, 2.6, 5.0), Vector3(8.0, 1.1, -8.5), 50.0)
			_wait = 8
		8:
			_save_shot("08_village_market_activity.png")
			qm.apply_time_preset("Bright Daytime")
			player.global_position = Vector3(-1.8, 0.0, 12.0)
			player.face_point(Vector3(-1.8, 0.0, -10.0))
			player.play_gesture("Walk", 0.0)
			_pose_cam(Vector3(-0.2, 1.85, 15.8), Vector3(-1.6, 1.15, 7.5), 52.0)
			_wait = 8
		9:
			_save_shot("09_player_walking_village.png")
			qm.apply_preset("MEDIUM")
			_bench_preset = "MEDIUM"
			_wait = 22
		10:
			qm.apply_preset("LOW")
			_bench_preset = "LOW"
			_wait = 22
		11:
			print("[CAPTURE V7] ALL 9 MANDATORY V7 SCREENSHOTS + 3 PRESET BENCHMARKS COMPLETE")
			quit(0)
			return true

	_step += 1
	return false
