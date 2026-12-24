shader_type spatial;
render_mode cull_disabled;
// One playing card: the picture is a cell of the sheet, the other face is the common back.
// The corners are cut round here, so a card needs two triangles only.

uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic;
instance uniform float cell = 0.0;
/// 0 to 1: gold light around a card that can be taken or is chosen.
instance uniform float shine = 0.0;
const vec2 SIZE = vec2(256.0, 400.0);

void fragment() {
	vec2 at = UV * SIZE;
	vec2 corner = abs(at - SIZE * 0.5) - (SIZE * 0.5 - 24.0);
	float edge = length(max(corner, 0.0)) - 21.0;
	if (edge > 0.0) {
		discard;
	}
	float number = FRONT_FACING ? cell : 40.0;
	vec2 place = vec2(mod(number, 10.0), floor(number / 10.0));
	vec2 inside = clamp(UV, vec2(0.004), vec2(0.996));
	ALBEDO = texture(sheet, (place + inside) / vec2(10.0, 5.0)).rgb * 0.92;
	float rim = smoothstep(-13.0, -3.0, max(edge, max(corner.x, corner.y) - 21.0));
	ALBEDO = mix(ALBEDO, vec3(1.0, 0.7, 0.15), rim * shine);
	// A little light of its own: the cards must be read in the dusk.
	EMISSION = ALBEDO * 0.42 + (vec3(1.0, 0.62, 0.12) * rim * 1.4 + ALBEDO * 0.12) * shine;
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
}
