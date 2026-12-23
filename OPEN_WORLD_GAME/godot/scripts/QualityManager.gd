extends Node

signal preset_changed(preset_name: String)

const PRESETS := ["Low", "Medium", "High", "Ultra"]

var current_preset: String = "High"
var world_env: WorldEnvironment = null
var sun_light: DirectionalLight3D = null

func _ready() -> void:
	if OS.has_feature("android") or OS.has_feature("mobile"):
		current_preset = "Low"
	else:
		current_preset = "High"

func register_scene_refs(env_node: WorldEnvironment, light_node: DirectionalLight3D) -> void:
	world_env = env_node
	sun_light = light_node
	apply_preset(current_preset)

func apply_preset(preset_name: String) -> void:
	if not PRESETS.has(preset_name):
		return
	current_preset = preset_name
	var vp := get_viewport()
	match preset_name:
		"Low":
			if vp:
				vp.scaling_3d_scale = 0.72
				vp.msaa_3d = Viewport.MSAA_DISABLED
			Engine.max_fps = 30 if OS.has_feature("android") else 60
			if is_instance_valid(sun_light):
				sun_light.shadow_enabled = true
				sun_light.directional_shadow_max_distance = 55.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = false
				world_env.environment.glow_enabled = false
				world_env.environment.fog_enabled = true
		"Medium":
			if vp:
				vp.scaling_3d_scale = 0.88
				vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 60
			if is_instance_valid(sun_light):
				sun_light.shadow_enabled = true
				sun_light.directional_shadow_max_distance = 90.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = false
				world_env.environment.glow_enabled = true
				world_env.environment.fog_enabled = true
		"High":
			if vp:
				vp.scaling_3d_scale = 1.0
				vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 0
			if is_instance_valid(sun_light):
				sun_light.shadow_enabled = true
				sun_light.directional_shadow_max_distance = 135.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = true
				world_env.environment.glow_enabled = true
				world_env.environment.fog_enabled = true
		"Ultra":
			if vp:
				vp.scaling_3d_scale = 1.0
				vp.msaa_3d = Viewport.MSAA_4X
			Engine.max_fps = 0
			if is_instance_valid(sun_light):
				sun_light.shadow_enabled = true
				sun_light.directional_shadow_max_distance = 190.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = true
				world_env.environment.glow_enabled = true
				world_env.environment.fog_enabled = true
	preset_changed.emit(current_preset)

func cycle_preset() -> void:
	var idx := PRESETS.find(current_preset)
	apply_preset(PRESETS[(idx + 1) % PRESETS.size()])
