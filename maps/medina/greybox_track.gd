class_name GreyboxTrack
extends Node3D
## A fixed loop of street chunks, laid end to end along a path that can turn.
## The player stays at the origin facing -Z: this node moves and rotates the whole
## street under them. Milestone 2 replaces the fixed loop with the chunk spawner.
##
## "Ahead" is always measured along the middle of the street, so lanes, obstacles
## and thrown slippers follow the turns.

## Played in this order, then repeated.
@export var chunk_scenes: Array[PackedScene]

var _map: MapConfig
var _chunks: Array[Node3D] = []
## Start of each chunk within one loop, and of each loop since the beginning.
var _starts: Array[Transform3D] = []
var _loops: Array[Transform3D] = [Transform3D.IDENTITY]
var _loop_exit: Transform3D
## Position of each chunk in the endless sequence.
var _placed: Array[int] = []
var _obstacles: Array[Obstacle] = []
var _here: float = 0.0


func setup(map: MapConfig) -> void:
	_map = map
	var next: Transform3D = Transform3D.IDENTITY
	# Only whole loops, so that the street always closes on its first chunk.
	var loops: int = ceili(float(map.chunks_needed()) / chunk_scenes.size())
	for index: int in loops * chunk_scenes.size():
		var chunk: Node3D = chunk_scenes[index % chunk_scenes.size()].instantiate()
		add_child(chunk)
		_chunks.append(chunk)
		_placed.append(-1)
		_starts.append(next)
		next *= StreetChunk.pose_on(chunk, map.chunk_length)
		_adopt_obstacles(chunk, index)
	_loop_exit = next
	set_distance(0.0)
	EventBus.active_chunks_changed.emit(_chunks.size())


## Back to the first metre, with every obstacle in its place again.
func restart() -> void:
	for obstacle: Obstacle in _obstacles:
		if obstacle.chunk_index >= 0:
			obstacle.reset()
	set_distance(0.0)
	for chunk: Node3D in _chunks:
		chunk.reset_physics_interpolation()


func obstacles() -> Array[Obstacle]:
	return _obstacles


## For obstacles that StreetLife moves itself.
func add_obstacle(obstacle: Obstacle) -> void:
	_obstacles.append(obstacle)


func remove_obstacle(obstacle: Obstacle) -> void:
	_obstacles.erase(obstacle)


## A place on the street for a child of this node: metres from the start of the run,
## metres to the right, height.
func on_street(metre: float, x: float, height: float = 0.0) -> Transform3D:
	return _pose(metre + _map.recycle_margin) * Transform3D(Basis.IDENTITY, Vector3(x, height, 0.0))


## From the middle of the street to its walls.
func half_width(metre: float, otherwise: float) -> float:
	var chunk: Node3D = _chunk_at(metre + _map.recycle_margin)
	return (chunk as StreetChunk).half_width if chunk is StreetChunk and (chunk as StreetChunk).half_width > 0.0 else otherwise


## Free width on one side (-1 left, 1 right) for a body `reach` metres long: the narrowest
## place between the middle of the street and the first thing there.
func free_width(metre: float, side: float, reach: float, otherwise: float) -> float:
	var narrowest: float = INF
	var from: float = metre + _map.recycle_margin - reach
	var steps: int = ceili(reach * 2.0 / StreetChunk.FREE_STEP) + 1
	for i: int in steps:
		var there: float = maxf(0.0, from + reach * 2.0 * i / maxi(1, steps - 1))
		var chunk: StreetChunk = _chunk_at(there) as StreetChunk
		if chunk == null:
			return otherwise
		var free: PackedFloat32Array = chunk.free_left if side < 0.0 else chunk.free_right
		if free.is_empty():
			return half_width(metre, otherwise)
		narrowest = minf(narrowest, free[mini(floori(fposmod(there, _map.chunk_length) / StreetChunk.FREE_STEP), free.size() - 1)])
	return narrowest


## Where the next bend starts and ends, in metres from the start of the run.
func next_bend(after: float) -> Vector2:
	var place: int = maxi(0, floori((after + _map.recycle_margin) / _map.chunk_length))
	for index: int in range(place, place + _chunks.size() + 1):
		var chunk: StreetChunk = _chunks[index % _chunks.size()] as StreetChunk
		var start: float = index * _map.chunk_length + StreetChunk.TURN_START - _map.recycle_margin
		if chunk != null and chunk.turn != StreetChunk.Turn.NONE and start > after:
			return Vector2(start, start + StreetChunk.TURN_LENGTH)
	return Vector2(INF, INF)


## The next large door where a crowd comes out, in metres from the start of the run.
func next_door(after: float) -> float:
	var place: int = maxi(0, floori((after + _map.recycle_margin) / _map.chunk_length))
	for index: int in range(place, place + _chunks.size() + 1):
		var chunk: StreetChunk = _chunks[index % _chunks.size()] as StreetChunk
		if chunk == null or chunk.door_at <= 0.0:
			continue
		var door: float = index * _map.chunk_length + chunk.door_at - _map.recycle_margin
		if door > after:
			return door
	return INF


## The next house door from here on: metres from the start of the run, and its side (-1 left, 1 right).
func next_house(from: float, within: float) -> Vector2:
	var best: Vector2 = Vector2(INF, 0.0)
	var place: int = maxi(0, floori((from + _map.recycle_margin) / _map.chunk_length))
	for index: int in range(place, place + 2 + ceili(within / _map.chunk_length)):
		var chunk: StreetChunk = _chunks[index % _chunks.size()] as StreetChunk
		if chunk == null:
			continue
		for side: float in [-1.0, 1.0]:
			for door: float in chunk.doors_left if side < 0.0 else chunk.doors_right:
				var metre: float = index * _map.chunk_length + door - _map.recycle_margin
				if metre >= from and metre < from + within and metre < best.x:
					best = Vector2(metre, side)
	return best


## `metre`, or the first metre after a bend and `sight` more when it falls in one.
func after_bend(metre: float, sight: float) -> float:
	var there: float = metre + _map.recycle_margin
	var chunk: StreetChunk = _chunk_at(there) as StreetChunk
	if chunk == null or chunk.turn == StreetChunk.Turn.NONE:
		return metre
	var start: float = floorf(there / _map.chunk_length) * _map.chunk_length
	var inside: float = there - start
	var end: float = StreetChunk.TURN_START + StreetChunk.TURN_LENGTH + sight
	return metre - inside + end if inside > StreetChunk.TURN_START - 2.0 and inside < end else metre


## `metre`, or a little later when something built into the street stands there.
func after_fixed(metre: float, room: float) -> float:
	var loop: float = _chunks.size() * _map.chunk_length
	for obstacle: Obstacle in _obstacles:
		if obstacle.chunk_index < 0:
			continue
		var first: float = obstacle.chunk_index * _map.chunk_length + obstacle.metres - _map.recycle_margin
		var there: float = first + roundf((metre - first) / loop) * loop
		if absf(there - metre) < room + obstacle.half_length:
			return there + room + obstacle.half_length
	return metre


func _chunk_at(metres: float) -> Node3D:
	return _chunks[maxi(0, floori(metres / _map.chunk_length)) % _chunks.size()]


## Places everything from the total distance run, so errors never build up.
func set_distance(distance: float) -> void:
	_here = distance + _map.recycle_margin
	var count: int = _chunks.size()
	var first: int = maxi(0, floori((_here - _map.recycle_margin) / _map.chunk_length))
	for index: int in count:
		var place: int = index + count * ceili(float(first - index) / count)
		if place == _placed[index]:
			continue
		var reused: bool = _placed[index] >= 0
		_placed[index] = place
		_chunks[index].transform = _start_of(place)
		if reused:
			# Otherwise Godot would draw the chunk flying to its new place.
			_chunks[index].reset_physics_interpolation()
			for obstacle: Obstacle in _obstacles:
				if obstacle.chunk_index == index:
					obstacle.reset()
	transform = _pose(_here).affine_inverse()
	for obstacle: Obstacle in _obstacles:
		if obstacle.chunk_index < 0:
			continue
		obstacle.place(_placed[obstacle.chunk_index] * _map.chunk_length + obstacle.metres - _here)


## A point of the street relative to the player: metres ahead, metres to the right, height.
func at(ahead: float, x: float, height: float) -> Transform3D:
	return transform * _pose(_here + ahead) * Transform3D(Basis.IDENTITY, Vector3(x, height, 0.0))


## How far the street reaches in front of the player.
func reach() -> float:
	return (_placed.max() + 1) * _map.chunk_length - _here


## How far it reaches behind.
func reach_behind() -> float:
	return _here - _placed.min() * _map.chunk_length


func _pose(metres: float) -> Transform3D:
	var place: int = maxi(0, floori(metres / _map.chunk_length))
	return _start_of(place) * StreetChunk.pose_on(_chunks[place % _chunks.size()], metres - place * _map.chunk_length)


func _start_of(place: int) -> Transform3D:
	@warning_ignore("integer_division")
	var loop: int = place / _chunks.size()
	while _loops.size() <= loop:
		_loops.append(_loops[-1] * _loop_exit)
	return _loops[loop] * _starts[place % _chunks.size()]


func _adopt_obstacles(chunk: Node3D, index: int) -> void:
	for node: Node in chunk.find_children("*", "Obstacle", true, false):
		var obstacle: Obstacle = node as Obstacle
		obstacle.chunk_index = index
		var place: Transform3D = chunk.global_transform.affine_inverse() * obstacle.global_transform
		# Obstacles stand on the first straight part of a turn, never in the bend.
		obstacle.metres = -place.origin.z
		obstacle.lane_x = place.origin.x
		_obstacles.append(obstacle)
