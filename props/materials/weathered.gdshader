shader_type spatial;
// Painted plaster with weather on it. Used by both cities with different textures.
// COLOR is the wall paint multiplied by baked soft shadow.

uniform sampler2D albedo_texture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 gain = vec3(1.0);
uniform float weather_strength : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	vec3 weather = mix(vec3(1.0), texture(weather_texture, UV2).rgb, weather_strength);
	ALBEDO = min(texture(albedo_texture, UV).rgb * gain, vec3(0.92)) * COLOR.rgb * weather;
	NORMAL_MAP = texture(normal_texture, UV).rgb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.25;
}
