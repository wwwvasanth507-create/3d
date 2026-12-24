extends SceneTree
## Live Windows Audio Verification: instantiates AudioTestScene on real audio device,
## triggers Tamil voice, English voice, footstep, sword slash/impact, village ambience & music,
## samples live AudioServer bus peak dB across 1.2 s to prove real audible playback (not just file existence!).

var _t := 0.0
var _stage := 0
var _peaks := {}

func _initialize() -> void:
	for b in ["Master", "Music", "Dialogue", "SFX", "Ambience", "UI"]:
		_peaks[b] = -80.0
	var sc := (load("res://scenes/AudioTestScene.tscn") as PackedScene).instantiate()
	root.add_child(sc)
	print("[AUDIO LIVE] Output device: %s | MixRate: %.0f Hz" % [AudioServer.output_device, AudioServer.get_mix_rate()])

func _process(delta: float) -> bool:
	_t += delta
	var am := root.get_node("AudioManager")
	for b in _peaks.keys():
		var idx := AudioServer.get_bus_index(b)
		if idx >= 0:
			var db := AudioServer.get_bus_peak_volume_left_db(idx, 0)
			if db > _peaks[b]:
				_peaks[b] = db

	if _stage == 0 and _t > 0.15:
		am.play_music("village_exploration", 0.1)
		am.play_ambience("village_day")
		am.play_dialogue("veerapandi_1", "ta")
		am.play_footstep("dirt")
		am.play_sword_impact()
		am.play_mission_update()
		_stage = 1
	elif _stage == 1 and _t > 1.35:
		var ok := true
		for b in ["Master", "Music", "Dialogue", "SFX", "Ambience", "UI"]:
			var pk: float = _peaks[b]
			print("[AUDIO LIVE] Bus=%-9s Peak=%.2f dBFS | Muted=%s" % [b, pk, str(AudioServer.is_bus_mute(AudioServer.get_bus_index(b)))])
			if pk < -45.0:
				printerr("[AUDIO LIVE WARN] Bus too quiet: " + b)
				ok = false
		print("[AUDIO LIVE] Result: " + ("ALL 6 BUSES AUDIBLE (> -45 dBFS)" if ok else "CHECK QUIET BUSES"))
		quit(0 if ok else 1)
		return true
	return false
