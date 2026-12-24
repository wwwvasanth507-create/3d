shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;

uniform vec4 shallow_color : source_color = vec4(0.11, 0.24, 0.20, 0.84);
uniform vec4 deep_color : source_color = vec4(0.04, 0.11, 0.13, 0.96);
uniform vec4 sky_tint : source_color = vec4(0.58, 0.66, 0.72, 1.0);
uniform float wave_speed : hint_range(0.05, 1.5) = 0.42;
uniform float wave_amp : hint_range(0.0, 0.25) = 0.05;

float wave_h(vec2 p, float t) {
	float h = sin(p.x * 0.7 + t * 1.4) * 0.35;
	h += cos(p.y * 0.48 - t * 1.1 + p.x * 0.2) * 0.35;
	h += sin((p.x + p.y) * 1.65 + t * 2.2) * 0.18;
	h += cos((p.x * 2.3 - p.y * 1.9) - t * 2.6) * 0.12;
	return h;
}

void vertex() {
	float t = TIME * wave_speed;
	VERTEX.y += wave_h(VERTEX.xz * 0.5, t) * wave_amp;
}

void fragment() {
	float t = TIME * wave_speed;
	vec2 p = UV * 24.0;
	float e = 0.12;
	float h0 = wave_h(p, t);
	float hx = wave_h(p + vec2(e, 0.0), t);
	float hz = wave_h(p + vec2(0.0, e), t);
	vec3 n_world = normalize(vec3(-(hx - h0) * 1.1, 1.0, -(hz - h0) * 1.1));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	float fresnel = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 3.6);
	float edge_foam = smoothstep(0.0, 0.08, min(UV.x, 1.0 - UV.x));
	vec3 water_col = mix(deep_color.rgb, shallow_color.rgb, clamp(0.28 + (1.0 - edge_foam) * 0.65, 0.0, 1.0));
	vec3 col = mix(water_col, sky_tint.rgb, fresnel * 0.58);
	// Subtle riverbank shoreline foam line
	float foam = (1.0 - edge_foam) * smoothstep(0.0, 0.65, 0.5 + 0.5 * h0);
	col = mix(col, vec3(0.76, 0.78, 0.74), foam * 0.42);

	ALBEDO = col;
	METALLIC = 0.08;
	ROUGHNESS = mix(0.06, 0.18, foam);
	SPECULAR = 0.85;
	ALPHA = mix(deep_color.a, 0.90, fresnel);
}
