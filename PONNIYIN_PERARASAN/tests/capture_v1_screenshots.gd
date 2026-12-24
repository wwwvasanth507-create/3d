extends SceneTree
## Automated REAL GPU screenshot capture & preset benchmark (runs in a real Godot Vulkan Forward+ window).

var _frame := 0
var _main: Node = null
var _out_dir := ""
var _fps_samples := {}
var _accum_t := 0.0
var _accum_n := 0

func _initialize() -> void:
	_out_dir = ProjectSettings.globalize_path("res://../backups/v1_screenshots")
	DirAccess.make_dir_recursive_absolute(_out_dir)
	var packed := load("res://scenes/MainVillage.tscn") as PackedScene
	_main = packed.instantiate()
	root.add_child(_main)

func _save_shot(name_str: String) -> void:
	var img := root.get_texture().get_image()
	if img:
		var path := _out_dir.path_join(name_str + ".png")
		img.save_png(path)
		print("[SHOT] Saved %s (%dx%d)" % [path, img.get_width(), img.get_height()])

func _process(delta: float) -> bool:
	_frame += 1
	var player := _main.get_node_or_null("RajarajaPlayer") as CharacterBody3D
	var qm := root.get_node("QualityManager")

	if _frame == 25:
		_save_shot("01_gameplay_golden_evening_high")
	elif _frame == 35 and player:
		# Close-up hero shot of Rajaraja Chola I FRONT face (calm eyes, crown, silk, jewelry, hands, CONNECTED sword!)
		var pivot := player.get_node("CameraPivot") as Node3D
		var arm := pivot.get_child(0) as SpringArm3D
		player.set_physics_process(false)
		pivot.rotation = Vector3(-0.04, PI, 0.0) # Since Rajaraja faces -Z, PI looks straight at his front face!
		arm.spring_length = 1.95
		pivot.position = Vector3(0.0, 1.48, 0.0)
	elif _frame == 48:
		_save_shot("02_rajaraja_closeup")
	elif _frame == 55 and player:
		# Close-up of the carved Kalvettu inscription stele + Chola house + coconut palms
		var pivot := player.get_node("CameraPivot") as Node3D
		var arm := pivot.get_child(0) as SpringArm3D
		player.global_position = Vector3(-5.0, 0.0, -16.0)
		pivot.position = Vector3(0.0, 1.65, 0.0)
		pivot.rotation = Vector3(-0.06, 0.62, 0.0)
		arm.spring_length = 4.6
		qm.apply_time_preset("Golden Evening")
	elif _frame == 68:
		_save_shot("03_village_canal_morning")
	elif _frame == 74 and player:
		player.global_position = Vector3(-4.0, 0.5, 6.0)
		var pivot := player.get_node("CameraPivot") as Node3D
		var arm := pivot.get_child(0) as SpringArm3D
		pivot.position = Vector3(0.0, 4.2, 0.0)
		pivot.rotation = Vector3(-0.18, 0.22, 0.0)
		arm.spring_length = 11.5
		qm.apply_time_preset("Afternoon")
		qm.apply_preset("MEDIUM")
		_accum_t = 0.0; _accum_n = 0
	elif _frame > 80 and _frame <= 105:
		_accum_t += delta; _accum_n += 1
		if _frame == 105:
			_fps_samples["MEDIUM"] = round(_accum_n / maxf(_accum_t, 0.001))
			_save_shot("04_afternoon_medium")
	elif _frame == 110:
		qm.apply_preset("LOW")
		_accum_t = 0.0; _accum_n = 0
	elif _frame > 115 and _frame <= 140:
		_accum_t += delta; _accum_n += 1
		if _frame == 140:
			_fps_samples["LOW"] = round(_accum_n / maxf(_accum_t, 0.001))
			_save_shot("05_low_android_profile")
	elif _frame == 145:
		qm.apply_time_preset("Golden Evening")
		qm.apply_preset("HIGH")
		_accum_t = 0.0; _accum_n = 0
	elif _frame > 150 and _frame <= 175:
		_accum_t += delta; _accum_n += 1
		if _frame == 175:
			_fps_samples["HIGH"] = round(_accum_n / maxf(_accum_t, 0.001))
			var vram_mb := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / (1024.0 * 1024.0)
			var static_mb := Performance.get_monitor(Performance.MEMORY_STATIC) / (1024.0 * 1024.0)
			var draws := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
			var prims := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
			print("[BENCH] FPS=%s | VRAM=%.1f MB | StaticRAM=%.1f MB | DrawCalls=%d | Primitives=%d" % [str(_fps_samples), vram_mb, static_mb, int(draws), int(prims)])
			quit(0)
			return true
	return false
