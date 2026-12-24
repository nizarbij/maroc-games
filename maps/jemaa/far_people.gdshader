shader_type spatial;
// The crowd far away in the alley: a dark shape with a robe and a head, that walks up and down.
// Each one has its colour; the alpha of the colour is its place in the walk.

varying vec3 cloth;

void vertex() {
	float phase = COLOR.a;
	float walk = sin(TIME * (0.10 + 0.08 * phase) + phase * 6.28318);
	float high = (VERTEX.y + 0.85) / 1.7;
	// Capsule to person: a neck, narrower shoulders, a wide hem.
	float wide = mix(1.15, 0.85, smoothstep(0.0, 0.75, high));
	wide *= 1.0 - 0.45 * smoothstep(0.80, 0.85, high);
	VERTEX.xz *= vec2(wide, wide * 0.72);
	VERTEX.x += sin(TIME * 4.0 + phase * 20.0) * 0.03;
	VERTEX.y += 0.85 + abs(sin(TIME * 4.0 + phase * 20.0)) * 0.02;
	VERTEX.z += walk * 5.0;
	cloth = mix(COLOR.rgb, vec3(0.36, 0.22, 0.15), step(0.84, high));
}

void fragment() {
	ALBEDO = cloth;
	EMISSION = cloth * vec3(1.0, 0.7, 0.4) * 0.12;
	ROUGHNESS = 0.95;
}
