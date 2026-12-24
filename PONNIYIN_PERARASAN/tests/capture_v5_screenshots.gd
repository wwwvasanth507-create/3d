extends SceneTree
## V5 Mandatory 11-Shot Visual Acceptance Test + RTX 4050 Performance Benchmarks (1280x720 Vulkan Forward+).
## Captures ALL 11 Section-12 V5 shots into documentation/screenshots_v5/:
##  1. 01_hero_front_closeup.png
##  2. 02_hero_side_closeup.png
##  3. 03_hero_full_body.png
##  4. 04_temple_wide.png
##  5. 05_temple_entrance_closeup.png
##  6. 06_pillar_carving_closeup.png
##  7. 07_village_street_wide.png
##  8. 08_house_closeup.png
##  9. 09_ground_grass_closeup.png
## 10. 10_river_closeup.png
## 11. 11_full_environment_cinematic.png
## Plus 12_dialogue_ots.png & HIGH / MEDIUM / LOW RTX 4050 telemetry!

var _main: Node = null
var _cam: Camera3D = null
var _out_dir := "res://../documentation/screenshots_v5"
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
	_cam.name = "CaptureCamV5"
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
		print("[CAPTURE V5] Saved %s (%dx%d)" % [filename, img.get_width(), img.get_height()])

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
	print("[V5_PERF] preset=%s | avg_fps=%.1f | frame_ms=%.2f | vram_mb=%.1f | static_ram_mb=%.1f | draws=%d | prims=%d" % [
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
			qm.apply_time_preset("Bright Daytime")
			sub.clear_subtitle()
			player.face_point(pp + Vector3(0.0, 0.0, 4.0))
			# 1. Main character front close-up
			_pose_cam(pp + Vector3(0.05, 1.54, 1.10), pp + Vector3(0.0, 1.44, 0.0), 36.0)
			_wait = 10
		1:
			_save_shot("01_hero_front_closeup.png")
			# 2. Main character side close-up
			_pose_cam(pp + Vector3(1.18, 1.50, 0.12), pp + Vector3(0.0, 1.42, 0.0), 36.0)
			_wait = 8
		2:
			_save_shot("02_hero_side_closeup.png")
			# 3. Main character full-body view
			_pose_cam(pp + Vector3(0.55, 1.12, 2.35), pp + Vector3(0.0, 0.90, 0.0), 46.0)
			_wait = 8
		3:
			_save_shot("03_hero_full_body.png")
			qm.apply_time_preset("Golden Evening")
			# 4. Temple wide shot (Brihadisvara + Nandi Pavilion + Prakara courtyard)
			_pose_cam(Vector3(24.0, 16.5, -42.0), Vector3(0.0, 13.5, -102.0), 54.0)
			_wait = 10
		4:
			_save_shot("04_temple_wide.png")
			# 5. Temple entrance close-up (Rajarajan Tiruvasal Dvarapala, Kuta/Sala/Kudu & teak gates)
			_pose_cam(Vector3(3.2, 5.2, -31.5), Vector3(0.0, 6.2, -46.0), 48.0)
			_wait = 8
		5:
			_save_shot("05_temple_entrance_closeup.png")
			# 6. Pillar and carving close-up (sculpted Dravidian fluted columns + lotus capitals + monolithic Nandi)
			_pose_cam(Vector3(7.4, 4.4, -60.5), Vector3(-0.5, 4.2, -67.5), 42.0)
			_wait = 8
		6:
			_save_shot("06_pillar_carving_closeup.png")
			# 7. Village street wide shot
			_pose_cam(Vector3(2.4, 4.2, 28.0), Vector3(0.0, 2.4, -14.0), 54.0)
			_wait = 10
		7:
			_save_shot("07_village_street_wide.png")
			_bench_preset = "HIGH"
			_wait = 26
		8:
			# 8. House close-up (3D barrel roof tiles, carved thinnai pillars, recessed teak doorway & props)
			_pose_cam(Vector3(5.2, 2.6, 5.8), Vector3(13.2, 2.1, -5.6), 44.0)
			_wait = 8
		9:
			_save_shot("08_house_closeup.png")
			# 9. Ground and grass close-up (CC0 2K muddy_tracks + leafy_grass + photo-scanned Bermuda grass & ferns)
			_pose_cam(Vector3(4.2, 1.35, 16.5), Vector3(8.5, 0.20, 11.5), 44.0)
			_wait = 8
		10:
			_save_shot("09_ground_grass_closeup.png")
			# 10. River close-up (Kaveri canal animated waves, wet mud rocks, ghat steps, coconut palms & ferns)
			_pose_cam(Vector3(-19.5, 3.6, 9.5), Vector3(-35.5, 0.0, -2.0), 48.0)
			_wait = 10
		11:
			_save_shot("10_river_closeup.png")
			# 11. Full environment cinematic shot (aerial golden evening panorama)
			_pose_cam(Vector3(34.0, 26.0, 32.0), Vector3(-4.0, 6.0, -48.0), 56.0)
			_wait = 10
		12:
			_save_shot("11_full_environment_cinematic.png")
			# Bonus 12: Dialogue OTS shot (Player + Veerapandi + Tamil Subtitle)
			player.global_position = Vector3(-1.35, 0.08, 18.6)
			cin.play_captain_dialogue(player, cap)
			cin.jump_to_shot(1, 0.45)
			_wait = 8
		13:
			_save_shot("12_dialogue_ots.png")
			cin.skip_active()
			qm.apply_preset("MEDIUM")
			_bench_preset = "MEDIUM"
			_wait = 26
		14:
			qm.apply_preset("LOW")
			_bench_preset = "LOW"
			_wait = 26
		_:
			print("[CAPTURE V5] ALL 11 MANDATORY + OTS SCREENSHOTS + 3 PRESET BENCHMARKS COMPLETE")
			quit(0)
			return true
	_step += 1
	return false
