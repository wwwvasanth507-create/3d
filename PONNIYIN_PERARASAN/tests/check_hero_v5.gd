extends SceneTree
## Quick V5 Hero visual check (front closeup, side closeup, full body)
var _main: Node = null
var _cam: Camera3D = null
var _step := 0
var _wait := 0
var _out := "res://../documentation/screenshots_v5_wip"

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(_out))
	root.get_node("GameState").skip_intro_once = true
	_main = (load("res://scenes/MainVillage.tscn") as PackedScene).instantiate()
	root.add_child(_main)
	_cam = Camera3D.new(); _cam.fov = 40.0; _cam.near = 0.05; _cam.far = 400.0
	_main.add_child(_cam)
	_wait = 16

func _shot(nm: String) -> void:
	var img := root.get_texture().get_image()
	if img: img.save_png(ProjectSettings.globalize_path(_out + "/" + nm))

func _process(_d: float) -> bool:
	if _wait > 0:
		_wait -= 1
		return false
	var qm := root.get_node("QualityManager")
	var pl := _main.get_node("RajarajaPlayer") as CharacterBody3D
	var p := pl.global_position
	match _step:
		0:
			qm.apply_preset("HIGH"); qm.apply_time_preset("Bright Daytime")
			pl.face_point(p + Vector3(0, 0, 4))
			_cam.fov = 38.0; _cam.current = true
			_cam.global_position = p + Vector3(0.14, 1.72, 1.25)
			_cam.look_at(p + Vector3(0, 1.56, 0), Vector3.UP)
			_wait = 8
		1:
			_shot("hero_front_closeup.png")
			_cam.fov = 38.0
			_cam.global_position = p + Vector3(-1.25, 1.70, 0.15)
			_cam.look_at(p + Vector3(0, 1.58, 0), Vector3.UP)
			_wait = 8
		2:
			_shot("hero_side_closeup.png")
			_cam.fov = 48.0
			_cam.global_position = p + Vector3(0.55, 1.20, 2.75)
			_cam.look_at(p + Vector3(0, 0.98, 0), Vector3.UP)
			_wait = 8
		3:
			_shot("hero_full_body.png")
			print("HERO_WIP_DONE")
			quit(0); return true
	_step += 1
	return false
