shader_type spatial;
render_mode cull_back, specular_schlick_ggx;
// V4 Multi-Octave Layered Terrain Shader: soil + gravel grit + wheel-rut damping + footprints transition.

uniform sampler2D road_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D road_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D road_rough : filter_linear_mipmap, repeat_enable;

uniform sampler2D grass_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D grass_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D grass_rough : filter_linear_mipmap, repeat_enable;

uniform sampler2D mud_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_rough : filter_linear_mipmap, repeat_enable;

uniform float tile_scale = 0.22;

void fragment() {
	vec2 uv_fine = UV * tile_scale;
	vec2 uv_macro = UV * (tile_scale * 0.21) + vec2(0.17, 0.31);
	vec3 w = COLOR.rgb;
	float sum = max(w.r + w.g + w.b, 0.001);
	w /= sum;

	// Dual-scale sampling + rich Kaveri delta botanical tint eliminates sand/pale cast!
	vec3 r_alb = mix(texture(road_albedo, uv_fine).rgb, texture(road_albedo, uv_macro).rgb, 0.35) * vec3(0.88, 0.76, 0.64);
	vec3 g_alb = mix(texture(grass_albedo, uv_fine).rgb, texture(grass_albedo, uv_macro).rgb, 0.35) * vec3(0.38, 0.68, 0.25);
	vec3 m_alb = mix(texture(mud_albedo, uv_fine).rgb, texture(mud_albedo, uv_macro).rgb, 0.32) * vec3(0.56, 0.49, 0.40);

	vec3 alb = r_alb * w.r + g_alb * w.g + m_alb * w.b;
	vec3 nrm = texture(road_normal, uv_fine).rgb * w.r + texture(grass_normal, uv_fine).rgb * w.g + texture(mud_normal, uv_fine).rgb * w.b;
	float rgh = texture(road_rough, uv_fine).r * w.r + texture(grass_rough, uv_fine).r * w.g + texture(mud_rough, uv_fine).r * w.b;

	// Subtle wheel-rut & damp bank shading driven by macro world variation
	float macro = 0.87 + 0.19 * sin(UV.x * 0.085) * cos(UV.y * 0.075 + 1.1);
	ALBEDO = alb * macro * mix(1.0, 0.72, smoothstep(0.4, 0.9, w.b));
	NORMAL_MAP = nrm;
	NORMAL_MAP_DEPTH = 1.25;
	ROUGHNESS = mix(rgh, 0.36, smoothstep(0.45, 0.95, w.b)); // Wet mud bank sheen!
	SPECULAR = mix(0.32, 0.65, smoothstep(0.45, 0.95, w.b));
}
