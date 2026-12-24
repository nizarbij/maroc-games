class_name LaneMover
extends RefCounted
## The movement rules: lanes, speed, jump and slide. Pure logic with no scene or
## physics body, so it behaves identically in the game and in tests.
##
## Call tick() once per fixed physics step, then read the public state.

signal jumped
signal landed
signal slide_started
signal slide_ended
signal bumped
signal lane_changed(from_lane: int, to_lane: int)

## Absorbs floating-point error when comparing times and heights.
const EPSILON: float = 0.0001

# Read-only state for other scripts.
var lane: int
var lane_x: float
var height: float
var vertical_speed: float
var grounded: bool
var sliding: bool
var elapsed: float
var speed: float
var distance: float

## Height of the floor under the player. The track sets it when it has ledges.
var ground_height: float = 0.0

var _map: MapConfig
var _character: CharacterConfig
var _input: InputConfig

var _lane_from_x: float
var _lane_elapsed: float
var _lane_direction: int
var _jump_buffer: float
var _slide_buffer: float
var _coyote_left: float
var _slide_left: float
var _slide_on_landing: bool
## Seconds since the last bump.
var _bump_elapsed: float


func _init(map: MapConfig, character: CharacterConfig, input: InputConfig) -> void:
	_map = map
	_character = character
	_input = input
	reset()


func reset() -> void:
	@warning_ignore("integer_division")
	lane = _map.lane_count / 2
	lane_x = _map.lane_center_x(lane)
	_lane_from_x = lane_x
	_lane_elapsed = _character.lane_change_duration
	_lane_direction = 0
	height = ground_height
	vertical_speed = 0.0
	grounded = true
	sliding = false
	elapsed = 0.0
	speed = _map.start_speed
	distance = 0.0
	_bump_elapsed = INF
	_jump_buffer = 0.0
	_slide_buffer = 0.0
	_coyote_left = 0.0
	_slide_left = 0.0
	_slide_on_landing = false


# --- Requests -----------------------------------------------------------------

## Moves one lane left (-1) or right (+1). A new request during a lane change
## retargets at once, so quick double taps are never lost.
func request_lane(direction: int) -> void:
	var target: int = clampi(lane + signi(direction), 0, _map.lane_count - 1)
	if target == lane:
		return
	var previous: int = lane
	lane = target
	_lane_from_x = lane_x
	_lane_elapsed = 0.0
	_lane_direction = signi(direction)
	lane_changed.emit(previous, lane)


func request_jump() -> void:
	_slide_buffer = 0.0
	_slide_on_landing = false
	_jump_buffer = _input.buffer_time
	_use_buffered_requests()


func request_slide() -> void:
	_jump_buffer = 0.0
	if grounded:
		_slide_buffer = _input.buffer_time
		_use_buffered_requests()
	else:
		vertical_speed = minf(vertical_speed, -_character.slam_speed)
		_coyote_left = 0.0
		_slide_on_landing = true


## The player ran into something: thrown back a little, then speeds up again.
func bump() -> void:
	_bump_elapsed = 0.0
	_jump_buffer = 0.0
	_slide_buffer = 0.0
	if sliding:
		_end_slide()
	bumped.emit()


# --- Simulation ---------------------------------------------------------------

func tick(delta: float) -> void:
	elapsed += delta
	_bump_elapsed += delta
	speed = _speed_after_bump(_map.speed_at(elapsed))
	distance = maxf(0.0, distance + speed * delta)
	_tick_lane(delta)
	_tick_slide(delta)
	_tick_vertical(delta)
	_use_buffered_requests()
	_jump_buffer = maxf(0.0, _jump_buffer - delta)
	_slide_buffer = maxf(0.0, _slide_buffer - delta)


## Current body height, used for the visible pose and later for the hitbox.
func body_height() -> float:
	return _character.slide_height() if sliding else _character.body_height


## From -1 (full lean left) to +1 (full lean right). Zero when not changing lane.
func lean_amount() -> float:
	return _lane_direction * sin(PI * _lane_progress())


func speed_ratio() -> float:
	return _map.speed_ratio_at(elapsed)


## Backwards first, then smoothly up to the normal speed.
func _speed_after_bump(normal: float) -> float:
	if _bump_elapsed <= _character.bump_back_time:
		var left: float = 1.0 - _bump_elapsed / _character.bump_back_time
		return -2.0 * _character.bump_back_distance / _character.bump_back_time * left
	return normal * smoothstep(0.0, 1.0, (_bump_elapsed - _character.bump_back_time) / _character.bump_recover_time)


func _lane_progress() -> float:
	return clampf(_lane_elapsed / _character.lane_change_duration, 0.0, 1.0)


func _tick_lane(delta: float) -> void:
	_lane_elapsed += delta
	var remaining: float = 1.0 - _lane_progress()
	if remaining < EPSILON:
		lane_x = _map.lane_center_x(lane)
		return
	var eased: float = 1.0 - pow(remaining, _character.lane_ease_power)
	lane_x = lerpf(_lane_from_x, _map.lane_center_x(lane), eased)


func _tick_slide(delta: float) -> void:
	if not sliding:
		return
	_slide_left -= delta
	if _slide_left <= EPSILON:
		_end_slide()


func _tick_vertical(delta: float) -> void:
	_coyote_left = maxf(0.0, _coyote_left - delta)
	if grounded:
		if ground_height >= height - EPSILON:
			height = ground_height
			return
		# The floor dropped away: start falling, but still allow a late jump.
		grounded = false
		vertical_speed = 0.0
		_coyote_left = _input.coyote_time
		if sliding:
			_end_slide()

	# Exact for constant gravity, so the jump matches the configured height and time.
	var gravity: float = _character.gravity()
	height += vertical_speed * delta - 0.5 * gravity * delta * delta
	vertical_speed -= gravity * delta
	if vertical_speed <= 0.0 and height <= ground_height + EPSILON:
		_land()


func _land() -> void:
	height = ground_height
	vertical_speed = 0.0
	grounded = true
	_coyote_left = 0.0
	landed.emit()
	if _slide_on_landing:
		_slide_on_landing = false
		_start_slide()


func _use_buffered_requests() -> void:
	if _jump_buffer > EPSILON and (grounded or _coyote_left > EPSILON):
		_start_jump()
	elif _slide_buffer > EPSILON and grounded and not sliding:
		_start_slide()


func _start_jump() -> void:
	if sliding:
		_end_slide()
	_jump_buffer = 0.0
	_coyote_left = 0.0
	grounded = false
	vertical_speed = _character.launch_speed()
	jumped.emit()


func _start_slide() -> void:
	_slide_buffer = 0.0
	_slide_left = _character.slide_duration
	sliding = true
	slide_started.emit()


func _end_slide() -> void:
	sliding = false
	slide_ended.emit()
