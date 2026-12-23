extends Node3D
## Phase 5 scalable chunk-based world streaming foundation (128m x 128m cells).
## Loads chunks within active_radius around target_node and unloads distant cells cleanly.

@export var chunk_size: float = 128.0
@export var active_radius_chunks: int = 2
@export var target_node: Node3D = null

var _loaded_chunks: Dictionary = {} # Vector2i -> Node3D
var _last_chunk := Vector2i(99999, 99999)

signal chunk_loaded(coord: Vector2i, chunk_node: Node3D)
signal chunk_unloaded(coord: Vector2i)

func world_to_chunk(pos: Vector3) -> Vector2i:
	return Vector2i(int(floor(pos.x / chunk_size)), int(floor(pos.z / chunk_size)))

func _process(_delta: float) -> void:
	var focus := target_node
	if not is_instance_valid(focus):
		focus = GameState.player_node
	if not is_instance_valid(focus):
		return
	var current := world_to_chunk(focus.global_position)
	if current == _last_chunk:
		return
	_last_chunk = current
	_update_chunks(current)

func _update_chunks(center: Vector2i) -> void:
	var desired: Dictionary = {}
	for dx in range(-active_radius_chunks, active_radius_chunks + 1):
		for dz in range(-active_radius_chunks, active_radius_chunks + 1):
			var c := Vector2i(center.x + dx, center.y + dz)
			desired[c] = true
			if not _loaded_chunks.has(c):
				var node := Node3D.new()
				node.name = "Chunk_%d_%d" % [c.x, c.y]
				node.position = Vector3(c.x * chunk_size, 0.0, c.y * chunk_size)
				add_child(node)
				_loaded_chunks[c] = node
				chunk_loaded.emit(c, node)

	var to_remove: Array = []
	for k in _loaded_chunks.keys():
		if not desired.has(k):
			to_remove.append(k)
	for k in to_remove:
		var node: Node3D = _loaded_chunks[k]
		_loaded_chunks.erase(k)
		if is_instance_valid(node):
			node.queue_free()
		chunk_unloaded.emit(k)
