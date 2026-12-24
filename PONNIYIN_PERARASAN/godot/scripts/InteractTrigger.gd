extends Node3D

var on_interact_cb: Callable = Callable()

func interact() -> void:
	if on_interact_cb.is_valid():
		on_interact_cb.call()
