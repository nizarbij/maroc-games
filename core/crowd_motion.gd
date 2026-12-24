class_name CrowdMotion
extends Node
## Moves the limbs of everybody in the street. People close to the player move at every
## picture; far away, where a step is a few pixels high, one picture in two, four or eight is
## enough. Those behind the camera stand still. A street holds more than a hundred people, so
## this is what keeps the game fluid.

var _config: StreetLifeConfig
var _players: Array[AnimationPlayer] = []
var _bodies: Array[Node3D] = []
var _waiting: PackedFloat32Array = []
var _picture: int = 0


func setup(config: StreetLifeConfig, street: Node) -> void:
	_config = config
	for node: Node in street.find_children("*", "AnimationPlayer", true, false):
		var player: AnimationPlayer = node as AnimationPlayer
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		_players.append(player)
		_bodies.append(player.get_parent() as Node3D)
	_waiting.resize(_players.size())


## How many pictures apart a body at this distance moves. Zero means not at all.
func every(metres_ahead: float) -> int:
	if metres_ahead < -_config.motion_behind:
		return 0
	for i: int in _config.motion_metres.size():
		if metres_ahead < _config.motion_metres[i]:
			return 1 << i
	return 1 << _config.motion_metres.size()


func _process(delta: float) -> void:
	_picture += 1
	for i: int in _players.size():
		var player: AnimationPlayer = _players[i]
		if not player.active or not player.is_playing() or player.speed_scale == 0.0 and _waiting[i] == 0.0:
			continue
		var steps: int = every(-_bodies[i].global_position.z)
		if steps == 0:
			continue
		_waiting[i] += delta
		if (_picture + i) % steps == 0:
			player.advance(_waiting[i])
			_waiting[i] = 0.0
