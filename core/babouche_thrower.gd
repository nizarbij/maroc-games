class_name BaboucheThrower
extends SpecialMove
## Throws the slippers down the player's lane. They are gone once thrown: the player picks
## up new pairs on the way. The flying ones are created once, in setup(), and reused.

@export var config: BaboucheConfig
@export var slipper_scene: PackedScene

## Slippers Simo still has, on his feet and under his arm.
var count: int = 0

var _mover: LaneMover
var _map: MapConfig
var _track: GreyboxTrack
var _slippers: Array[Slipper] = []


class Slipper:
	var node: Node3D
	var flying: bool = false
	var ahead: float = 0.0
	var lane_x: float = 0.0
	var spin: float = 0.0


func setup(map: MapConfig, mover: LaneMover, track: GreyboxTrack) -> void:
	_map = map
	_track = track
	_mover = mover
	for i: int in config.in_flight:
		var slipper: Slipper = Slipper.new()
		slipper.node = slipper_scene.instantiate()
		slipper.node.scale = Vector3.ONE * config.flight_scale
		add_child(slipper.node)
		_slippers.append(slipper)
	EventBus.babouche_found.connect(_on_found)
	reset()


func reset() -> void:
	for slipper: Slipper in _slippers:
		_land(slipper)
	_set_count(config.start_count)


func _on_found() -> void:
	_set_count(mini(config.most, count + config.per_find))


func _set_count(value: int) -> void:
	count = value
	EventBus.babouches_changed.emit(count)


func use() -> bool:
	return throw()


## Returns false when there is nothing left to throw.
func throw() -> bool:
	if count == 0:
		EventBus.babouches_empty.emit()
		return false
	for slipper: Slipper in _slippers:
		if slipper.flying:
			continue
		slipper.flying = true
		slipper.ahead = 0.0
		slipper.spin = 0.0
		slipper.lane_x = _map.lane_center_x(_mover.lane)
		_place(slipper)
		slipper.node.visible = true
		slipper.node.reset_physics_interpolation()
		used.emit()
		_set_count(count - 1)
		return true
	return false


func tick(delta: float) -> void:
	for slipper: Slipper in _slippers:
		if slipper.flying:
			_fly(slipper, delta)


func _fly(slipper: Slipper, delta: float) -> void:
	slipper.ahead += config.throw_speed * delta
	slipper.spin -= TAU * config.spins_per_second * delta
	_place(slipper)
	var target: Obstacle = _first_reached(slipper)
	if target != null:
		if target.cleared_by_special and not target.respected:
			target.clear(slipper.lane_x)
			EventBus.habit_corrected.emit(target)
		else:
			EventBus.special_wasted.emit(target)
		if target.dodges_at <= 0.0:
			_land(slipper)
	elif slipper.ahead >= config.throw_range:
		_land(slipper)


## Follows the street, so a slipper also flies round a corner.
func _place(slipper: Slipper) -> void:
	var progress: float = slipper.ahead / config.throw_range
	var height: float = config.start_height * (1.0 - progress) + sin(progress * PI) * config.arc_height + 0.1
	var there: Transform3D = _track.at(slipper.ahead, slipper.lane_x, height)
	there.basis = there.basis * Basis(Vector3.RIGHT, slipper.spin) * Basis.from_scale(Vector3.ONE * config.flight_scale)
	slipper.node.transform = there


func _land(slipper: Slipper) -> void:
	slipper.flying = false
	slipper.node.visible = false


## Nearest obstacle in this lane between the player and the slipper.
func _first_reached(slipper: Slipper) -> Obstacle:
	var nearest: Obstacle = null
	for obstacle: Obstacle in _track.obstacles():
		if obstacle.cleared or not obstacle.covers(slipper.lane_x, _map.lane_width):
			continue
		if obstacle.ahead - obstacle.dodges_at > slipper.ahead or obstacle.ahead < 0.0:
			continue
		if nearest == null or obstacle.ahead < nearest.ahead:
			nearest = obstacle
	return nearest
