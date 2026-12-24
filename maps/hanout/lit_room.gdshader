shader_type spatial;
// The light of the room was computed once by a path tracer (tools/art/build_hanout.py) and lies
// in a picture that covers every surface through its second UV set. Here it only meets the
// colours: no lamp is needed. The sky still shines a little on the wrappers.
render_mode shadows_disabled, specular_disabled;

uniform sampler2D light : filter_linear, repeat_disable;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform float light_range = 3.0;
uniform float brightness = 1.0;
uniform float gloss : hint_range(0.0, 1.0) = 0.2;

void fragment() {
	vec3 root = texture(light, UV2).rgb;
	vec3 falls = root * root * light_range;
	ALBEDO = vec3(0.0);
	EMISSION = texture(picture, UV).rgb * COLOR.rgb * falls * brightness;
	ROUGHNESS = 0.42;
	SPECULAR = gloss * clamp(falls.g, 0.0, 1.0);
}
