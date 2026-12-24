class_name TopPlayer
extends Node3D
## One of the two players of the roof: turns to the circle and plays the recorded gestures.

## Only for those who come barefoot from the model: a pair of babouches.
@export var slipper: PackedScene
@export var shoes: CharacterConfig

var _clips: AnimationPlayer
var _skeleton: Skeleton3D


func _ready() -> void:
	var model: Node3D = $Model
	_clips = model.find_children("*", "AnimationPlayer", true, false)[0]
	_skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	for clip: StringName in _clips.get_animation_list():
		if clip != &"cast":
			_clips.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	if slipper != null:
		Slippers.put_on(model, slipper, shoes, shoes.prize_leather)
	rotation.y = facing(Vector3.ZERO)
	act(&"idle", 0.0)


func act(clip: StringName, blend: float = 0.22) -> void:
	if _clips.current_animation != clip:
		_clips.play(clip, blend)


## Stops and goes with the hand on the button.
func set_pace(pace: float) -> void:
	_clips.speed_scale = pace


func hand(side: String) -> Vector3:
	return _skeleton.global_transform * _skeleton.get_bone_global_pose(_skeleton.find_bone(side + "Hand")).origin


## People models look towards +z.
func facing(what: Vector3) -> float:
	var way: Vector3 = what - position
	return atan2(way.x, way.z)


func turn_to(what: Vector3) -> void:
	create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_trans(Tween.TRANS_SINE).tween_property(self, "rotation:y", rotation.y + angle_difference(rotation.y, facing(what)), 0.6)
