extends Node3D
## Dynamic weather controller: Clear / Overcast / Rain + GPU rain particles + wet road modulation.

const STATES := ["Clear", "Overcast", "Rain"]

var _state_idx: int = 0
var _rain_particles: GPUParticles3D = null
var _road_material: ShaderMaterial = null
var _target_wetness: float = 0.0
var _current_wetness: float = 0.0

func _ready() -> void:
	GameState.weather_node = self
	_build_rain_particles()

func register_road_material(mat: ShaderMaterial) -> void:
	_road_material = mat

func _build_rain_particles() -> void:
	_rain_particles = GPUParticles3D.new()
	_rain_particles.name = "RainParticles"
	_rain_particles.amount = 1400 if not OS.has_feature("android") else 450
	_rain_particles.lifetime = 0.75
	_rain_particles.emitting = false
	_rain_particles.local_coords = false
	_rain_particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(24.0, 2.0, 24.0)
	pm.direction = Vector3(0.08, -1.0, 0.04)
	pm.spread = 3.0
	pm.initial_velocity_min = 24.0
	pm.initial_velocity_max = 32.0
	pm.gravity = Vector3(0.0, -9.8, 0.0)
	_rain_particles.process_material = pm

	var bm := BoxMesh.new()
	bm.size = Vector3(0.025, 0.75, 0.025)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.76, 0.85, 0.96, 0.42)
	bm.material = mat
	_rain_particles.draw_pass_1 = bm

	add_child(_rain_particles)

func cycle_weather() -> void:
	_state_idx = (_state_idx + 1) % STATES.size()
	set_weather_by_name(STATES[_state_idx])
	GameState.notify("Weather: " + STATES[_state_idx])

func set_weather_by_name(name_str: String) -> void:
	var idx: int = STATES.find(name_str)
	if idx < 0:
		return
	_state_idx = idx
	var w: String = STATES[idx]
	GameState.current_weather = w
	_target_wetness = 1.0 if w == "Rain" else (0.28 if w == "Overcast" else 0.0)
	if _rain_particles:
		_rain_particles.emitting = (w == "Rain")
	AudioSynth.set_rain_intensity(1.0 if w == "Rain" else 0.0)
	GameState.weather_changed.emit(w)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_weather") and not get_tree().paused:
		cycle_weather()

func _process(delta: float) -> void:
	# Follow active camera so rain covers the player/vehicle smoothly
	var cam := get_viewport().get_camera_3d()
	if cam and _rain_particles:
		_rain_particles.global_position = cam.global_position + Vector3(0.0, 14.0, 0.0)

	# Smoothly wet or dry asphalt roads
	var rate := 0.25 if _target_wetness > _current_wetness else 0.12
	_current_wetness = move_toward(_current_wetness, _target_wetness, rate * delta)
	if _road_material:
		_road_material.set_shader_parameter("wetness", _current_wetness)
