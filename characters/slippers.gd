class_name Slippers
extends RefCounted
## Puts a pair of babouches on a rigged body. Each one hangs from its foot bone, flat on the
## ground when the leg is at rest.


static func put_on(model: Node3D, shoe: PackedScene, config: CharacterConfig, leather: Material = null) -> void:
	_keep_toes_straight(model)
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	for side: String in ["Left", "Right"]:
		var holder: BoneAttachment3D = BoneAttachment3D.new()
		holder.name = side + "Slipper"
		skeleton.add_child(holder)
		holder.bone_name = side + "Foot"
		var foot: Transform3D = skeleton.get_bone_global_rest(skeleton.find_bone(side + "Foot"))
		var toe: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone(side + "ToeBase")).origin
		var forward: Vector3 = Vector3(toe.x - foot.origin.x, 0.0, toe.z - foot.origin.z).normalized()
		var middle: Vector3 = Vector3(foot.origin.x, -0.004, foot.origin.z) + forward * config.shoe_forward
		var flat: Transform3D = Transform3D(Basis.looking_at(forward).scaled(Vector3.ONE * config.shoe_scale), middle)
		var slipper: Node3D = shoe.instantiate()
		slipper.transform = foot.affine_inverse() * flat
		holder.add_child(slipper)
		if leather != null:
			for mesh: MeshInstance3D in slipper.find_children("*", "MeshInstance3D", true, false):
				mesh.set_surface_override_material(0, leather)


## The slipper does not bend, so the toes inside must not either.
static func _keep_toes_straight(model: Node3D) -> void:
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	for clip: StringName in player.get_animation_list():
		var animation: Animation = player.get_animation(clip)
		for i: int in range(animation.get_track_count() - 1, -1, -1):
			if animation.track_get_path(i).get_concatenated_subnames().ends_with("ToeBase"):
				animation.remove_track(i)
