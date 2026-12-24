extends SceneTree
## Stage 12 — Mandatory 12-Shot V6 Visual Acceptance & RTX 4050 Performance Capture (1280x720 Vulkan Forward+).
## Required Screenshots -> documentation/screenshots_v6/:
##  1. 01_rajaraja_face_closeup.png
##  2. 02_rajaraja_complete_body.png
##  3. 03_rajaraja_from_behind.png
##  4. 04_temple_wide_shot.png
##  5. 05_temple_carving_closeup.png
##  6. 06_village_wide_shot.png
##  7. 07_village_building_closeup.png
##  8. 08_ground_material_closeup.png
##  9. 09_river_and_shoreline.png
## 10. 10_npc_dialogue_cinematic.png
## 11. 11_royal_golden_evening.png
## 12. 12_daylight_scene.png

var _main: Node = null
var _cam: Camera3D = null
var _out_dir := "res://../documentation/screenshots_v6"
var _step := 0
var _wait := 0
var _fps_accum: Array[float] = []
var _last_us: int = 0
var _load_ms: float = 0.0
var _bench_preset := ""

func _initialize() -> void:
	var t0 := Time.get_ticks_usec()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(_out_dir))
	root.get_node("GameState").skip_intro_once = true
	var packed := load("res://scenes/MainVillage.tscn") as PackedScene
	_main = packed.instantiate()
	root.add_child(_main)
	_load_ms = float(Time.get_ticks_usec() - t0) / 1000.0
	print("[V6_LOAD] MainVillage scene instantiated in %.1f ms" % _load_ms)

	_cam = Camera3D.new()
	_cam.name = "CaptureCamV6"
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
		print("[CAPTURE V6] Saved %s (%dx%d)" % [filename, img.get_width(), img.get_height()])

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
	print("[V6_PERF] preset=%s | avg_fps=%.1f | frame_ms=%.2f | vram_mb=%.1f | static_ram_mb=%.1f | draws=%d | prims=%d" % [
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
			# 1. Rajaraja face close-up (SSS skin, cornea clearcoat, sculpted mustache arch, filigree Patta)
			_pose_cam(pp + Vector3(0.06, 1.54, 1.02), pp + Vector3(0.0, 1.44, 0.0), 34.0)
			_wait = 10
		1:
			_save_shot("01_rajaraja_face_closeup.png")
			# 2. Rajaraja complete body (flush angavastram, Kosavam pleated veshti, Odiyanam, Paduka, sword)
			_pose_cam(pp + Vector3(0.55, 1.12, 2.35), pp + Vector3(0.0, 0.90, 0.0), 46.0)
			_wait = 8
		2:
			_save_shot("02_rajaraja_complete_body.png")
			# 3. Rajaraja from behind (ponytail, back angavastram, scabbard, draped pleats)
			_pose_cam(pp + Vector3(0.28, 1.24, -2.45), pp + Vector3(0.0, 0.94, 0.0), 46.0)
			_wait = 8
		3:
			_save_shot("03_rajaraja_from_behind.png")
			qm.apply_time_preset("Golden Evening")
			# 4. Temple wide shot (Brihadisvara ashlar masonry, Mahamandapa ajar teak doors & warm glow, Nandi Pavilion)
			_pose_cam(Vector3(24.0, 16.5, -42.0), Vector3(0.0, 13.5, -102.0), 54.0)
			_wait = 10
		4:
			_save_shot("04_temple_wide_shot.png")
			# 5. Temple stone carving close-up (sculpted monolithic Zebu Nandi + fluted Dravidian columns)
			_pose_cam(Vector3(7.4, 4.4, -60.5), Vector3(-0.4, 4.2, -67.5), 42.0)
			_wait = 8
		5:
			_save_shot("05_temple_carving_closeup.png")
			# 6. Village wide shot
			_pose_cam(Vector3(2.4, 4.2, 28.0), Vector3(0.0, 2.4, -14.0), 54.0)
			_wait = 10
		6:
			_save_shot("06_village_wide_shot.png")
			_bench_preset = "HIGH"
			_wait = 26
		7:
			# 7. Village building close-up (3D tiled roofs, open stocked MarketStall, teak house doors & lamps)
			_pose_cam(Vector3(4.8, 2.4, 5.2), Vector3(11.4, 1.9, -6.5), 44.0)
			_wait = 8
		8:
			_save_shot("07_village_building_closeup.png")
			# 8. Ground material close-up (CC0 muddy_tracks, vertex-shaded grass tufts, pot & boulder)
			_pose_cam(Vector3(4.2, 1.35, 16.5), Vector3(8.5, 0.20, 11.5), 44.0)
			_wait = 8
		9:
			_save_shot("08_ground_material_closeup.png")
			# 9. River and shoreline (Refracting Kaveri water over Padithurai steps + lush green shoreline)
			_pose_cam(Vector3(-19.5, 3.6, 9.5), Vector3(-35.5, 0.0, -2.0), 48.0)
			_wait = 10
		10:
			_save_shot("09_river_and_shoreline.png")
			# 10. NPC dialogue cinematic (Captain + Rajaraja speaking + Tamil subtitle)
			player.global_position = Vector3(-1.35, 0.08, 18.6)
			cin.play_captain_dialogue(player, cap)
			cin.jump_to_shot(1, 0.45)
			_wait = 8
		11:
			_save_shot("10_npc_dialogue_cinematic.png")
			cin.skip_active()
			# 11. Royal golden evening scene (hero silhouette looking toward Gopuram & Sri Vimana)
			player.global_position = Vector3(0.0, 0.12, 22.0)
			player.face_point(Vector3(0.0, 0.12, -46.0))
			sub.clear_subtitle()
			qm.apply_time_preset("Golden Evening")
			_pose_cam(Vector3(1.6, 2.2, 26.5), Vector3(0.0, 4.8, -46.0), 52.0)
			_wait = 10
		12:
			_save_shot("11_royal_golden_evening.png")
			# 12. Daylight scene (aerially framed bright daytime overview)
			qm.apply_time_preset("Bright Daytime")
			_pose_cam(Vector3(28.0, 22.0, 30.0), Vector3(-4.0, 6.0, -48.0), 56.0)
			_wait = 10
		13:
			_save_shot("12_daylight_scene.png")
			qm.apply_time_preset("Golden Evening")
			qm.apply_preset("MEDIUM")
			_bench_preset = "MEDIUM"
			_wait = 26
		14:
			qm.apply_preset("LOW")
			_bench_preset = "LOW"
			_wait = 26
		_:
			print("[CAPTURE V6] ALL 12 MANDATORY SCREENSHOTS + 3 PRESET BENCHMARKS COMPLETE")
			quit(0)
			return true
	_step += 1
	return false
