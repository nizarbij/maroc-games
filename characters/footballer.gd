class_name Footballer
extends Node3D
## One player of the street football, drawn from what MassaPlayer says: runs, kicks, waits and
## dives as a keeper, cheers or despairs.

const LOOPS: Array[StringName] = [&"run", &"idle", &"guard", &"cheer", &"grief", &"watch"]

var _config: MassaConfig
var _clips: AnimationPlayer
var _busy_left: float = 0.0
var _lunge: Vector3 = Vector3.ZERO
var _lunge_left: float = 0.0
var _model: Node3D
var _lean_left: float = 0.0
var _lean_side: float = 0.0


func setup(config: MassaConfig) -> void:
	_config = config
	_model = $Model
	_clips = _model.find_children("*", "AnimationPlayer", true, false)[0]
	for clip: StringName in LOOPS:
		_clips.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_play(&"idle", 0.0)
	_clips.seek(randf() * 1.5)


func _play(clip: StringName, blend: float, pace: float = 1.0) -> void:
	if _clips.current_animation != clip:
		_clips.play(clip, blend)
	_clips.speed_scale = pace


## Without moving there: at the start of a match.
func put(p: MassaPlayer, ground: float) -> void:
	_busy_left = 0.0
	_lunge_left = 0.0
	_lean_left = 0.0
	_model.rotation.z = 0.0
	position = Vector3(p.place.x, ground, p.place.y)
	rotation.y = _angle(p.facing)
	reset_physics_interpolation()


## `waits` is true when the ball is far or with the others, and this player keeps the garage.
func follow(p: MassaPlayer, ground: float, waits: bool, delta: float) -> void:
	_busy_left -= delta
	_lunge_left = maxf(0.0, _lunge_left - delta)
	var share: float = sin(_lunge_left / _config.lunge_seconds * PI)
	position = Vector3(p.place.x, lerpf(position.y, ground, 1.0 - exp(-14.0 * delta)), p.place.y) + _lunge * share
	rotation.y = lerp_angle(rotation.y, _angle(p.facing), 1.0 - exp(-delta / _config.turns_in))
	_lean_left = maxf(0.0, _lean_left - delta)
	_model.rotation.z = _lean_side * deg_to_rad(_config.trick_leans) * sin(_lean_left / _config.trick_seconds * PI)
	if _busy_left > 0.0:
		return
	var fast: float = p.speed.length()
	if fast > 0.7:
		_play(&"run", 0.12, clampf(fast / _config.stride * _clips.get_animation(&"run").length, 0.55, 1.5))
	else:
		_play(&"guard" if waits else &"idle", 0.16)


## The foot goes to the ball, wherever it is within reach.
func kick(p: MassaPlayer, ball: Vector3, hard: bool) -> void:
	var gap: Vector2 = Vector2(ball.x, ball.z) - p.place
	var far: float = maxf(0.0, gap.length() - _config.foot_ahead)
	_lunge = Vector3(gap.x, 0.0, gap.y).normalized() * far
	if hard and ball.y - position.y > 0.6:
		_lunge.y = _config.volley_hop
	_lunge_left = _config.lunge_seconds
	_busy_left = _config.kick_shown
	_clips.play(&"kick" if hard else &"pass", 0.05)
	_clips.seek(_config.kick_from)
	_clips.speed_scale = 1.0


## The foot pokes the ball away from another player.
func tackle(p: MassaPlayer, ball: Vector3) -> void:
	kick(p, ball, false)
	_busy_left = _config.tackle_shown


## The shoulders drop to one side, the body goes past on the other.
func trick(p: MassaPlayer) -> void:
	_lean_left = _config.trick_seconds
	_lean_side = 1.0 if p.facing.angle_to(p.trick_way) >= 0.0 else -1.0


## `side` is -1 up the street, 1 towards the camera. People look along +z of their model.
func dive(p: MassaPlayer) -> void:
	_busy_left = _config.dive_seconds
	_lunge_left = 0.0
	var to_left: bool = Vector3(p.facing.x, 0.0, p.facing.y).cross(Vector3(0.0, 0.0, p.dive)).y > 0.0
	_clips.play(&"dive_left" if to_left else &"dive_right", 0.04)
	_clips.speed_scale = 1.0


func feel(clip: StringName) -> void:
	_busy_left = 0.0
	_play(clip, 0.25, 0.92 + 0.16 * randf())


func _angle(way: Vector2) -> float:
	return atan2(way.x, way.y)
