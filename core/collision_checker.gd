class_name CollisionChecker
extends RefCounted
## Decides when the player touches an obstacle. Works on distances along and across the
## street, so it stays exact in turns, at any speed and frame rate, and in tests.

enum Touch { NONE, FRONT, SIDE }

## The obstacle of the last touch.
var obstacle: Obstacle

var _map: MapConfig
var _character: CharacterConfig
## Obstacles beside the player right now. Moving sideways into one is a side touch.
var _beside: Dictionary[Obstacle, bool] = {}
## Obstacles already jumped over, slid under or bumped into, until the player leaves them.
var _settled: Dictionary[Obstacle, bool] = {}
## Obstacles that were straight ahead a moment ago. Leaving their lane now is a near miss.
var _threats: Dictionary[Obstacle, bool] = {}

## Dodged at the last moment during the last check.
var near_miss: Obstacle


func _init(map: MapConfig, character: CharacterConfig) -> void:
	_map = map
	_character = character


func reset() -> void:
	_beside.clear()
	_settled.clear()
	_threats.clear()
	obstacle = null
	near_miss = null


func check(mover: LaneMover, obstacles: Array[Obstacle]) -> Touch:
	near_miss = null
	for each: Obstacle in obstacles:
		if absf(each.ahead) >= each.half_length + _character.body_half_length:
			_beside.erase(each)
			_settled.erase(each)
			var gap: float = each.ahead - each.half_length - _character.body_half_length
			if each.cleared or each.ahead < 0.0:
				_threats.erase(each)
			elif gap < mover.speed * _character.near_miss_time:
				if each.blocks(mover.lane_x, _map.lane_width, 0.0):
					_threats[each] = true
			continue
		if not each.blocks(mover.lane_x, _map.lane_width, _character.side_margin):
			if _threats.erase(each) and not each.cleared:
				near_miss = each
			_beside[each] = true
			_settled.erase(each)
			continue
		if _settled.has(each):
			continue
		_settled[each] = true
		# Thrown back over something already passed: one bump is enough.
		if mover.speed < 0.0 and each.ahead < 0.0:
			continue
		if each.lets_through(mover.height, mover.body_height()):
			continue
		obstacle = each
		return Touch.SIDE if _beside.has(each) else Touch.FRONT
	return Touch.NONE


## The nearest lane next to `from` that the obstacle leaves free. One where nothing else
## stands just ahead comes first, so that a bump does not lead into the next one.
func free_lane(from: int, blocker: Obstacle, others: Array[Obstacle] = []) -> int:
	var second_best: int = from
	for step: int in range(1, _map.lane_count):
		for lane: int in [from - step, from + step]:
			if lane < 0 or lane >= _map.lane_count or _blocks_lane(blocker, lane):
				continue
			if not _something_ahead(lane, others):
				return lane
			if second_best == from:
				second_best = lane
	return second_best


func _blocks_lane(each: Obstacle, lane: int) -> bool:
	return each.blocks(_map.lane_center_x(lane), _map.lane_width, _character.side_margin)


func _something_ahead(lane: int, others: Array[Obstacle]) -> bool:
	for each: Obstacle in others:
		if each.ahead > -each.half_length and each.ahead - each.half_length < _character.look_before_stepping and _blocks_lane(each, lane):
			return true
	return false
