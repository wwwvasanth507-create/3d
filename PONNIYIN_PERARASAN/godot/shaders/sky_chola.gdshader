shader_type sky;

uniform vec3 sky_top_color : source_color = vec3(0.14, 0.34, 0.68);
uniform vec3 sky_horizon_color : source_color = vec3(0.86, 0.72, 0.56);
uniform vec3 ground_color : source_color = vec3(0.20, 0.17, 0.13);
uniform vec3 sun_color : source_color = vec3(1.0, 0.90, 0.68);
uniform float cloud_density : hint_range(0.0, 1.0) = 0.45;
uniform float cloud_speed : hint_range(0.0, 0.05) = 0.006;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i + vec2(0.0, 0.0)), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise2(p);
		p *= 2.07;
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float up = clamp(d.y, 0.0, 1.0);
	float horizon_band = pow(1.0 - up, 3.2);
	vec3 base_sky = mix(sky_top_color, sky_horizon_color, horizon_band);

	if (d.y < 0.0) {
		base_sky = mix(sky_horizon_color * 0.72, ground_color, clamp(-d.y * 4.5, 0.0, 1.0));
	} else {
		// Soft drifting cumulus clouds
		vec2 cuv = d.xz / (d.y + 0.16) * 1.45 + vec2(TIME * cloud_speed, TIME * cloud_speed * 0.45);
		float n = fbm(cuv);
		float c = smoothstep(1.0 - cloud_density, 0.92, n) * smoothstep(0.02, 0.22, d.y);
		vec3 cloud_col = mix(sky_horizon_color * 0.92, vec3(1.0, 0.97, 0.91), 0.65);
		base_sky = mix(base_sky, cloud_col, c * 0.72);
	}

	// Radiant sun disk & Mie atmospheric glow
	if (LIGHT0_ENABLED) {
		float sun_dot = max(dot(d, LIGHT0_DIRECTION), 0.0);
		float halo = pow(sun_dot, 12.0) * 0.36;
		float inner = pow(sun_dot, 96.0) * 0.85;
		float disk = smoothstep(0.9990, 0.9996, sun_dot) * 4.5;
		base_sky += sun_color * (halo + inner + disk) * smoothstep(-0.08, 0.08, d.y);
	}

	COLOR = base_sky;
}
