shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, specular_schlick_ggx;
// V3.1 Kaveri river water shader:
// - Uses 6 non-collinear analytical Gerstner/harmonic wave ripples (ZERO integer-cell grid creases & ZERO zebra stripes!)
// - Uses vertex COLOR.r = true world-space depth factor (0.0 at wet bank -> 1.0 deep midstream)

uniform vec4 shallow_color : source_color = vec4(0.16, 0.25, 0.18, 0.56);
uniform vec4 deep_color : source_color = vec4(0.05, 0.14, 0.17, 0.90);
uniform vec4 sky_tint : source_color = vec4(0.46, 0.58, 0.66, 1.0);
uniform float flow_speed : hint_range(0.05, 1.2) = 0.42;

float wave_h(vec2 p, float t) {
	float h = 0.0;
	h += sin(dot(p, vec2(0.73, 0.42)) * 1.15 + t * 1.45) * 0.22;
	h += sin(dot(p, vec2(-0.54, 0.84)) * 1.68 + t * 1.12) * 0.18;
	h += sin(dot(p, vec2(0.91, -0.41)) * 2.35 - t * 1.88) * 0.14;
	h += sin(dot(p, vec2(-0.32, -0.95)) * 3.10 + t * 2.25) * 0.10;
	h += sin(dot(p, vec2(0.48, 0.88)) * 4.42 - t * 2.60) * 0.07;
	h += sin(dot(p, vec2(-0.85, 0.52)) * 5.85 + t * 3.15) * 0.05;
	return h;
}

vec2 wave_grad(vec2 p, float t) {
	vec2 g = vec2(0.0);
	g += vec2(0.73, 0.42) * 1.15 * cos(dot(p, vec2(0.73, 0.42)) * 1.15 + t * 1.45) * 0.22;
	g += vec2(-0.54, 0.84) * 1.68 * cos(dot(p, vec2(-0.54, 0.84)) * 1.68 + t * 1.12) * 0.18;
	g += vec2(0.91, -0.41) * 2.35 * cos(dot(p, vec2(0.91, -0.41)) * 2.35 - t * 1.88) * 0.14;
	g += vec2(-0.32, -0.95) * 3.10 * cos(dot(p, vec2(-0.32, -0.95)) * 3.10 + t * 2.25) * 0.10;
	g += vec2(0.48, 0.88) * 4.42 * cos(dot(p, vec2(0.48, 0.88)) * 4.42 - t * 2.60) * 0.07;
	g += vec2(-0.85, 0.52) * 5.85 * cos(dot(p, vec2(-0.85, 0.52)) * 5.85 + t * 3.15) * 0.05;
	return g;
}

varying vec3 v_world_pos;

void vertex() {
	vec4 wp = MODEL_MATRIX * vec4(VERTEX, 1.0);
	v_world_pos = wp.xyz;
	VERTEX.y += wave_h(wp.xz * 0.65, TIME * flow_speed) * 0.038 * smoothstep(0.0, 0.35, COLOR.r);
}

void fragment() {
	float t = TIME * flow_speed;
	float depth_t = clamp(COLOR.r, 0.0, 1.0);
	vec2 g = wave_grad(v_world_pos.xz * 0.65, t) * 0.11;
	vec3 n_world = normalize(vec3(-g.x, 1.0, -g.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	float fresnel = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 3.6);
	vec3 water_col = mix(shallow_color.rgb, deep_color.rgb, smoothstep(0.06, 0.78, depth_t));
	vec3 col = mix(water_col, sky_tint.rgb, fresnel * 0.46);

	// Delicate organic lapping foam right at shallow shoreline edge
	float h_sh = wave_h(v_world_pos.xz * 0.9, t);
	float edge_foam = (1.0 - smoothstep(0.01, 0.18, depth_t)) * smoothstep(0.05, 0.42, h_sh);
	col = mix(col, vec3(0.72, 0.74, 0.68), edge_foam * 0.34);

	float alpha_edge = smoothstep(0.0, 0.18, depth_t);
	ALBEDO = col;
	METALLIC = 0.04;
	ROUGHNESS = mix(0.08, 0.22, edge_foam);
	SPECULAR = 0.78;
	ALPHA = mix(shallow_color.a, deep_color.a, depth_t) * alpha_edge;
}
