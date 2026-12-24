class_name StepAside
extends Node3D
## A person or thing that leaves the way when a babouche arrives. People run to the
## side and stand there; things slide. Nobody and nothing shrinks or disappears.

## Where it goes, relative to where it stands.
@export var move_by: Vector3 = Vector3(3.6, 0.0, 0.0)
## In streets where the lane is chosen during the run: stops this far from the wall
## instead of using move_by.x. Below zero stops beyond it, on the pavement. Zero keeps move_by.
@export var wall_gap: float = 0.0
## Extra turn once there, in degrees.
@export var turn_by: float = 0.0
## The shortest time it takes. Those who run take longer when the way is long.
@export var duration: float = 0.5
## Height of the little hop on the way. For things, not people.
@export var hop: float = 0.0
## People turn to where they run. A man between the shafts of a cart does not.
@export var looks_ahead: bool = true
## Waits before moving, so that a group does not move as one block.
@export var delay: float = 0.0

@export_group("Legs")
## What it does while it stands.
@export var clip: StringName = &"act"
@export var rest_time: float = 0.0
@export var walk_clip: StringName = &"walk"
## Metres per second at which the feet do not slide. Zero for things and seated people.
@export var walk_stride: float = 0.0
@export var run_stride: float = 0.0

const TURN_SPEED: float = 11.0

## True once it stands at its new place.
var arrived: bool = false

var _rest: Transform3D
var _way: Vector3
var _turn: float = 0.0
var _time: float = 0.0
var _takes: float = 0.5
var _legs: Legs


func _ready() -> void:
	_rest = transform
	set_physics_process(false)
	_legs = Legs.new(self, global_position.x * 1.7 + get_index() * 0.9)
	_legs.walk_clip = walk_clip
	_legs.walk_stride = walk_stride
	_legs.run_stride = run_stride
	_legs.rest_clip = clip
	_legs.rest_time = rest_time
	_legs.rest()


## `mirrored` goes to the other side of the street.
func go(mirrored: bool = false) -> void:
	_start(move_by * Vector3(-1.0 if mirrored else 1.0, 1.0, 1.0), turn_by)


## Goes `x` metres to the right (left when negative), whatever lane it stands in.
func go_across(x: float, along: float = 0.0) -> void:
	_start(Vector3(x, move_by.y, along), turn_by * signf(x))


func back() -> void:
	arrived = false
	set_physics_process(false)
	transform = _rest
	_legs.rest()


## Somebody else has moved it: from now on this is where it stands.
func stand_here() -> void:
	_rest = transform


func set_awake(awake: bool) -> void:
	_legs.set_awake(awake)


## Its legs follow the ground while the street actor moves it. Metres per second.
func walk_at(speed: float) -> void:
	_legs.move(speed)


func legs() -> Legs:
	return _legs


func _start(way: Vector3, turn: float) -> void:
	_way = way
	_turn = turn
	arrived = false
	_time = -delay
	_takes = maxf(duration, way.length() / _legs.fastest()) if walk_stride > 0.0 else duration
	set_physics_process(true)


func _physics_process(delta: float) -> void:
	_time += delta
	if _time <= 0.0:
		return
	var alive: bool = _legs.has_body()
	var on_foot: bool = alive and walk_stride > 0.0
	var t: float = minf(_time / _takes, 1.0)
	var eased: float = t if on_foot else 1.0 - pow(1.0 - t, 2.0)
	position = _rest.origin + _way * eased + Vector3.UP * sin(t * PI) * hop
	var home: float = _rest.basis.get_euler().y
	if not (alive and looks_ahead):
		rotation.y = home + deg_to_rad(_turn) * eased
		if on_foot:
			_legs.move(_way.length() / _takes if t < 1.0 else 0.0)
		if t >= 1.0:
			_settle()
		return
	# People look where they run, then turn back to the street.
	var wanted: float = atan2(_way.x, _way.z) if t < 0.85 else home + deg_to_rad(_turn)
	rotation.y = rotate_toward(rotation.y, wanted, TURN_SPEED * delta)
	if t < 1.0:
		_legs.move(_way.length() / _takes)
	else:
		_settle(absf(angle_difference(rotation.y, wanted)) < 0.02)


func _settle(done: bool = true) -> void:
	if not arrived:
		arrived = true
		_legs.rest(&"idle" if _legs.walk_clip != _legs.rest_clip else _legs.rest_clip)
	if done:
		set_physics_process(false)
