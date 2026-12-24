extends SceneTree

func _init() -> void:
	var dir := DirAccess.open("res://assets/cc0_models")
	if dir:
		dir.list_dir_begin()
		var sub := dir.get_next()
		while sub != "":
			if dir.current_is_dir() and not sub.begins_with("."):
				var gltf_p := "res://assets/cc0_models/%s/%s.gltf" % [sub, sub]
				if ResourceLoader.exists(gltf_p):
					var inst := (load(gltf_p) as PackedScene).instantiate() as Node3D
					var aabb := AABB()
					var first := true
					var stack := [inst]
					while not stack.is_empty():
						var n: Node = stack.pop_back()
						if n is MeshInstance3D and n.mesh:
							var ma: AABB = n.mesh.get_aabb()
							if first:
								aabb = ma; first = false
							else:
								aabb = aabb.merge(ma)
						for c in n.get_children():
							stack.append(c)
					print("CC0_AABB %s: pos=%s size=%s" % [sub, aabb.position, aabb.size])
					inst.queue_free()
			sub = dir.get_next()
	quit()
