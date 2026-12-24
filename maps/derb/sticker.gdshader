shader_type spatial;
render_mode cull_disabled;
// A gum sticker: the creature on one face, the wrapper on the other. An edge can be bent up.

uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic;
uniform float half_size = 0.046;
/// Which creature, and which wrapper: 12 plain, 13 silver, 14 gold.
instance uniform float cell = 0.0;
instance uniform float cover = 12.0;
/// 0 to 1: gold light around a sticker that is aimed at or won.
instance uniform float shine = 0.0;
/// The way to the raised edge on the sticker, and how high it stands, in metres.
instance uniform vec3 bow = vec3(1.0, 0.0, 0.0);

float lift(vec2 at) {
	float along = clamp(dot(at, bow.xy) / half_size * 0.5 + 0.5, 0.0, 1.4);
	return bow.z * along * along;
}

varying float raised;

void vertex() {
	float d = half_size * 0.1;
	float here = lift(VERTEX.xy);
	NORMAL = normalize(vec3(lift(VERTEX.xy + vec2(d, 0.0)) - here, lift(VERTEX.xy + vec2(0.0, d)) - here, d));
	VERTEX.z -= here;
	raised = here;
}

void fragment() {
	vec2 corner = abs(UV - 0.5) - 0.435;
	float edge = length(max(corner, 0.0)) - 0.062;
	if (edge > 0.0) {
		discard;
	}
	float number = FRONT_FACING ? cell : cover;
	vec2 at = FRONT_FACING ? UV : vec2(1.0 - UV.x, UV.y);
	vec2 place = vec2(mod(number, 4.0), floor(number / 4.0));
	ALBEDO = texture(sheet, (place + clamp(at, vec2(0.004), vec2(0.996))) / 4.0).rgb * 0.9;
	float rim = smoothstep(-0.055, -0.012, max(edge, max(corner.x, corner.y) - 0.062));
	ALBEDO = mix(ALBEDO, vec3(1.0, 0.72, 0.12), rim * shine);
	// The raised edge catches the light.
	ALBEDO = mix(ALBEDO, vec3(1.0), smoothstep(0.012, 0.034, raised) * mix(0.55, 0.22, step(12.5, cover)));
	EMISSION = ALBEDO * 0.08 + (vec3(1.0, 0.62, 0.10) * rim * 1.3 + ALBEDO * 0.10) * shine;
	// Glossy paper, foil for the precious ones.
	float foil = FRONT_FACING ? 0.0 : step(12.5, cover);
	ROUGHNESS = mix(0.38, 0.26, foil);
	METALLIC = foil * 0.45;
	SPECULAR = 0.5;
}
