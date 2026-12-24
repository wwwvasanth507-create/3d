shader_type spatial;
render_mode cull_back, specular_schlick_ggx;

uniform sampler2D road_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D road_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D road_rough : filter_linear_mipmap, repeat_enable;

uniform sampler2D grass_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D grass_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D grass_rough : filter_linear_mipmap, repeat_enable;

uniform sampler2D mud_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_rough : filter_linear_mipmap, repeat_enable;

uniform float tile_scale = 0.16;

void fragment() {
	vec2 uv = UV * tile_scale;
	vec3 w = COLOR.rgb;
	float sum = max(w.r + w.g + w.b, 0.001);
	w /= sum;

	vec3 alb = texture(road_albedo, uv).rgb * w.r
		+ texture(grass_albedo, uv).rgb * w.g
		+ texture(mud_albedo, uv).rgb * w.b;

	vec3 nrm = texture(road_normal, uv).rgb * w.r
		+ texture(grass_normal, uv).rgb * w.g
		+ texture(mud_normal, uv).rgb * w.b;

	float rgh = texture(road_rough, uv).r * w.r
		+ texture(grass_rough, uv).r * w.g
		+ texture(mud_rough, uv).r * w.b;

	// Subtle macro organic variation so tiling never repeats visibly
	float macro = 0.88 + 0.18 * sin(UV.x * 0.09) * cos(UV.y * 0.08 + 1.2);
	ALBEDO = alb * macro;
	NORMAL_MAP = nrm;
	NORMAL_MAP_DEPTH = 1.15;
	ROUGHNESS = rgh;
	SPECULAR = 0.35;
}
