extends Node

signal preset_changed(name_str: String)
signal time_preset_changed(name_str: String)

const PRESETS := ["HIGH", "MEDIUM", "LOW"]
const TIME_PRESETS := ["Early Morning", "Bright Daytime", "Late Afternoon", "Golden Evening", "Night"]

var current_preset: String = "HIGH"
var current_time_preset: String = "Late Afternoon" # Natural, cinematic, NO heavy orange wash!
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
				vp.scaling_3d_scale = 0.72 if OS.has_feature("android") else 0.82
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
				world_env.environment.ssao_intensity = 1.75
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
	var lamps_e := 1.0
	match tp:
		"Early Morning":
			sun_light.rotation_degrees = Vector3(-18.0, 58.0, 0.0)
			sun_light.light_color = Color(0.98, 0.90, 0.80)
			sun_light.light_energy = 1.18
			env.ambient_light_energy = 0.50
			env.tonemap_exposure = 0.90
			env.fog_light_color = Color(0.75, 0.79, 0.86)
			env.fog_density = 0.0032
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.20, 0.38, 0.68))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.84, 0.82, 0.80))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.93, 0.80))
			lamps_e = 2.6
		"Bright Daytime":
			sun_light.rotation_degrees = Vector3(-56.0, -24.0, 0.0)
			sun_light.light_color = Color(1.0, 0.97, 0.92)
			sun_light.light_energy = 1.38
			env.ambient_light_energy = 0.58
			env.tonemap_exposure = 0.86
			env.fog_light_color = Color(0.74, 0.82, 0.90)
			env.fog_density = 0.0014
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.14, 0.38, 0.74))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.74, 0.82, 0.90))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.97, 0.88))
			lamps_e = 0.4
		"Late Afternoon":
			sun_light.rotation_degrees = Vector3(-32.0, -48.0, 0.0)
			sun_light.light_color = Color(1.0, 0.93, 0.82)
			sun_light.light_energy = 1.34
			env.ambient_light_energy = 0.52
			env.tonemap_exposure = 0.88
			env.fog_light_color = Color(0.76, 0.79, 0.82)
			env.fog_density = 0.0019
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.16, 0.36, 0.68))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.80, 0.79, 0.76))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.92, 0.78))
			lamps_e = 1.8
		"Golden Evening":
			sun_light.rotation_degrees = Vector3(-16.0, -58.0, 0.0)
			sun_light.light_color = Color(1.0, 0.82, 0.58)
			sun_light.light_energy = 1.30
			env.ambient_light_energy = 0.44
			env.tonemap_exposure = 0.88
			env.fog_light_color = Color(0.76, 0.66, 0.56)
			env.fog_density = 0.0028
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.15, 0.25, 0.52))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.86, 0.66, 0.48))
				sky_mat.set_shader_parameter("sun_color", Color(1.0, 0.84, 0.56))
			lamps_e = 4.2
		"Night":
			sun_light.rotation_degrees = Vector3(-42.0, 40.0, 0.0)
			sun_light.light_color = Color(0.42, 0.54, 0.82)
			sun_light.light_energy = 0.28
			env.ambient_light_energy = 0.22
			env.tonemap_exposure = 0.95
			env.fog_light_color = Color(0.06, 0.09, 0.16)
			env.fog_density = 0.0036
			if sky_mat:
				sky_mat.set_shader_parameter("sky_top_color", Color(0.015, 0.03, 0.08))
				sky_mat.set_shader_parameter("sky_horizon_color", Color(0.06, 0.09, 0.17))
				sky_mat.set_shader_parameter("sun_color", Color(0.72, 0.82, 1.0))
			lamps_e = 6.2
	for l in lamp_lights:
		if is_instance_valid(l):
			l.light_energy = lamps_e
	time_preset_changed.emit(tp)

func cycle_preset() -> void:
	apply_preset(PRESETS[(PRESETS.find(current_preset) + 1) % PRESETS.size()])

func cycle_time_preset() -> void:
	apply_time_preset(TIME_PRESETS[(TIME_PRESETS.find(current_time_preset) + 1) % TIME_PRESETS.size()])
