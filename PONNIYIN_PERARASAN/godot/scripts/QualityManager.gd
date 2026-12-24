extends Node

signal preset_changed(name_str: String)
signal time_preset_changed(name_str: String)

const PRESETS := ["HIGH", "MEDIUM", "LOW"]
const TIME_PRESETS := ["Morning", "Afternoon", "Golden Evening"]

var current_preset: String = "HIGH"
var current_time_preset: String = "Golden Evening"
var world_env: WorldEnvironment = null
var sun_light: DirectionalLight3D = null
var sky_mat: ShaderMaterial = null
var refl_probe: ReflectionProbe = null
var lamp_lights: Array[Light3D] = []

func _ready() -> void:
	current_preset = "LOW" if OS.has_feature("android") else "HIGH"

func register_scene(env_n: WorldEnvironment, sun_n: DirectionalLight3D, s_mat: ShaderMaterial, rp: ReflectionProbe, lamps: Array[Light3D]) -> void:
	world_env = env_n
	sun_light = sun_n
	sky_mat = s_mat
	refl_probe = rp
	lamp_lights = lamps
	apply_preset(current_preset)
	apply_time_preset(current_time_preset)

func apply_preset(p: String) -> void:
	var up := p.to_upper()
	if not PRESETS.has(up):
		return
	current_preset = up
	var vp := get_viewport()
	match up:
		"LOW":
			if vp:
				vp.scaling_3d_scale = 0.72 if OS.has_feature("android") else 0.80
				vp.msaa_3d = Viewport.MSAA_DISABLED
			Engine.max_fps = 30 if OS.has_feature("android") else 60
			if is_instance_valid(sun_light):
				sun_light.directional_shadow_max_distance = 52.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = false
				world_env.environment.glow_enabled = false
				world_env.environment.fog_enabled = true
			if is_instance_valid(refl_probe):
				refl_probe.visible = false
		"MEDIUM":
			if vp:
				vp.scaling_3d_scale = 0.90
				vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 0
			if is_instance_valid(sun_light):
				sun_light.directional_shadow_max_distance = 92.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = false
				world_env.environment.glow_enabled = true
				world_env.environment.fog_enabled = true
			if is_instance_valid(refl_probe):
				refl_probe.visible = true
		"HIGH":
			if vp:
				vp.scaling_3d_scale = 1.0
				vp.msaa_3d = Viewport.MSAA_2X
			Engine.max_fps = 0
			if is_instance_valid(sun_light):
				sun_light.directional_shadow_max_distance = 140.0
				sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
			if is_instance_valid(world_env) and world_env.environment:
				world_env.environment.ssao_enabled = true
				world_env.environment.ssao_radius = 1.35
				world_env.environment.ssao_intensity = 1.8
				world_env.environment.glow_enabled = true
				world_env.environment.fog_enabled = true
			if is_instance_valid(refl_probe):
				refl_probe.visible = true
	preset_changed.emit(current_preset)

func apply_time_preset(tp: String) -> void:
	if not TIME_PRESETS.has(tp):
		return
	current_time_preset = tp
	if not is_instance_valid(sun_light) or not is_instance_valid(world_env):
		return
	var env := world_env.environment
	var lamps_energy := 2.4
	match tp:
		"Morning":
			sun_light.rotation_degrees = Vector3(-24.0, 52.0, 0.0)
			sun_light.light_color = Color(1.0, 0.91, 0.78)
			sun_light.light_energy = 1.32
			env.ambient_light_energy = 0.52
			env.fog_light_color = Color(0.76, 0.79, 0.84)
			env.fog_density = 0.0028
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.18, 0.42, 0.76))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.84, 0.80, 0.72))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.93, 0.76))
			lamps_energy = 2.0
		"Afternoon":
			sun_light.rotation_degrees = Vector3(-52.0, -28.0, 0.0)
			sun_light.light_color = Color(1.0, 0.96, 0.88)
			sun_light.light_energy = 1.42
			env.ambient_light_energy = 0.58
			env.fog_light_color = Color(0.72, 0.80, 0.88)
			env.fog_density = 0.0018
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.12, 0.36, 0.72))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.74, 0.82, 0.90))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.96, 0.86))
			lamps_energy = 0.8
		"Golden Evening":
			sun_light.rotation_degrees = Vector3(-19.0, -56.0, 0.0)
			sun_light.light_color = Color(1.0, 0.76, 0.46)
			sun_light.light_energy = 1.48
			env.ambient_light_energy = 0.44
			env.fog_light_color = Color(0.82, 0.64, 0.48)
			env.fog_density = 0.0032
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.14, 0.24, 0.52))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.92, 0.60, 0.36))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.78, 0.42))
			lamps_energy = 4.6
	for l in lamp_lights:
		if is_instance_valid(l):
			l.light_energy = lamps_energy
	time_preset_changed.emit(tp)

func cycle_preset() -> void:
	apply_preset(PRESETS[(PRESETS.find(current_preset) + 1) % PRESETS.size()])

func cycle_time_preset() -> void:
	apply_time_preset(TIME_PRESETS[(TIME_PRESETS.find(current_time_preset) + 1) % TIME_PRESETS.size()])
