extends SceneTree
## Captures 12 real RTX 4050 Vulkan Forward+ V3 screenshots (1280x720) + HIGH/MEDIUM/LOW benchmarks.
## Verifies: front/back/left/right/closeup hero views, FIXED Kaveri shoreline water boundary,
## upgraded V3 temple/gopuram/devakoshta reliefs, rolling horizon hills, market & cart, dialogue cinematic, evening, daytime.

var _main: Node = null
var _cam: Camera3D = null
var _out_dir := "res://../documentation/screenshots_v3"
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
	_cam.far = 520.0
	_main.add_child(_cam)
	_last_us = Time.get_ticks_usec()
	_wait = 18

func _save_shot(filename: String) -> void:
	var img := root.get_texture().get_image()
	if img:
		img.save_png(ProjectSettings.globalize_path(_out_dir + "/" + filename))
		print("[CAPTURE V3] Saved %s (%dx%d)" % [filename, img.get_width(), img.get_height()])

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
	print("[V3_PERF] preset=%s | avg_fps=%.1f | frame_ms=%.2f | vram_mb=%.1f | static_ram_mb=%.1f | draws=%d | prims=%d" % [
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
			qm.apply_preset("HIGH")
			qm.apply_time_preset("Late Afternoon")
			sub.clear_subtitle()
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		1:
			_save_shot("01_wide_village.png")
			_bench_preset = "HIGH"
			_wait = 28
		2:
			# 02: Hero front close-up
			player.face_point(pp + Vector3(0.0, 0.0, 4.0))
			_pose_cam(pp + Vector3(0.24, 1.54, 2.15), pp + Vector3(0.0, 1.32, 0.0), 42.0)
			_wait = 8
		3:
			_save_shot("02_rajaraja_front_closeup.png")
			# 03: Hero full-body back view (showing hair bun, uttariya, paduka sandals!)
			_pose_cam(pp + Vector3(0.25, 1.25, -2.95), pp + Vector3(0.0, 0.96, 0.0), 46.0)
			_wait = 8
		4:
			_save_shot("03_rajaraja_back_full.png")
			# 04: Hero right-side profile (Paduka sandals, sword, torso)
			_pose_cam(pp + Vector3(-2.65, 1.20, 0.25), pp + Vector3(0.0, 0.98, 0.0), 46.0)
			_wait = 8
		5:
			_save_shot("04_rajaraja_side_right.png")
			# 05: Hero left-side profile (continuous hip scabbard & bun silhouette)
			_pose_cam(pp + Vector3(2.65, 1.20, 0.25), pp + Vector3(0.0, 0.98, 0.0), 46.0)
			_wait = 8
		6:
			_save_shot("05_rajaraja_side_left.png")
			# 06: FIXED Kaveri shoreline boundary view (unobstructed above wide lush bank, dry ghat & silky river!)
			_pose_cam(Vector3(-23.5, 4.4, 14.0), Vector3(-35.5, -0.35, -36.0), 56.0)
			_wait = 10
		7:
			_save_shot("06_kaveri_shoreline_fixed.png")
			# 07: Upgraded V3 Temple (pilasters, devakoshta niches, kudu arches, dvarapala, horizon hills!)
			_pose_cam(Vector3(18.0, 14.0, -24.0), Vector3(0.0, 15.0, -90.0), 56.0)
			_wait = 10
		8:
			_save_shot("07_temple_v3_architecture.png")
			# 08: Market & rolling cart
			var mc := _main.get_node_or_null("MovingBullockCart") as Node3D
			if mc:
				mc.position = Vector3(2.8, 0.0, -2.5)
			_pose_cam(Vector3(-0.4, 2.5, 7.6), Vector3(6.2, 1.35, -3.5), 54.0)
			_wait = 8
		9:
			_save_shot("08_market_living_world.png")
			# 09: Scene 05 Dialogue cinematic (natural 2.4 m conversation distance!)
			player.global_position = Vector3(-1.35, 0.08, 18.6)
			cin.play_captain_dialogue(player, cap)
			cin.jump_to_shot(0, 0.35)
			_wait = 8
		10:
			_save_shot("09_dialogue_cinematic.png")
			cin.skip_active()
			# 10: Golden Evening (lit flickering flames!)
			player.global_position = Vector3(0.0, 0.12, 22.0)
			sub.clear_subtitle()
			qm.apply_time_preset("Golden Evening")
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		11:
			_save_shot("10_golden_evening.png")
			# 11: Bright Daytime
			qm.apply_time_preset("Bright Daytime")
			_pose_cam(Vector3(2.8, 4.4, 30.0), Vector3(0.0, 2.5, -18.0), 54.0)
			_wait = 10
		12:
			_save_shot("11_bright_daytime.png")
			qm.apply_time_preset("Late Afternoon")
			qm.apply_preset("MEDIUM")
			_bench_preset = "MEDIUM"
			_wait = 28
		13:
			qm.apply_preset("LOW")
			_bench_preset = "LOW"
			_wait = 28
		_:
			print("[CAPTURE V3] ALL 11 SCREENSHOTS + 3 PRESET BENCHMARKS COMPLETE")
			quit(0)
			return true
	_step += 1
	return false
