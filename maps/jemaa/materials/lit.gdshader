shader_type spatial;
// Goods and cloth in the light of many small bulbs: they shine a little by themselves, so that
// the lit stalls of the whole square need no real lamps.
// COLOR is the paint multiplied by the baked soft shadow.

uniform sampler2D albedo_texture : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 light : source_color = vec3(1.0, 0.78, 0.5);
uniform float glow = 0.9;

void fragment() {
	vec3 paint = texture(albedo_texture, UV).rgb * COLOR.rgb;
	ALBEDO = paint;
	EMISSION = paint * light * glow;
	ROUGHNESS = 0.85;
	SPECULAR = 0.25;
}
