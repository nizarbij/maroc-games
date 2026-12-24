class_name NearFade
extends RefCounted
## Things that pass between the camera and the player dissolve, so that the player is never
## hidden. Godot calls this "distance fade": pixels too close to the camera are left out.

## Copies of materials, shared by everything that uses the same one.
static var _copies: Dictionary[Material, Material] = {}


static func apply(thing: Node, gone_at: float, whole_at: float) -> void:
	for mesh: MeshInstance3D in thing.find_children("*", "MeshInstance3D", true, false):
		for i: int in mesh.get_surface_override_material_count():
			var material: BaseMaterial3D = mesh.get_active_material(i) as BaseMaterial3D
			if material != null:
				mesh.set_surface_override_material(i, _fading(material, gone_at, whole_at))


static func _fading(material: BaseMaterial3D, gone_at: float, whole_at: float) -> Material:
	if not _copies.has(material):
		var copy: BaseMaterial3D = material.duplicate()
		copy.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_DITHER
		copy.distance_fade_min_distance = gone_at
		copy.distance_fade_max_distance = whole_at
		_copies[material] = copy
		# Its own copy must not be copied again.
		_copies[copy] = copy
	return _copies[material]
