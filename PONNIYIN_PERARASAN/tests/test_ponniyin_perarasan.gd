extends SceneTree
## Automated verification for Ponniyin Perarasan (Mission 001, animations, combat, subtitles, save/load).

var _ticks := 0
var _main: Node = null
var _failed := false

func _fail(msg: String) -> void:
	printerr("[PP TEST FAIL] " + msg)
	_failed = true

func _initialize() -> void:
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
		var sub := root.get_node("SubtitleManager")
		var player := _main.get_node_or_null("RajarajaPlayer") as CharacterBody3D

		if player == null:
			_fail("RajarajaPlayer missing")
			quit(1)
			return true

		# 1. Verify Blender skeletal actions incl. Slash!
		var ap := _find_ap(player)
		if ap == null:
			_fail("AnimationPlayer missing in rajaraja_chola.glb")
		else:
			var anims := ap.get_animation_list()
			print("[PP OK] Rajaraja animations: " + str(anims))
			for ex in ["Idle", "Walk", "Run", "Jump", "Slash"]:
				var ok := false
				for a in anims:
					if a.to_lower().contains(ex.to_lower()):
						ok = true
				if not ok:
					_fail("Missing animation action: " + ex)

		# 2. Verify world anchors
		for nm in ["DeltaGround", "KaveriCanal", "NPC_Veerapandi", "KaveriBankAnchor", "InscriptionStele", "TrainingPost", "NPC_ElderKandan", "HUD", "PauseMenu", "TouchControls"]:
			if _main.get_node_or_null(nm) == null:
				_fail("Missing node: " + nm)
			else:
				print("[PP OK] World node present: " + nm)

		# 3. Walk through full MISSION 001: காவிரியின் மைந்தன்
		_main.get_node("NPC_Veerapandi").interact()
		if gs.mission_stage != 1: _fail("Stage 0->1 failed")
		_main.get_node("KaveriBankAnchor").interact()
		if gs.mission_stage != 2: _fail("Stage 1->2 failed")
		_main.get_node("InscriptionStele").interact()
		if gs.mission_stage != 3: _fail("Stage 2->3 failed")
		var stele_entry: Dictionary = sub.get_line("stele_fact")
		if str(stele_entry.get("grade", "")) != "A":
			_fail("Inscription stele line must be grade [A]")
		else:
			print("[PP OK] Inscription stele subtitle verified as [A] Historical Fact")

		# Perform 3 sword strikes on the TrainingPost
		var post := _main.get_node("TrainingPost")
		post.on_hit()
		post.on_hit()
		post.on_hit()
		if gs.mission_stage != 4: _fail("Stage 3->4 (training hits) failed")
		_main.get_node("NPC_ElderKandan").interact()
		if not gs.mission_complete or gs.pon_gold != 300:
			_fail("Mission 001 completion/reward failed (gold=%d)" % gs.pon_gold)
		else:
			print("[PP OK] MISSION 001 (காவிரியின் மைந்தன்) completed end-to-end (+100 Pon)")

		# 4. Save / Load roundtrip
		var sp := "user://pp_test_save.json"
		if not gs.save_game(sp): _fail("Save failed")
		gs.pon_gold = 10
		if not gs.load_game(sp): _fail("Load failed")
		if gs.pon_gold != 300: _fail("Save/Load mismatch")
		else: print("[PP OK] Save/Load JSON roundtrip verified")
		if FileAccess.file_exists(sp):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(sp))

		if _failed:
			print("[PP TEST] RESULT: FAILED")
			quit(1)
		else:
			print("[PP TEST] RESULT: ALL PONNIYIN PERARASAN CHECKS PASSED")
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
