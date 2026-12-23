shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;

uniform vec4 shallow_color : source_color = vec4(0.08, 0.34, 0.42, 0.82);
uniform vec4 deep_color : source_color = vec4(0.03, 0.12, 0.22, 0.94);
uniform float wave_speed : hint_range(0.05, 2.0) = 0.45;
uniform float wave_strength : hint_range(0.0, 0.4) = 0.08;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.06;

void vertex() {
	float t = TIME * wave_speed;
	float h = sin(VERTEX.x * 0.28 + t * 2.1) * 0.06 + cos(VERTEX.z * 0.24 - t * 1.7) * 0.06;
	VERTEX.y += h;
}

void fragment() {
	float t = TIME * wave_speed;
	float w1 = sin(UV.x * 36.0 + t * 2.4 + sin(UV.y * 18.0 + t));
	float w2 = cos(UV.y * 42.0 - t * 2.0 + cos(UV.x * 20.0 - t));
	vec3 n = normalize(vec3((w1 + w2) * wave_strength, 1.0, (w1 - w2) * wave_strength));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	float fresnel = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 3.2);
	vec3 col = mix(deep_color.rgb, shallow_color.rgb, clamp(0.35 + fresnel * 0.65, 0.0, 1.0));
	ALBEDO = col;
	METALLIC = 0.15;
	ROUGHNESS = roughness_val + (1.0 - fresnel) * 0.06;
	ALPHA = mix(deep_color.a, shallow_color.a, 0.5);
}
