extends Node
## Dynamic 24-hour day/night cycle controlling sun, sky, fog, streetlights, and headlights.

@export var time_scale: float = 0.14 # Game hours per real second (~3 min full cycle)
@export var auto_advance: bool = true

var sun_light: DirectionalLight3D = null
var world_env: WorldEnvironment = null
var sky_mat: ProceduralSkyMaterial = null
var street_lights: Array[Light3D] = []
var hour: float = 10.5

func _ready() -> void:
	GameState.day_night_node = self
	hour = GameState.time_of_day

func configure(light: DirectionalLight3D, env: WorldEnvironment, lamps: Array[Light3D]) -> void:
	sun_light = light
	world_env = env
	street_lights = lamps
	if env and env.environment and env.environment.sky and env.environment.sky.sky_material is ProceduralSkyMaterial:
		sky_mat = env.environment.sky.sky_material as ProceduralSkyMaterial
	_apply_lighting()

func set_hour(h: float) -> void:
	hour = fposmod(h, 24.0)
	GameState.time_of_day = hour
	_apply_lighting()

func _process(delta: float) -> void:
	if auto_advance and not get_tree().paused:
		hour = fposmod(hour + time_scale * delta, 24.0)
		GameState.time_of_day = hour
		_apply_lighting()

func _apply_lighting() -> void:
	# Sun elevation: 6:00 = horizon, 12:00 = zenith, 18:00 = horizon
	var sun_phase := (hour - 6.0) / 12.0 * PI
	var elev := sin(sun_phase)
	var azimuth := (hour / 24.0) * TAU - PI * 0.5
	var is_night := elev < 0.05

	if is_instance_valid(sun_light):
		var pitch := clampf(-asin(clampf(elev, -1.0, 1.0)), -1.45, 0.25)
		sun_light.rotation = Vector3(pitch, azimuth, 0.0)
		if elev > 0.25:
			sun_light.light_color = Color(1.0, 0.96, 0.89)
			sun_light.light_energy = lerpf(0.9, 1.75, clampf(elev, 0.0, 1.0))
		elif elev > -0.05:
			var t := clampf((elev + 0.05) / 0.30, 0.0, 1.0)
			sun_light.light_color = Color(0.98, 0.48, 0.24).lerp(Color(1.0, 0.92, 0.78), t)
			sun_light.light_energy = lerpf(0.18, 0.95, t)
		else:
			sun_light.light_color = Color(0.32, 0.42, 0.65)
			sun_light.light_energy = 0.20

	var weather_dim := 0.58 if GameState.current_weather == "Rain" else (0.78 if GameState.current_weather == "Overcast" else 1.0)
	if is_instance_valid(sun_light):
		sun_light.light_energy *= weather_dim

	if sky_mat:
		if elev > 0.2:
			sky_mat.sky_top_color = Color(0.18, 0.42, 0.78).darkened(1.0 - weather_dim)
			sky_mat.sky_horizon_color = Color(0.64, 0.77, 0.91).darkened((1.0 - weather_dim) * 0.7)
		elif elev > -0.08:
			sky_mat.sky_top_color = Color(0.14, 0.19, 0.38)
			sky_mat.sky_horizon_color = Color(0.92, 0.50, 0.30)
		else:
			sky_mat.sky_top_color = Color(0.02, 0.04, 0.10)
			sky_mat.sky_horizon_color = Color(0.06, 0.09, 0.16)

	if is_instance_valid(world_env) and world_env.environment:
		var env := world_env.environment
		env.ambient_light_energy = lerpf(0.28, 0.65, clampf(elev + 0.2, 0.0, 1.0)) * weather_dim
		env.fog_density = 0.0048 if GameState.current_weather == "Rain" else (0.0028 if GameState.current_weather == "Overcast" else 0.0014)
		env.fog_light_color = sky_mat.sky_horizon_color if sky_mat else Color(0.5, 0.6, 0.75)

	# Streetlights & car headlights auto-on at night or during rain
	var lamps_on := is_night or GameState.current_weather == "Rain"
	for l in street_lights:
		if is_instance_valid(l):
			l.visible = lamps_on
	if is_instance_valid(GameState.vehicle_node) and GameState.vehicle_node.has_method("set_headlights"):
		GameState.vehicle_node.set_headlights(lamps_on)
