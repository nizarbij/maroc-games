shader_type spatial;
// The Atlantic beside the Corniche. x runs from the shore (0) to the open sea.
// Everything repeats every 60 m along z, so chunks fit together.

uniform sampler2D ripples : hint_normal, repeat_enable, filter_linear_mipmap;
uniform vec3 deep : source_color = vec3(0.03, 0.17, 0.26);
uniform vec3 shallow : source_color = vec3(0.13, 0.42, 0.44);
uniform float swell = 0.28;
// Where the water meets the shore, in metres from the middle of the street.
uniform float shore = -27.0;

varying vec3 place;

float wave(vec2 p, float time) {
	float bend = sin(p.y * 0.10472) * 2.5;
	return sin((p.x + bend) * 0.42 + time * 0.9);
}

void vertex() {
	place = VERTEX;
	VERTEX.y += wave(VERTEX.xz, TIME) * swell * smoothstep(0.0, 25.0, shore - VERTEX.x);
}

void fragment() {
	float out_to_sea = shore - place.x;
	vec2 uv = place.xz / 15.0;
	vec3 a = texture(ripples, uv + vec2(TIME * 0.02, TIME * 0.013)).xyz;
	vec3 b = texture(ripples, uv * 2.0 - vec2(TIME * 0.016, -TIME * 0.02)).xyz;
	NORMAL_MAP = normalize(a + b - 1.0) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 0.9;
	float crest = smoothstep(0.82, 1.0, wave(place.xz, TIME));
	float broken = a.x * 0.6 + b.y * 0.6;
	// Lines of foam roll in near the shore, and the edge itself is always white.
	float foam = crest * smoothstep(38.0, 4.0, out_to_sea) * smoothstep(0.45, 0.7, broken);
	foam = max(foam, smoothstep(3.2 + sin(TIME * 0.9) * 1.2, 0.0, out_to_sea) * smoothstep(0.35, 0.65, broken));
	ALBEDO = mix(mix(shallow, deep, smoothstep(2.0, 45.0, out_to_sea)), vec3(0.93, 0.96, 0.96), foam);
	ROUGHNESS = mix(0.12, 0.8, foam);
	SPECULAR = 0.6;
}
