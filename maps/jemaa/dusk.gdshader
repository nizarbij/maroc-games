shader_type sky;
// The sunset photograph, darker and warmer: orange at the horizon, violet above.

uniform sampler2D panorama : source_color, filter_linear, repeat_enable, hint_default_black;
uniform float energy = 0.42;
uniform vec3 low : source_color = vec3(1.0, 0.62, 0.40);
uniform vec3 high : source_color = vec3(0.55, 0.55, 0.86);

void sky() {
	vec3 light = texture(panorama, SKY_COORDS).rgb;
	light /= 1.0 + light * 0.16;
	COLOR = light * mix(low, high, sqrt(clamp(EYEDIR.y / 0.5, 0.0, 1.0))) * energy;
}
