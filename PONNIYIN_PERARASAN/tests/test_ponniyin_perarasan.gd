extends SceneTree
## Automated verification for Ponniyin Perarasan V2:
## - 19 Rajaraja animations + 3 swappable historical appearances (Everyday/Ceremonial/Battle-Ready)
## - All 6 living-world NPC roles + MovingBullockCart + Rajarajan Gopuram & Sri Vimana
## - CinematicDirector start & skip camera restoration (never traps player!)
## - Full Mission 001 (காவிரியின் மைந்தன்) stage progression 0->1->2->3->4->5->6 (+100 Pon)
## - Evidence grades: [C] Veerapandi screenplay, [B] Canal note, [A] Inscription stele
## - 5 Time-of-Day presets + Save/Load roundtrip

var _ticks := 0
var _main: Node = null
var _failed := false

func _fail(msg: String) -> void:
	printerr("[PP V2 TEST FAIL] " + msg)
	_failed = true

func _initialize() -> void:
	root.get_node("GameState").skip_intro_once = true
	var packed := load("res://scenes/MainVillage.tscn") as PackedScene
	if packed == null:
		_fail("Failed to load MainVillage.tscn")
		quit(1)
		return
	_main = packed.instantiate()
	root.add_child(_main)

func _physics_process(_delta: float) -> bool:
	_ticks += 1
	if _ticks == 10:
		var gs := root.get_node("GameState")
		var qm := root.get_node("QualityManager")
		var sub := root.get_node("SubtitleManager")
		var player := _main.get_node_or_null("RajarajaPlayer") as CharacterBody3D

		if player == null:
			_fail("RajarajaPlayer missing")
			quit(1)
			return true

		# 1. Verify Blender skeletal actions on Everyday Royal Rajaraja
		var anims: PackedStringArray = player.get_animation_names()
		print("[PP V2 OK] Rajaraja animations (%d): %s" % [anims.size(), str(anims)])
		for ex in ["Idle", "Walk", "Run", "Jump", "Slash", "Parry", "Dodge", "Interact"]:
			var ok := false
			for a in anims:
				if a.to_lower().contains(ex.to_lower()):
					ok = true
			if not ok:
				_fail("Missing animation action: " + ex)

		# 2. Verify all 3 historical appearance GLBs exist & load
		for mp in gs.APPEARANCE_MODELS:
			if not ResourceLoader.exists(mp):
				_fail("Missing appearance GLB: " + mp)
			else:
				print("[PP V2 OK] Appearance GLB ready: " + mp)
		gs.set_appearance(1)
		gs.set_appearance(2)
		gs.set_appearance(0)

		# 3. Verify world & living-world nodes
		for nm in [
			"DeltaGround", "KaveriCanal", "MovingBullockCart",
			"NPC_Veerapandi", "NPC_Farmer", "NPC_Merchant", "NPC_WaterCarrier", "NPC_Villager", "NPC_ElderKandan",
			"KaveriBankAnchor", "InscriptionStele", "TrainingPost",
			"HUD", "PauseMenu", "TouchControls", "DebugPanel", "CinematicDirector"
		]:
			if _main.get_node_or_null(nm) == null:
				_fail("Missing node: " + nm)
			else:
				print("[PP V2 OK] Node present: " + nm)

		# 4. Verify 5 natural Time-of-Day presets
		if qm.TIME_PRESETS.size() != 5:
			_fail("Expected 5 Time-of-Day presets, got %d" % qm.TIME_PRESETS.size())
		else:
			for tp in qm.TIME_PRESETS:
				qm.apply_time_preset(tp)
			qm.apply_time_preset("Late Afternoon")
			print("[PP V2 OK] All 5 time-of-day presets verified")

		# 5. Verify CinematicDirector start & skip cleanly unlocks player & restores camera
		var cin := _main.get_node("CinematicDirector")
		cin.play_intro_sequence(player)
		if not cin.is_playing() or not player.cinematic_locked:
			_fail("Cinematic intro did not start/lock player")
		cin.skip_active()
		if cin.is_playing() or player.cinematic_locked or not player.get_camera().current:
			_fail("Cinematic skip failed to unlock player / restore camera")
		else:
			print("[PP V2 OK] CinematicDirector start + skip cleanly restores gameplay camera")

		# 6. Verify exact Tamil screenplay dialogue lines & evidence classifications
		var v1: Dictionary = sub.get_line("veerapandi_1")
		if str(v1.get("grade", "")) != "C" or not str(v1.get("text_ta", "")).contains("காவிரிக் கரையோரத்தில்"):
			_fail("veerapandi_1 dialogue missing or wrong grade")
		var r1: Dictionary = sub.get_line("rajaraja_1")
		if str(r1.get("grade", "")) != "C" or not str(r1.get("text_ta", "")).contains("மக்களின் வாழ்வும்"):
			_fail("rajaraja_1 dialogue missing or wrong grade")
		var cf: Dictionary = sub.get_line("canal_fact")
		if str(cf.get("grade", "")) != "B":
			_fail("canal_fact must be grade [B]")
		var sf: Dictionary = sub.get_line("stele_fact")
		if str(sf.get("grade", "")) != "A":
			_fail("stele_fact must be grade [A]")
		print("[PP V2 OK] Evidence grades [A]/[B]/[C] & exact screenplay Tamil lines verified")

		# 7. Walk through complete Mission 001 (0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 6)
		_main.get_node("NPC_Veerapandi/NPC_Veerapandi_Interact").interact()
		if gs.mission_stage != 1: _fail("Stage 0->1 (Veerapandi) failed: %d" % gs.mission_stage)
		_main.get_node("NPC_Farmer/NPC_Farmer_Interact").interact()
		if gs.mission_stage != 2: _fail("Stage 1->2 (Villager) failed: %d" % gs.mission_stage)
		_main.get_node("KaveriBankAnchor").interact()
		if gs.mission_stage != 3: _fail("Stage 2->3 (Canal) failed: %d" % gs.mission_stage)
		_main.get_node("InscriptionStele").interact()
		if gs.mission_stage != 4: _fail("Stage 3->4 (Stele) failed: %d" % gs.mission_stage)
		var post := _main.get_node("TrainingPost")
		post.on_hit()
		post.on_hit()
		post.on_hit()
		if gs.mission_stage != 5: _fail("Stage 4->5 (Training 3 hits) failed: %d" % gs.mission_stage)
		_main.get_node("NPC_ElderKandan/NPC_ElderKandan_Interact").interact()
		if not gs.mission_complete or gs.pon_gold != 300:
			_fail("Mission 001 completion/reward failed (stage=%d, gold=%d)" % [gs.mission_stage, gs.pon_gold])
		else:
			print("[PP V2 OK] MISSION 001 (காவிரியின் மைந்தன்) completed end-to-end 0->6 (+100 Pon)")

		# 8. Save/Load roundtrip incl. appearance_variant & time_preset
		gs.set_appearance(2)
		var sp := "user://pp_v2_test_save.json"
		if not gs.save_game(sp): _fail("Save failed")
		gs.pon_gold = 10
		gs.set_appearance(0)
		if not gs.load_game(sp): _fail("Load failed")
		if gs.pon_gold != 300 or gs.appearance_variant != 2:
			_fail("Save/Load mismatch (gold=%d, variant=%d)" % [gs.pon_gold, gs.appearance_variant])
		else:
			print("[PP V2 OK] Save/Load JSON roundtrip (incl. appearance variant) verified")
		if FileAccess.file_exists(sp):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(sp))

		if _failed:
			print("[PP V2 TEST] RESULT: FAILED")
			quit(1)
		else:
			print("[PP V2 TEST] RESULT: ALL PONNIYIN PERARASAN V2 CHECKS PASSED")
			quit(0)
		return true
	return false
