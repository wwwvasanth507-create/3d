extends SceneTree
## Captures ALL 9 required Graphics V2 real RTX 4050 Vulkan Forward+ screenshots (1280x720)
## AND records live GPU performance metrics across HIGH / MEDIUM / LOW presets.

var _main: Node = null
var _cam: Camera3D = null
var _out_dir := "res://../documentation/screenshots_v2"
var _step := 0
var _wait := 0
var _fps_accum: Array[float] = []
var _last_us: int = 0
var _bench_preset := ""

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(_out_dir))
	root.get_node("GameState").skip_intro_once = true
	var packed := load("res://scenes/MainVillage.tscn") as PackedScene
	_main = packed.instantiate()
	root.add_child(_main)

	_cam = Camera3D.new()
	_cam.name = "CaptureCam"
	_cam.fov = 52.0
	_cam.near = 0.08
	_cam.far = 450.0
	_main.add_child(_cam)
	_last_us = Time.get_ticks_usec()
	_wait = 18

func _save_shot(filename: String) -> void:
	var img := root.get_texture().get_image()
	if img:
		var full := ProjectSettings.globalize_path(_out_dir + "/" + filename)
		img.save_png(full)
		print("[CAPTURE V2] Saved %s (%dx%d)" % [filename, img.get_width(), img.get_height()])

func _pose_cam(pos: Vector3, look_at_pt: Vector3, fov_v: float = 52.0) -> void:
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
	print("[V2_PERF] preset=%s | avg_fps=%.1f | frame_ms=%.2f | vram_mb=%.1f | static_ram_mb=%.1f | draws=%d | prims=%d" % [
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
	var cap := _main.get_node("NPC_Veerapandi") as Node3D
	var cin := _main.get_node("CinematicDirector")
	var sub := root.get_node("SubtitleManager")
	var pp := player.global_position

	match _step:
		0:
			# 01: Wide village establishing view (Late Afternoon default — balanced, natural!)
			qm.apply_preset("HIGH")
			qm.apply_time_preset("Late Afternoon")
			sub.clear_subtitle()
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		1:
			_save_shot("01_wide_village.png")
			# Start HIGH perf sampling from this exact wide village shot!
			_bench_preset = "HIGH"
			_wait = 28
		2:
			# 02: Rajaraja front close-up (Everyday Royal kesabandha bun + patta + bead necklaces!)
			player.face_point(pp + Vector3(0.0, 0.0, 4.0)) # Face +Z toward camera cleanly
			_pose_cam(pp + Vector3(0.28, 1.56, 2.25), pp + Vector3(0.0, 1.32, 0.0), 42.0)
			_wait = 8
		3:
			_save_shot("02_rajaraja_closeup.png")
			# 03: Rajaraja side profile view (showing bun silhouette, uttariya shawl, sword alignment)
			_pose_cam(pp + Vector3(2.55, 1.40, 0.35), pp + Vector3(0.0, 1.15, 0.0), 42.0)
			_wait = 8
		4:
			_save_shot("03_rajaraja_side_view.png")
			# 04: Temple Gopuram (3-tier Rajarajan Tiruvasal) vs soaring 13-tier Sri Vimana behind!
			_pose_cam(Vector3(16.0, 13.5, -22.0), Vector3(0.0, 14.5, -88.0), 56.0)
			_wait = 8
		5:
			_save_shot("04_temple_gopuram_vimana.png")
			# 05: Market living world (stalls, scale, cloth bundles, baskets, merchant, moving cart!)
			var mc := _main.get_node_or_null("MovingBullockCart") as Node3D
			if mc:
				mc.position = Vector3(2.8, 0.0, -2.5)
			_pose_cam(Vector3(-0.4, 2.5, 7.6), Vector3(6.2, 1.35, -3.5), 54.0)
			_wait = 8
		6:
			_save_shot("05_market_living_world.png")
			# 06: NPC interaction proximity pill near Captain Veerapandi
			var stand := Vector3(-1.35, 0.08, 18.6)
			player.global_position = stand
			player.face_point(cap.global_position)
			player.activate_camera()
			_cam.current = false
			_wait = 10
		7:
			_save_shot("06_npc_interaction_prompt.png")
			# 07: Scene 05 multi-angle dialogue cinematic + exact Tamil screenplay subtitle [C]
			cin.play_captain_dialogue(player, cap)
			cin.jump_to_shot(0, 0.35)
			_wait = 8
		8:
			_save_shot("07_dialogue_cinematic.png")
			cin.skip_active()
			# Restore player cleanly & capture 08 Golden Evening
			player.global_position = Vector3(0.0, 0.12, 22.0)
			sub.clear_subtitle()
			qm.apply_time_preset("Golden Evening")
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		9:
			_save_shot("08_golden_evening.png")
			# 09: Bright Daytime preset
			qm.apply_time_preset("Bright Daytime")
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		10:
			_save_shot("09_bright_daytime.png")
			# Benchmark MEDIUM preset on Late Afternoon wide shot
			qm.apply_time_preset("Late Afternoon")
			qm.apply_preset("MEDIUM")
			_bench_preset = "MEDIUM"
			_wait = 28
		11:
			# Benchmark LOW preset on Late Afternoon wide shot
			qm.apply_preset("LOW")
			_bench_preset = "LOW"
			_wait = 28
		_:
			print("[CAPTURE V2] ALL 9 SCREENSHOTS + 3 PRESET BENCHMARKS COMPLETE")
			quit(0)
			return true
	_step += 1
	return false
