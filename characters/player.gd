class_name Player
extends RunBody
## Shows what the LaneMover decides, with a rigged 3D body: recorded running and
## jumping, and hand-posed sliding and throwing. The body never changes size.
##
## An AnimationTree mixes the clips: one node picks the current move, and a second
## one adds the throw on the upper body only, so Simo can throw while running.

const MOVES: Array[StringName] = [&"idle", &"run", &"jump", &"slide"]
## Only the body in the jabador has this one: he shows his new clothes.
const PROUD: StringName = &"act"
const LOWER_BODY: Array[String] = ["Hips", "LHipJoint", "RHipJoint", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase", "LowerBack"]

@export var slipper: PackedScene

var move: StringName = &"idle"

var _config: CharacterConfig
var _mover: LaneMover
var _running: bool = false
var _step_seconds: float = 1.0
## 1 right after a bump, back to 0.
var _recoil: float = 0.0

@onready var _body: Node3D = $Body
@onready var _model: Node3D = $Body/Model
@onready var _tree: AnimationTree = $AnimationTree
@onready var _dust: GPUParticles3D = $Dust
@onready var _confetti: GPUParticles3D = $Confetti
## Made with the rest, so that winning does not make the game wait.
@onready var _prize: Node3D = $Body/Prize


func setup(config: CharacterConfig, mover: LaneMover) -> void:
	_config = config
	_mover = mover
	_mover.jumped.connect(_play.bind(&"jump"))
	_mover.slide_started.connect(_play.bind(&"slide"))
	_build_tree()
	Slippers.put_on(_model, slipper, _config)
	Slippers.put_on(_prize, slipper, _config, _config.prize_leather)


func start_running() -> void:
	_running = true
	_confetti.emitting = false
	_body.rotation.y = 0.0
	_play(&"run")


## Puts on the jabador, and keeps it for the next runs.
func wear_prize() -> void:
	if _model != _prize:
		_model.visible = false
		_model = _prize
		_model.visible = true
		_build_tree()
	_play(PROUD)
	position.y = 0.0
	_confetti.restart()
	var turn: Tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_trans(Tween.TRANS_SINE)
	turn.tween_property(_body, "rotation", Vector3(0.0, PI + _config.prize_turn, 0.0), _config.prize_turn_seconds)


func update_pose(delta: float) -> void:
	position.x = _mover.lane_x
	position.y = _mover.height
	var lean: float = -_mover.lean_amount() * deg_to_rad(_config.lean_degrees)
	_body.rotation.z = lerpf(_body.rotation.z, lean, 1.0 - exp(-_config.lean_response * delta))
	_recoil = move_toward(_recoil, 0.0, delta / _config.bump_recover_time)
	_body.rotation.x = sin(_recoil * PI) * deg_to_rad(_config.recoil_degrees)
	_dust.emitting = _mover.sliding
	if _running and _mover.grounded and not _mover.sliding and move != &"run":
		_play(&"run")
	var pace: float = clampf(inverse_lerp(0.0, _config.fast_speed, _mover.speed), 0.0, 1.0)
	var stride: float = lerpf(_config.stride_length, _config.stride_length_fast, pace)
	_tree.set(&"parameters/pace/scale", _mover.speed * _step_seconds / stride)


func stop_running() -> void:
	_running = false
	_play(&"idle")


## Thrown back by whatever he ran into.
func play_hit() -> void:
	_recoil = 1.0


func play_special() -> void:
	_tree.set(&"parameters/throw/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


func _play(clip: StringName) -> void:
	move = clip
	_tree.set(&"parameters/move/transition_request", clip)


func _build_tree() -> void:
	var clips: AnimationPlayer = _model.find_children("*", "AnimationPlayer", true, false)[0]
	clips.get_animation(&"run").loop_mode = Animation.LOOP_LINEAR
	clips.get_animation(&"idle").loop_mode = Animation.LOOP_LINEAR
	_step_seconds = clips.get_animation(&"run").length

	var clip_names: Array[StringName] = MOVES.duplicate()
	if clips.has_animation(PROUD):
		clips.get_animation(PROUD).loop_mode = Animation.LOOP_LINEAR
		clip_names.append(PROUD)
	var tree: AnimationNodeBlendTree = AnimationNodeBlendTree.new()
	var moves: AnimationNodeTransition = AnimationNodeTransition.new()
	moves.xfade_time = _config.pose_blend
	moves.input_count = clip_names.size()
	tree.add_node(&"move", moves)
	for index: int in clip_names.size():
		moves.set_input_name(index, clip_names[index])
		tree.add_node(clip_names[index] + "_clip", _clip(clip_names[index]))
	tree.add_node(&"pace", AnimationNodeTimeScale.new())
	tree.connect_node(&"pace", 0, &"run_clip")
	for index: int in clip_names.size():
		tree.connect_node(&"move", index, &"pace" if clip_names[index] == &"run" else StringName(clip_names[index] + "_clip"))

	var throwing: AnimationNodeOneShot = AnimationNodeOneShot.new()
	throwing.fadein_time = 0.05
	throwing.fadeout_time = 0.15
	throwing.filter_enabled = true
	var source: Animation = clips.get_animation(&"throw")
	for track: int in source.get_track_count():
		var path: NodePath = source.track_get_path(track)
		if path.get_subname_count() > 0 and not LOWER_BODY.has(String(path.get_subname(0))):
			throwing.set_filter_path(path, true)
	tree.add_node(&"throw_clip", _clip(&"throw"))
	tree.add_node(&"throw", throwing)
	tree.connect_node(&"throw", 0, &"move")
	tree.connect_node(&"throw", 1, &"throw_clip")
	tree.connect_node(&"output", 0, &"throw")

	_tree.tree_root = tree
	_tree.anim_player = _tree.get_path_to(clips)
	_tree.active = true
	_play(&"idle")


func _clip(clip: StringName) -> AnimationNodeAnimation:
	var node: AnimationNodeAnimation = AnimationNodeAnimation.new()
	node.animation = clip
	return node
