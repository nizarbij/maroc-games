shader_type spatial;
// A glass marble. The look goes through the glass, bent, and meets the twisted coloured blade in
// the middle. "look" chooses the colours.

instance uniform float look = 0.0;
uniform float radius = 0.0115;
varying vec3 inside;

const vec3 GLASS[8] = { vec3(0.62, 0.86, 0.78), vec3(0.60, 0.78, 0.95), vec3(0.93, 0.93, 0.90), vec3(0.95, 0.80, 0.50), vec3(0.70, 0.90, 0.62), vec3(0.88, 0.70, 0.86), vec3(0.55, 0.80, 0.90), vec3(0.96, 0.72, 0.60) };
const vec3 BLADE[8] = { vec3(0.95, 0.62, 0.05), vec3(0.90, 0.92, 0.95), vec3(0.85, 0.08, 0.06), vec3(0.45, 0.10, 0.03), vec3(0.04, 0.32, 0.12), vec3(0.30, 0.05, 0.40), vec3(0.03, 0.14, 0.60), vec3(0.95, 0.92, 0.84) };
const vec3 OTHER[8] = { vec3(0.05, 0.35, 0.25), vec3(0.05, 0.20, 0.70), vec3(0.05, 0.12, 0.45), vec3(0.98, 0.72, 0.15), vec3(0.95, 0.85, 0.20), vec3(0.95, 0.90, 0.95), vec3(0.95, 0.40, 0.08), vec3(0.80, 0.10, 0.10) };

void vertex() {
	inside = VERTEX / radius;
}

void fragment() {
	int i = int(look + 0.5) % 8;
	vec3 way = normalize((inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(-VIEW, 0.0)).xyz);
	vec3 place = normalize(inside);
	way = refract(way, place, 0.66);
	float far = max(0.0, -2.0 * dot(way, place));
	vec3 found = vec3(0.0);
	float seen = 0.0;
	for (int k = 0; k < 12; k++) {
		vec3 p = place + way * far * (float(k) + 0.5) / 12.0;
		float r = length(p.xz);
		float turn = atan(p.z, p.x) - p.y * 1.9;
		float blade = smoothstep(0.55, 0.9, abs(cos(turn * 1.5))) * (1.0 - smoothstep(0.55, 0.72, r)) * (1.0 - smoothstep(0.62, 0.9, abs(p.y)));
		float a = blade * 0.55 * (1.0 - seen);
		found += mix(BLADE[i], OTHER[i], step(0.0, cos(turn * 1.5))) * a;
		seen += a;
	}
	// The earth is seen through the clear part, tinted; the lower half gathers the light.
	float below = 0.5 + 0.5 * (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	vec3 clear = GLASS[i] * mix(vec3(0.62, 0.50, 0.36), vec3(0.34, 0.30, 0.25), below);
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = mix(found + clear * (1.0 - seen), GLASS[i] * 0.55, edge * 0.6);
	EMISSION = GLASS[i] * (1.0 - below) * 0.16 * (1.0 - seen);
	ROUGHNESS = 0.04;
	SPECULAR = 0.65;
	METALLIC = 0.0;
}
