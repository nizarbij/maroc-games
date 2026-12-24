class_name Crier
extends AudioStreamPlayer3D
## A seller who shouts what he sells while the player comes near. Only one is heard at a time,
## as in a souk where each waits for the other to breathe. It needs no other node.

@export var cries: Array[AudioStream]
## In metres, to the camera.
@export var hears_from: float = 24.0
@export var pause_least: float = 1.6
@export var pause_most: float = 3.8

## When the street is free for the next cry, in seconds since the game began.
static var _quiet_at: float = 0.0

var _wait: float = 0.0
var _last: int = -1


func _ready() -> void:
	bus = &"Effects"
	_wait = randf_range(0.0, pause_least)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0 or playing or cries.is_empty():
		return
	var now: float = Time.get_ticks_msec() / 1000.0
	var camera: Camera3D = get_viewport().get_camera_3d()
	if now < _quiet_at or camera == null or camera.global_position.distance_to(global_position) > hears_from:
		return
	var next: int = randi() % cries.size()
	if next == _last:
		next = (next + 1) % cries.size()
	_last = next
	stream = cries[next]
	pitch_scale = randf_range(0.98, 1.03)
	play()
	_quiet_at = now + stream.get_length() / pitch_scale + 0.4
	_wait = stream.get_length() + randf_range(pause_least, pause_most)
