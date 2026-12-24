class_name CardPlayer
extends Node3D
## Somebody who sits at the card table with both hands on it: thinks, plays a card, is happy or sorry.

## For Simo, who comes barefoot from the model: a pair of babouches.
@export var slipper: PackedScene
@export var shoes: CharacterConfig

var _clips: AnimationPlayer
var _hands: HandReach
var _move: Tween


func _ready() -> void:
	var model: Node3D = $Model
	_clips = model.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	for clip: StringName in [&"idle", &"cheer", &"grief"]:
		_clips.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_hands = HandReach.new()
	_hands.setup(skeleton)
	skeleton.add_child(_hands)
	if slipper != null:
		Slippers.put_on(model, slipper, shoes, shoes.prize_leather)
	_clips.play(&"idle")


## Where the hands lie while nothing happens.
func rest_hands(left: Transform3D, right: Transform3D) -> void:
	_hands.goals = [left, right]


## The right hand goes somewhere in a small curve, the body bends with it.
func move_hand(to: Transform3D, lean: float, seconds: float, high: float) -> Tween:
	if _move != null:
		_move.kill()
	var from: Transform3D = _hands.goals[HandReach.RIGHT]
	var bent: float = _hands.lean
	_move = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_move.tween_method(func(t: float) -> void:
		_hands.goals[HandReach.RIGHT] = from.interpolate_with(to, t).translated(Vector3.UP * sin(t * PI) * high)
		_hands.lean = lerpf(bent, lean, t),
		0.0, 1.0, maxf(0.01, seconds)).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	return _move


func right_hand() -> Transform3D:
	return _hands.goals[HandReach.RIGHT]


func left_hand() -> Transform3D:
	return _hands.goals[HandReach.LEFT]


## Joy and despair use the whole body: the hands leave the table.
func feel(clip: StringName) -> void:
	_clips.play(clip, 0.25)
	_hands.active = false


func calm_down() -> void:
	_clips.play(&"idle", 0.3)
	_hands.active = true
