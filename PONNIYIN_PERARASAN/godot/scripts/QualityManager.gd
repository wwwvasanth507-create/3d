extends Node

const PRESETS := ["Low", "Medium", "High", "Ultra"]
var current_preset: String = "High"
var world_env: WorldEnvironment = null
var sun_light: DirectionalLight3D = null

func _ready() -> void:
	current_preset = "Low" if OS.has_feature("android") else "High"

func register_scene(env_n: WorldEnvironment, sun_n: DirectionalLight3D) -> void:
	world_env = env_n
	sun_light = sun_n
	apply_preset(current_preset)

func apply_preset(p: String) -> void:
	if not PRESETS.has(p):
		return
	current_preset = p
	var vp := get_viewport()
	match p:
		"Low":
			if vp: vp.scaling_3d_scale = 0.72; vp.msaa_3d = Viewport.MSAA_DISABLED
			Engine.max_fps = 30 if OS.has_feature("android") else 60
			if is_instance_valid(sun_light): sun_light.directional_shadow_max_distance = 55.0
			if is_instance_valid(world_env) and world_env.environment: world_env.environment.ssao_enabled = false
		"Medium":
			if vp: vp.scaling_3d_scale = 0.88; vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 60
			if is_instance_valid(sun_light): sun_light.directional_shadow_max_distance = 90.0
			if is_instance_valid(world_env) and world_env.environment: world_env.environment.ssao_enabled = false
		"High":
			if vp: vp.scaling_3d_scale = 1.0; vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 0
			if is_instance_valid(sun_light): sun_light.directional_shadow_max_distance = 135.0
			if is_instance_valid(world_env) and world_env.environment: world_env.environment.ssao_enabled = true
		"Ultra":
			if vp: vp.scaling_3d_scale = 1.0; vp.msaa_3d = Viewport.MSAA_4X
			Engine.max_fps = 0
			if is_instance_valid(sun_light): sun_light.directional_shadow_max_distance = 185.0
			if is_instance_valid(world_env) and world_env.environment: world_env.environment.ssao_enabled = true

func cycle_preset() -> void:
	apply_preset(PRESETS[(PRESETS.find(current_preset) + 1) % PRESETS.size()])
