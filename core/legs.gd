class_name Legs
extends RefCounted
## Chooses what a body does with its legs from how fast it really moves over the ground:
## it stands, walks or runs, and the steps keep pace with the ground. Without this, people
## seem to glide.
##
## The two strides are the speeds, in metres per second, at which the feet of the walking
## and running clips stay still on the ground. tools/art/strides.json holds the measures.

const BLEND_SECONDS: float = 0.18
## Slower than this counts as standing.
const STILL: float = 0.12

var walk_clip: StringName = &"walk"
var walk_stride: float = 0.0
## Zero for those who never run, because their hands are full.
var run_stride: float = 0.0
## What it does while it stands. For those who carry something this is the walking clip,
## held at the moment when the feet pass each other.
var rest_clip: StringName = &"act"
var rest_time: float = 0.0

var _players: Array[AnimationPlayer] = []
var _clip: StringName = &""
var _pace: float = 1.0
var _offset: float = 0.0


## `offset` keeps two copies of the same person out of step.
func _init(body: Node, offset: float) -> void:
	for node: Node in body.find_children("*", "AnimationPlayer", true, false):
		var player: AnimationPlayer = node as AnimationPlayer
		_players.append(player)
		for each: String in player.get_animation_list():
			player.get_animation(each).loop_mode = Animation.LOOP_LINEAR
	_offset = offset


func has_body() -> bool:
	return not _players.is_empty()


## `speed` in metres per second. Below zero it steps backwards.
func move(speed: float) -> void:
	var fast: float = absf(speed)
	if walk_stride <= 0.0 or fast < STILL:
		rest()
		return
	# Halfway between the two strides, with a little margin so that nobody hesitates.
	var turning_point: float = sqrt(walk_stride * maxf(run_stride, 0.01)) * (0.92 if _clip == &"run" else 1.08)
	if run_stride > 0.0 and fast > turning_point:
		_play(&"run", speed / run_stride)
	else:
		_play(walk_clip, speed / walk_stride)


func rest(clip: StringName = rest_clip) -> void:
	if clip == walk_clip and walk_stride > 0.0:
		if _clip == clip and _pace == 0.0:
			return
		_play(clip, 0.0)
		for player: AnimationPlayer in _players:
			if player.current_animation == clip:
				player.seek(rest_time, true)
	else:
		_play(clip, 1.0)


## People far away or behind are not animated, to save work.
func set_awake(awake: bool) -> void:
	for player: AnimationPlayer in _players:
		player.active = awake


## As fast as these legs go without looking silly.
func fastest() -> float:
	return run_stride * 1.3 if run_stride > 0.0 else walk_stride * 2.2


## The clip being played, for tests.
func clip() -> StringName:
	return _clip


func pace() -> float:
	return _pace


func _play(wanted: StringName, pace_wanted: float) -> void:
	if wanted == _clip and absf(pace_wanted - _pace) < 0.02:
		return
	var changed: bool = wanted != _clip
	_pace = pace_wanted
	var first: bool = _clip == &""
	_clip = wanted
	for player: AnimationPlayer in _players:
		if not player.has_animation(wanted):
			continue
		player.speed_scale = pace_wanted
		if changed:
			player.play(wanted, 0.0 if first or pace_wanted == 0.0 else BLEND_SECONDS)
			player.seek(fposmod(_offset, player.current_animation_length), first)
