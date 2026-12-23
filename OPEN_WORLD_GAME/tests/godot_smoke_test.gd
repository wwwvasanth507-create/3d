extends SceneTree
## Headless automated smoke test for Meridian Coast (runs via godot --headless --script).

var _frames := 0
var _main: Node = null
var _failed := false

func _fail(msg: String) -> void:
	printerr("[TEST FAIL] " + msg)
	_failed = true

func _initialize() -> void:
	print("[TEST] Loading MainWorld.tscn...")
	var packed := load("res://scenes/MainWorld.tscn") as PackedScene
	if packed == null:
		_fail("Failed to load res://scenes/MainWorld.tscn")
		quit(1)
		return
	_main = packed.instantiate()
	root.add_child(_main)

func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 5:
		_run_assertions()
		if _failed:
			print("[TEST] RESULT: FAILED")
			quit(1)
		else:
			print("[TEST] RESULT: ALL CHECKS PASSED")
			quit(0)
		return true
	return false

func _run_assertions() -> void:
	var gs := root.get_node_or_null("GameState")
	var qm := root.get_node_or_null("QualityManager")
	if gs == null:
		_fail("Autoload GameState missing")
		return
	if qm == null:
		_fail("Autoload QualityManager missing")
		return

	# Required world subsystems
	for n in ["WorldEnvironment", "SunLight", "ValleyFloor", "RoadNetwork", "MirrorLake", "Districts", "StreetProps", "WhisperingPines", "DayNightCycle", "WeatherSystem", "Player", "MeridianGTCoupe", "HUD", "PauseMenu", "TouchControls"]:
		if _main.get_node_or_null(n) == null:
			_fail("Missing world node: " + n)

	# Player & Vehicle sanity
	var player := _main.get_node_or_null("Player") as CharacterBody3D
	var car := _main.get_node_or_null("MeridianGTCoupe") as VehicleBody3D
	if player:
		if not ResourceLoader.exists("res://assets/models/player_character.glb"):
			_fail("player_character.glb missing from Godot res://")
		else:
			print("[TEST OK] player_character.glb loaded")
	if car:
		if not ResourceLoader.exists("res://assets/models/car_chassis.glb"):
			_fail("car_chassis.glb missing")
		if not ResourceLoader.exists("res://assets/models/car_wheel.glb"):
			_fail("car_wheel.glb missing")
		# Verify enter & exit vehicle works cleanly
		car.enter_vehicle(player)
		if not car.has_driver or not player.is_driving:
			_fail("Vehicle enter failed")
		else:
			print("[TEST OK] Vehicle enter verified")
		car.exit_vehicle()
		if car.has_driver or player.is_driving:
			_fail("Vehicle exit failed")
		else:
			print("[TEST OK] Vehicle exit verified")

	# Weather & Day/Night cycle
	var ws := _main.get_node_or_null("WeatherSystem")
	var dnc := _main.get_node_or_null("DayNightCycle")
	if ws:
		ws.set_weather_by_name("Rain")
		if gs.current_weather != "Rain":
			_fail("Weather Rain transition failed")
		ws.set_weather_by_name("Clear")
		print("[TEST OK] Weather cycle verified")
	if dnc:
		dnc.set_hour(22.5)
		if absf(gs.time_of_day - 22.5) > 0.01:
			_fail("DayNight set_hour failed")
		if car and not car.headlights_on:
			_fail("Headlights did not turn on at night")
		dnc.set_hour(10.5)
		print("[TEST OK] Day/Night & auto-headlights verified")

	# Quality presets
	for p in ["Low", "Medium", "High", "Ultra"]:
		qm.apply_preset(p)
		if qm.current_preset != p:
			_fail("Quality preset failed: " + p)
	qm.apply_preset("High")
	print("[TEST OK] Quality presets verified")

	# Save / Load roundtrip
	var test_save := "user://test_smoke_save.json"
	gs.cash = 777
	if not gs.save_game(test_save):
		_fail("Save failed")
	gs.cash = 100
	if not gs.load_game(test_save):
		_fail("Load failed")
	if gs.cash != 777:
		_fail("Save/Load cash mismatch: got " + str(gs.cash))
	else:
		print("[TEST OK] Save/Load JSON roundtrip verified")
	if FileAccess.file_exists(test_save):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(test_save))

	# NPC check
	var npcs := get_nodes_in_group("npc")
	if npcs.size() < 3:
		_fail("Expected >= 3 NPCs, found " + str(npcs.size()))
	else:
		print("[TEST OK] NPC count verified: " + str(npcs.size()))
