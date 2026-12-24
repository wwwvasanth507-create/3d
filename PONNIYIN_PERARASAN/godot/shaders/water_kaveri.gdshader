shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, specular_schlick_ggx;
// V6 Kaveri River Water Shader:
// - Screen-space refraction (hint_screen_texture) distorting submerged Padithurai stone steps & pebbles
// - 6 non-collinear harmonic wave swells + fine micro-ripples + shallow riverbed caustic glints
// - Vertex COLOR.r = true world-space water depth factor (0.0 wet bank -> 1.0 deep midstream)

uniform sampler2D SCREEN_TEXTURE : hint_screen_texture, filter_linear_mipmap;
uniform vec4 shallow_color : source_color = vec4(0.14, 0.24, 0.16, 0.42);
uniform vec4 deep_color : source_color = vec4(0.04, 0.12, 0.15, 0.90);
uniform vec4 sky_tint : source_color = vec4(0.56, 0.66, 0.72, 1.0);
uniform float flow_speed : hint_range(0.05, 1.2) = 0.44;
uniform float refraction_strength : hint_range(0.0, 0.06) = 0.022;

float wave_h(vec2 p, float t) {
	float h = 0.0;
	h += sin(dot(p, vec2(0.73, 0.42)) * 1.15 + t * 1.45) * 0.22;
	h += sin(dot(p, vec2(-0.54, 0.84)) * 1.68 + t * 1.12) * 0.18;
	h += sin(dot(p, vec2(0.91, -0.41)) * 2.35 - t * 1.88) * 0.14;
	h += sin(dot(p, vec2(-0.32, -0.95)) * 3.10 + t * 2.25) * 0.10;
	h += sin(dot(p, vec2(0.48, 0.88)) * 4.42 - t * 2.60) * 0.07;
	h += sin(dot(p, vec2(-0.85, 0.52)) * 6.85 + t * 3.45) * 0.05;
	return h;
}

vec2 wave_grad(vec2 p, float t) {
	vec2 g = vec2(0.0);
	g += vec2(0.73, 0.42) * 1.15 * cos(dot(p, vec2(0.73, 0.42)) * 1.15 + t * 1.45) * 0.22;
	g += vec2(-0.54, 0.84) * 1.68 * cos(dot(p, vec2(-0.54, 0.84)) * 1.68 + t * 1.12) * 0.18;
	g += vec2(0.91, -0.41) * 2.35 * cos(dot(p, vec2(0.91, -0.41)) * 2.35 - t * 1.88) * 0.14;
	g += vec2(-0.32, -0.95) * 3.10 * cos(dot(p, vec2(-0.32, -0.95)) * 3.10 + t * 2.25) * 0.10;
	g += vec2(0.48, 0.88) * 4.42 * cos(dot(p, vec2(0.48, 0.88)) * 4.42 - t * 2.60) * 0.07;
	g += vec2(-0.85, 0.52) * 6.85 * cos(dot(p, vec2(-0.85, 0.52)) * 6.85 + t * 3.45) * 0.05;
	return g;
}

varying vec3 v_world_pos;

void vertex() {
	vec4 wp = MODEL_MATRIX * vec4(VERTEX, 1.0);
	v_world_pos = wp.xyz;
	VERTEX.y += wave_h(wp.xz * 0.65, TIME * flow_speed) * 0.036 * smoothstep(0.0, 0.35, COLOR.r);
}

void fragment() {
	float t = TIME * flow_speed;
	float depth_t = clamp(COLOR.r, 0.0, 1.0);
	vec2 g = wave_grad(v_world_pos.xz * 0.72, t) * 0.13;
	vec3 n_world = normalize(vec3(-g.x, 1.0, -g.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	// Screen-space underwater refraction of ghat steps & stones blended cleanly via depth
	vec2 ref_uv = clamp(SCREEN_UV + g * refraction_strength * smoothstep(0.0, 0.25, depth_t), vec2(0.002), vec2(0.998));
	vec3 under_col = texture(SCREEN_TEXTURE, ref_uv).rgb;

	float fresnel = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 3.4);
	vec3 water_col = mix(shallow_color.rgb, deep_color.rgb, smoothstep(0.06, 0.76, depth_t));
	float caustic = pow(max(0.0, wave_h(v_world_pos.xz * 1.4, t * 1.2) + 0.3), 2.5) * (1.0 - smoothstep(0.05, 0.55, depth_t));
	vec3 body_col = mix(under_col * mix(vec3(0.88, 0.94, 0.86), water_col, smoothstep(0.04, 0.68, depth_t)), water_col, mix(0.28, 0.86, depth_t));
	body_col += vec3(0.22, 0.20, 0.14) * caustic * 0.35;

	vec3 col = mix(body_col, sky_tint.rgb, fresnel * 0.44);

	float h_sh = wave_h(v_world_pos.xz * 0.95, t);
	float edge_foam = (1.0 - smoothstep(0.01, 0.16, depth_t)) * smoothstep(0.06, 0.40, h_sh);
	col = mix(col, vec3(0.76, 0.76, 0.70), edge_foam * 0.30);

	float alpha_edge = smoothstep(0.0, 0.16, depth_t);
	ALBEDO = col;
	METALLIC = 0.04;
	ROUGHNESS = mix(0.05, 0.20, edge_foam);
	SPECULAR = 0.85;
	ALPHA = mix(shallow_color.a, 0.96, depth_t) * alpha_edge;
}
