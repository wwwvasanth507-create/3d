shader_type spatial;
render_mode cull_back, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roughness_tex : filter_linear_mipmap, repeat_enable;
uniform float uv_scale = 0.16;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform float road_line_mode : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	vec2 uv = UV * uv_scale;
	vec3 base = texture(albedo_tex, uv).rgb;
	float rough = texture(roughness_tex, uv).r;

	// Darken asphalt & add mirror-like puddles when wet
	float puddle = smoothstep(0.35, 0.72, sin(UV.x * 0.21) * cos(UV.y * 0.19) * 0.5 + 0.5);
	float w = wetness * (0.45 + 0.55 * puddle);
	base *= mix(1.0, 0.52, w);
	rough = mix(rough, 0.07, w);

	ALBEDO = base;
	ROUGHNESS = rough;
	METALLIC = mix(0.0, 0.12, w);
	SPECULAR = mix(0.45, 0.92, w);
}
