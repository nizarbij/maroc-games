class_name Horn
extends SpecialMove
## Flashes the headlights and honks: the first thing in the taxi's lane makes room.

@export var config: HornConfig

var _map: MapConfig
var _mover: LaneMover
var _track: GreyboxTrack
var _wait: float = 0.0

@onready var _sound: AudioStreamPlayer = $Sound


func setup(map: MapConfig, mover: LaneMover, track: GreyboxTrack) -> void:
	_map = map
	_mover = mover
	_track = track
	reset()


func reset() -> void:
	_wait = 0.0
	EventBus.special_status_changed.emit("Klaxon et phares : prêts")


func use() -> bool:
	if _wait > 0.0:
		return false
	_wait = config.cooldown
	_sound.play()
	used.emit()
	EventBus.special_status_changed.emit("Klaxon et phares…")
	var target: Obstacle = _first_in_lane()
	if target == null:
		return true
	if target.cleared_by_special:
		target.clear(_mover.lane_x)
		EventBus.habit_corrected.emit(target)
	else:
		EventBus.special_wasted.emit(target)
	return true


func tick(delta: float) -> void:
	if _wait <= 0.0:
		return
	_wait -= delta
	if _wait <= 0.0:
		EventBus.special_status_changed.emit("Klaxon et phares : prêts")


func _first_in_lane() -> Obstacle:
	var nearest: Obstacle = null
	for obstacle: Obstacle in _track.obstacles():
		if obstacle.cleared or obstacle.ahead < 0.0 or obstacle.ahead > config.hearing_distance:
			continue
		if not obstacle.covers(_map.lane_center_x(_mover.lane), _map.lane_width):
			continue
		if nearest == null or obstacle.ahead < nearest.ahead:
			nearest = obstacle
	return nearest
