shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Subtle wind sway for palms, broadleaf canopies & reeds (keeps roots anchored at y <= 0.4).

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform vec4 tint : source_color = vec4(1.0);
uniform float wind_strength : hint_range(0.0, 0.35) = 0.085;
uniform float wind_speed : hint_range(0.2, 3.0) = 1.25;
uniform float roughness_val : hint_range(0.2, 1.0) = 0.78;

void vertex() {
	float h_fac = clamp((VERTEX.y - 0.5) / 5.5, 0.0, 1.0);
	float phase = TIME * wind_speed + MODEL_MATRIX[3].x * 0.37 + MODEL_MATRIX[3].z * 0.29;
	VERTEX.x += sin(phase + VERTEX.y * 0.6) * wind_strength * h_fac * h_fac;
	VERTEX.z += cos(phase * 0.8 + VERTEX.x * 0.5) * wind_strength * 0.55 * h_fac * h_fac;
}

void fragment() {
	vec4 c = texture(albedo_tex, UV) * tint;
	ALBEDO = c.rgb;
	ROUGHNESS = roughness_val;
	SPECULAR = 0.22;
}
