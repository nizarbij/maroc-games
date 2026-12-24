class_name Errands
extends Node3D
## The deliveries: a customer waits by a lit lane, and the clock runs. Passing in the right
## lane serves them and gives time back. The last stop is the wedding, and wins the run.

signal served(points: int)
signal ran_out
signal finished

@export var config: ErrandConfig

## Metres of every stop of the run, so that StreetLife leaves them free.
var stops: Array[float] = []
var seconds_left: float = 0.0
var next: int = 0

var _map: MapConfig
var _mover: LaneMover
var _track: GreyboxTrack
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _marker: Node3D
var _customers: Array[Passer] = []
var _lane_x: float = 0.0
var _over: bool = false


func setup(map: MapConfig, mover: LaneMover, track: GreyboxTrack) -> void:
	_map = map
	_mover = mover
	_track = track
	_marker = config.marker.instantiate()
	_track.add_child(_marker)
	for scene: PackedScene in config.customers:
		var customer: Passer = scene.instantiate()
		_track.add_child(customer)
		_customers.append(customer)
	restart(0)


func restart(seed_number: int) -> void:
	_rng.seed = seed_number if seed_number != 0 else randi()
	stops.clear()
	for i: int in config.stop_count:
		stops.append(_track.after_bend(config.first_stop + config.stop_gap * i, 9.0))
	next = 0
	seconds_left = config.start_seconds
	_over = false
	_show_next()


func tick(delta: float) -> void:
	if _over:
		return
	seconds_left = maxf(0.0, seconds_left - delta)
	var ahead: float = stops[next] - _mover.distance
	EventBus.errand_progressed.emit(maxf(0.0, ahead), _lane_x, seconds_left)
	_marker.visible = ahead < config.seen_from
	if ahead <= 0.0:
		_arrive()
	elif seconds_left <= 0.0:
		_over = true
		ran_out.emit()


func is_last() -> bool:
	return next == stops.size() - 1


func _arrive() -> void:
	# The wedding is across the whole street: nobody misses it.
	var there: bool = is_last() or absf(_mover.lane_x - _lane_x) < _map.lane_width * config.reach
	if there:
		seconds_left += config.seconds_per_stop
		EventBus.errand_done.emit(_line(config.thanks), roundi(config.seconds_per_stop))
		served.emit(config.points)
	else:
		seconds_left += config.seconds_when_missed
		EventBus.errand_missed.emit(_line(config.missed))
	next += 1
	if next >= stops.size():
		next = stops.size() - 1
		_over = true
		_marker.visible = false
		finished.emit()
		return
	_show_next()


func _show_next() -> void:
	var right: bool = _rng.randf() < 0.5
	_lane_x = _map.lane_center_x(_map.lane_count - 1 if right else 0)
	var metre: float = stops[next]
	_marker.transform = _track.on_street(metre, 0.0 if is_last() else _lane_x)
	_marker.reset_physics_interpolation()
	if not _customers.is_empty():
		for i: int in _customers.size():
			# The last one served stays behind. The others wait out of sight.
			var customer: Passer = _customers[i]
			if i == next % _customers.size():
				var x: float = signf(_lane_x) * config.customer_x
				customer.transform = _track.on_street(metre + 0.6, x, config.customer_height) * Transform3D(Basis(Vector3.UP, -signf(x) * 0.9), Vector3.ZERO)
				customer.reset_physics_interpolation()
	EventBus.errand_changed.emit(config.orders[next % config.orders.size()], next + 1, stops.size())


func _line(lines: PackedStringArray) -> String:
	return "" if lines.is_empty() else lines[_rng.randi() % lines.size()]
