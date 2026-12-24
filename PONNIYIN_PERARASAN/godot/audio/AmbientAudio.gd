extends Node
## Backwards-compatibility shim delegating legacy AmbientAudio calls to V3 AudioManager.

func set_muted(m: bool) -> void:
	if is_instance_valid(AudioManager):
		AudioManager.set_muted(m)

func set_volume(v: float) -> void:
	if is_instance_valid(AudioManager):
		AudioManager.set_bus_volume("Ambience", v)

func play_footstep(surface: String = "dirt", sprinting: bool = false) -> void:
	if is_instance_valid(AudioManager):
		AudioManager.play_footstep(surface, sprinting)

func play_sword_slash() -> void:
	if is_instance_valid(AudioManager):
		AudioManager.play_sword_slash()
