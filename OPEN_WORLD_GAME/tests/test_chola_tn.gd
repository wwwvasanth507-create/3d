extends SceneTree
## Automated integration test for Raja Raja Cholan — Real Tamil Nadu OSM Edition.

var _stage := 0
var _ticks := 0
var _main: Node = null
var _failed := false

func _fail(msg: String) -> void:
	printerr("[TN TEST FAIL] " + msg)
	_failed = true

func _initialize() -> void:
	var packed := load("res://scenes/MainWorld.tscn") as PackedScene
	if packed == null:
		_fail("Failed to load MainWorld.tscn")
		quit(1)
		return
	_main = packed.instantiate()
	root.add_child(_main)

func _physics_process(_delta: float) -> bool:
	_ticks += 1
	if _ticks == 12 and _stage == 0:
		_stage = 1
		var gs := root.get_node("GameState")
		var zr := _main.get_node_or_null("Zone_thanjavur")
		if zr == null:
			_fail("Thanjavur zone did not spawn")
			quit(1)
			return true

		# 1. Check Raja Raja Cholan I character & animations
		var player := zr.get_node_or_null("Player") as CharacterBody3D
		if player == null:
			_fail("Player missing in Thanjavur")
		else:
			if not ResourceLoader.exists("res://assets/models/raja_raja_cholan.glb"):
				_fail("raja_raja_cholan.glb missing")
			var ap := _find_ap(player)
			if ap == null:
				_fail("Raja Raja Cholan AnimationPlayer missing")
			else:
				var anims := ap.get_animation_list()
				print("[TN OK] Raja Raja Cholan animations: " + str(anims))
				for expected in ["Idle", "Walk", "Run", "Jump"]:
					var found := false
					for a in anims:
						if a.to_lower().contains(expected.to_lower()):
							found = true
					if not found:
						_fail("Missing animation: " + expected)

		# 2. Check real OSM building/road meshes generated in Thanjavur
		for nm in ["OSMRoadNetwork", "OSMBuildingsWalls", "OSMBuildingsRoofs", "OSMWaterTanks", "TempleCourtyard"]:
			if zr.get_node_or_null(nm) == null:
				_fail("Missing real OSM mesh node in Thanjavur: " + nm)
			else:
				print("[TN OK] Thanjavur real OSM node present: " + nm)

		# 3. Check live GPS coordinates
		if absf(gs.live_lat - 10.7828) > 0.02 or absf(gs.live_lon - 79.1318) > 0.02:
			_fail("GPS coordinates off for Thanjavur: %.4f, %.4f" % [gs.live_lat, gs.live_lon])
		else:
			print("[TN OK] Live GPS verified: %.4f N, %.4f E" % [gs.live_lat, gs.live_lon])

		# 4. Check Tamil Nadu 38-district atlas JSON
		if not FileAccess.file_exists("res://assets/map_data/tn_atlas.json"):
			_fail("tn_atlas.json missing")
		else:
			var f := FileAccess.open("res://assets/map_data/tn_atlas.json", FileAccess.READ)
			var atlas = JSON.parse_string(f.get_as_text())
			f.close()
			if typeof(atlas) == TYPE_DICTIONARY and atlas.get("districts", []).size() == 38:
				print("[TN OK] Full Tamil Nadu atlas verified: 38 districts, %d highways, %d rivers, %d temples" % [atlas["highways"].size(), atlas["rivers"].size(), atlas["temples"].size()])
			else:
				_fail("tn_atlas.json does not contain 38 districts")

		# 5. Test Royal Chola Chariot enter & forward drive
		var chariot := zr.get_node_or_null("RoyalCholaChariot") as VehicleBody3D
		if chariot == null:
			_fail("RoyalCholaChariot missing")
		else:
			chariot.enter_vehicle(player)
			if not chariot.has_driver:
				_fail("Chariot enter failed")
			gs.virtual_move_vec = Vector2(0.0, -1.0)
			set_meta("chariot_start", chariot.global_position)

	if _ticks == 72 and _stage == 1:
		_stage = 2
		var gs := root.get_node("GameState")
		gs.virtual_move_vec = Vector2.ZERO
		var zr := _main.get_node_or_null("Zone_thanjavur")
		var chariot := zr.get_node_or_null("RoyalCholaChariot") as VehicleBody3D
		var start_p: Vector3 = get_meta("chariot_start")
		var dist := chariot.global_position.distance_to(start_p)
		print("[TN OK] Royal Chola Chariot moved %.2fm in 60 ticks (speed=%.1f km/h)" % [dist, chariot.get_speed_kmh()])
		if dist < 1.2:
			_fail("Chariot barely moved: %.2fm" % dist)
		chariot.exit_vehicle()

		# 6. Test fast-travel across ALL 5 other real OSM Tamil Nadu zones!
		for zid in ["gangaikonda_cholapuram", "madurai", "kanchipuram", "chennai_mylapore", "mamallapuram"]:
			if not _main.load_zone(zid):
				_fail("Failed to load real OSM zone: " + zid)
			else:
				print("[TN OK] Fast-travel zone built cleanly: %s (%s)" % [zid, gs.active_district])

		# Return to Thanjavur
		_main.load_zone("thanjavur")
		if _failed:
			print("[TN TEST] RESULT: FAILED")
			quit(1)
		else:
			print("[TN TEST] RESULT: ALL CHOLA & TAMIL NADU CHECKS PASSED")
			quit(0)
		return true
	return false

func _find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r := _find_ap(c)
		if r:
			return r
	return null
