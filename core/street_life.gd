class_name StreetLife
extends Node3D
## Fills the street while the player runs: rows of people and things in the way, passers-by
## along the walls, dirhams and lost babouches to pick up. Everything is made once, when the map
## loads, and used again and again.
##
## Rows are planned from numbers only (metre, lane, kind), so tests can run a whole street
## without drawing it. At least one lane of each row can always be passed without the
## Special button.

signal row_planned(metre: float, lanes_closed: int)

@export var config: StreetLifeConfig
## Zero gives a new street each run. Tests set a number to get the same one twice.
@export var fixed_seed: int = 0


## A dirham, or a babouche somebody lost, lying in a lane.
class Pickup:
	var node: Node3D
	## Dirhams; zero for a babouche.
	var worth: int = 0
	var metre: float = -INF
	var x: float = 0.0
	var height: float = 0.0
	var spin: float = 0.0


## Metres added to the real ones, which makes the street harder. For tests.
var head_start: float = 0.0
## Wider while the Baraka burns: coins come to the player.
var coin_pull: float = 1.0
const ROOM_SHIFTS: Array[float] = [0.0, 0.7, -0.7, 1.4, -1.4, 2.1, 2.8, 3.5, 4.2]

## Places along the walls where somebody already stands: (metre, side, half width).
var _taken: Array[Vector3] = []
var _taken_by: Array[Node3D] = []
## Metres and lane of the deliveries, given by Errands. Rows keep away from them.
var stops: Array[float] = []

var _map: MapConfig
var _mover: LaneMover
var _track: GreyboxTrack
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _pool: Dictionary[Encounter, Array] = {}
var _active: Array[StreetActor] = []
var _home: Dictionary[StreetActor, Encounter] = {}
var _coins: Array[Pickup] = []
var _babouches: Array[Pickup] = []
## Slippers the player still has. The fewer, the sooner new ones lie on the way.
var _held: int = 0
var _last_babouche: float = 0.0
var _next_bend: Vector2 = Vector2.ZERO
var _passers: Array[Passer] = []
var _next_row: float = 0.0
var _last_kind: Encounter
var _next_passer: Array[float] = [0.0, 0.0]
var _passer_check: float = 0.0
var _awake_check: float = 0.0
var _warned: Dictionary[StreetActor, bool] = {}
## Passable extras of the row being planned.
var _reach_with: Array[StreetActor] = []


func setup(map: MapConfig, mover: LaneMover, track: GreyboxTrack) -> void:
	_map = map
	_mover = mover
	_track = track
	for encounter: Encounter in config.encounters:
		var free: Array[StreetActor] = []
		for i: int in encounter.copies:
			var actor: StreetActor = encounter.scene.instantiate()
			actor.lane_width = map.lane_width
			actor.find_room = _find_room.bind(actor)
			_track.add_child(actor)
			if actor.touched != Obstacle.Touched.PERSON:
				NearFade.apply(actor, config.fade_gone_at, config.fade_whole_at)
			actor.set_awake(false)
			_home[actor] = encounter
			free.append(actor)
		_pool[encounter] = free
	for kind: int in config.coin_scenes.size():
		for i: int in config.coin_counts[kind]:
			_coins.append(_new_pickup(config.coin_scenes[kind], config.coin_worths[kind]))
	for i: int in config.babouche_copies if config.babouche_scene != null else 0:
		_babouches.append(_new_pickup(config.babouche_scene, 0))
	EventBus.babouches_changed.connect(func(count: int) -> void: _held = count)
	for scene: PackedScene in config.passers:
		for i: int in config.passer_copies:
			var passer: Passer = scene.instantiate()
			passer.seen_from = config.passer_view
			passer.metre = -INF
			_track.add_child(passer)
			_passers.append(passer)
	var motion: CrowdMotion = CrowdMotion.new()
	add_child(motion)
	motion.setup(config, _track)
	restart()


func _new_pickup(scene: PackedScene, worth: int) -> Pickup:
	var pickup: Pickup = Pickup.new()
	pickup.node = scene.instantiate()
	pickup.worth = worth
	pickup.node.visible = false
	# While hidden it does not follow the street, which saves work on every step.
	pickup.node.top_level = true
	_track.add_child(pickup.node)
	return pickup


## A new street, from the first metre.
func restart() -> void:
	clear()
	_rng.seed = fixed_seed if fixed_seed != 0 else randi()
	_shuffle(_passers)
	_next_row = _map.speed_at(_mover.elapsed) * config.quiet_seconds
	_next_passer = [4.0, 7.0]
	_last_babouche = _next_row
	_next_bend = _track.next_bend(_next_row)
	for passer: Passer in _passers:
		passer.metre = -INF
		passer.visible = false
	_plan()


## Removes everything that is in the way. Passers-by stay.
func clear() -> void:
	for actor: StreetActor in _active.duplicate():
		_release(actor)
	_taken.clear()
	_taken_by.clear()
	for pickup: Pickup in _coins + _babouches:
		_hide(pickup)


## Sends everybody near the player out of the picture, for the end of the round.
func make_room(metres: float) -> void:
	clear()
	for passer: Passer in _passers:
		if absf(passer.metre - _mover.distance) < metres:
			passer.metre = -INF
			passer.visible = false


## Stops new rows, for tests and for the arrival.
func stop() -> void:
	_next_row = INF


func active() -> Array[StreetActor]:
	return _active


func tick(delta: float) -> void:
	_plan()
	var distance: float = _mover.distance
	for i: int in range(_active.size() - 1, -1, -1):
		var actor: StreetActor = _active[i]
		var d: float = actor.meets_at - distance
		if _is_gone(actor, d):
			_release(actor)
			continue
		_place(actor, d, delta)
		if actor.comes_from_behind():
			_make_room_for(actor, d)
	_awake_check -= delta
	if _awake_check <= 0.0:
		_awake_check = 0.2
		for actor: StreetActor in _active:
			var asleep: bool = not actor.visible
			actor.set_awake(actor.ahead < config.seen_from and actor.ahead > -10.0)
			if asleep and actor.visible:
				_place(actor, actor.meets_at - distance, 0.0)
				actor.reset_physics_interpolation()
	_tick_pickups(delta)
	_tick_passers(delta)


# --- Rows ---------------------------------------------------------------------

func _plan() -> void:
	while _next_row < _mover.distance + config.seen_from:
		_next_row = _place_row(_next_row)
		_lay_babouches()
	# No row in a bend, so it gets a line of coins to follow round the corner.
	if _next_bend.x < _mover.distance + config.seen_from:
		_lay_coins((_next_bend.x + _next_bend.y) * 0.5, _map.lane_center_x(_rng.randi_range(0, _map.lane_count - 1)), false, config.coins_in_bend)
		_next_bend = _track.next_bend(_next_bend.y)


## Fills one row at `metre` or a little later, and returns where the next one may be.
func _place_row(metre: float) -> float:
	var at: float = _free_metre(metre)
	# A door is close: the row waits for it, and the crowd comes out.
	var door: float = _track.next_door(metre)
	var crowd: Encounter = null
	if door - at < config.door_waits and is_equal_approx(_free_metre(door), door):
		crowd = _choose(door, func(_e: Encounter) -> bool: return true, true)
		if crowd != null:
			at = door
	var hard: float = clampf((at + head_start) / config.worst_after, 0.0, 1.0)
	var seconds: float = maxf(0.0, at - _mover.distance) / maxf(_map.speed_at(_mover.elapsed), 1.0)
	var speed: float = _map.speed_at(_mover.elapsed + seconds)
	var gap: float = maxf(config.smallest_gap, speed * lerpf(config.gap_seconds_start, config.gap_seconds_worst, hard))
	var first: Encounter = crowd if crowd != null else _choose(at, func(_e: Encounter) -> bool: return true)
	if first == null:
		return at + gap
	var house: Vector2 = Vector2.ZERO
	if first.from_house:
		house = _track.next_house(at, config.house_waits)
		if house.x < INF and is_equal_approx(_free_metre(house.x), house.x):
			at = house.x
		else:
			first = _choose(at, func(e: Encounter) -> bool: return not e.from_house)
			if first == null:
				return at + gap
	_last_kind = first
	var placed: Array[StreetActor] = []
	var closed: Array[int] = []
	var hurdle_x: float = INF
	if first.alone:
		placed.append(_place_alone(first, at, closed, house.y))
	else:
		var tight: float = lerpf(config.tight_start, config.tight_worst, hard)
		var most: int = _map.lane_count - 1
		var wanted: int = most if _rng.randf() < tight else _rng.randi_range(1, most)
		var lanes: Array[int] = []
		for lane: int in _map.lane_count:
			lanes.append(lane)
		_shuffle(lanes)
		var kind: Encounter = first
		while closed.size() < wanted and kind != null:
			var wide: int = _width(kind)
			var lane: int = _lane_for(kind, lanes, closed, wanted, wide)
			if lane < 0:
				break
			placed.append(_put(kind, at, lane, wide, closed))
			var left: int = wanted - closed.size()
			kind = _choose(at, func(e: Encounter) -> bool: return not e.alone and not e.from_house and _width(e) <= left)
		if _rng.randf() < config.passable_chance:
			var extra: Encounter = _choose(at, func(e: Encounter) -> bool: return e.passable and _width(e) == 1)
			var open: Array[int] = _open_lanes(closed)
			if extra != null and not open.is_empty() and not (extra.outer_lanes_only and open[0] > 0 and open[0] < _map.lane_count - 1):
				var ignored: Array[int] = closed.duplicate()
				var over: StreetActor = _put(extra, at, open[0], 1, ignored)
				if over.way_past == Obstacle.WayPast.OVER:
					hurdle_x = over.lane_x
				_reach_with.append(over)
	_give_ways_out(placed, closed)
	placed.append_array(_reach_with)
	_choose_sides(placed)
	_reach_with.clear()
	var reach: float = 0.0
	for actor: StreetActor in placed:
		reach = maxf(reach, _reach_of(actor))
	if first.from_house:
		# They stay in front of their door, and nobody else stands there.
		reach = 0.0
		_taken.append(Vector3(at, house.y, 2.2))
		_taken_by.append(placed[0])
	# The row may last longer than a point: a slow car takes a while to overtake.
	for actor: StreetActor in placed:
		actor.meets_at += reach
		_place(actor, actor.meets_at - _mover.distance, 0.0)
	var free: Array[int] = _open_lanes(closed)
	if hurdle_x < INF:
		_lay_coins(at + reach, hurdle_x, true)
	elif not free.is_empty() and _rng.randf() < config.coin_chance:
		_lay_coins(at + reach, _map.lane_center_x(free[_rng.randi() % free.size()]), false)
	row_planned.emit(at + reach, closed.size())
	return at + 2.0 * reach + gap


## A stop, a bend, or something built into the street pushes the row further.
func _free_metre(metre: float) -> float:
	var at: float = metre
	for attempt: int in 8:
		var before: float = at
		for stop_at: float in stops:
			if absf(at - stop_at) < config.stop_clearance:
				at = stop_at + config.stop_clearance
		at = _track.after_bend(at, config.after_bend)
		at = _track.after_fixed(at, config.smallest_gap)
		if is_equal_approx(at, before):
			break
	return at


func _choose(at: float, fits: Callable, from_door: bool = false) -> Encounter:
	var total: float = 0.0
	var possible: Array[Encounter] = []
	for encounter: Encounter in config.encounters:
		if at + head_start < encounter.from_metre or _pool[encounter].is_empty() or encounter == _last_kind or encounter.from_door != from_door or not fits.call(encounter):
			continue
		possible.append(encounter)
		total += encounter.weight
	var pick: float = _rng.randf() * total
	for encounter: Encounter in possible:
		pick -= encounter.weight
		if pick <= 0.0:
			return encounter
	return null


func _width(encounter: Encounter) -> int:
	var home: Array = _pool[encounter]
	return (home[0] as StreetActor).lanes_wide if not home.is_empty() else 99


## The first lane of a free place `wide` lanes wide, or -1.
func _lane_for(kind: Encounter, order: Array[int], closed: Array[int], wanted: int, wide: int) -> int:
	if closed.size() + wide > wanted:
		return -1
	for lane: int in order:
		if lane + wide > _map.lane_count:
			continue
		if kind.outer_lanes_only and lane != 0 and lane + wide != _map.lane_count:
			continue
		var clash: bool = false
		for k: int in wide:
			clash = clash or closed.has(lane + k)
		if not clash:
			return lane
	return -1


func _put(kind: Encounter, at: float, lane: int, wide: int, closed: Array[int]) -> StreetActor:
	var actor: StreetActor = _pool[kind].pop_back()
	for k: int in wide:
		closed.append(lane + k)
	var x: float = _map.lane_center_x(lane) + _map.lane_width * 0.5 * (wide - 1)
	var wall: float = _track.half_width(at, config.half_width)
	# From the wall that is further away, so that crossing takes a while.
	var from_side: float = -signf(x) if absf(x) > 0.1 else (1.0 if _rng.randf() < 0.5 else -1.0)
	actor.meets_x = x
	actor.appear(at, x, from_side, wall * (signf(x) if absf(x) > 0.1 else -from_side))
	actor.words = _pick(actor.says)
	_active.append(actor)
	_track.add_obstacle(actor)
	return actor


## Those who move across lanes. The row leaves the player two ways out.
func _place_alone(kind: Encounter, at: float, closed: Array[int], house_side: float = 0.0) -> StreetActor:
	var wide: int = _width(kind)
	var lane: int = _rng.randi_range(0, _map.lane_count - wide)
	if kind.outer_lanes_only:
		lane = 0 if _rng.randf() < 0.5 else _map.lane_count - wide
	if house_side != 0.0:
		lane = 0 if house_side < 0.0 else _map.lane_count - wide
	var actor: StreetActor = _put(kind, at, lane, wide, closed)
	actor.door_side = house_side
	actor.door_wall = _track.half_width(at, config.half_width)
	return actor


## Decides where each one goes when the player honks or throws a babouche.
func _give_ways_out(placed: Array[StreetActor], closed: Array[int]) -> void:
	for actor: StreetActor in placed:
		if not actor.is_vehicle:
			continue
		var lane: int = roundi(actor.lane_x / _map.lane_width + (_map.lane_count - 1) * 0.5)
		var outward: int = 1 if actor.lane_x > 0.0 else -1
		var goal: float = signf(actor.lane_x) * (config.half_width + 0.9)
		actor.pulls_ahead = 0.0
		var next: int = lane + outward
		if next >= 0 and next < _map.lane_count:
			var busy: bool = closed.has(next)
			var other: int = lane - outward
			if busy and other >= 0 and other < _map.lane_count and not closed.has(other):
				next = other
				busy = false
			goal = _map.lane_center_x(next)
			actor.pulls_ahead = 7.0 if busy else 2.0
		actor.escape_x = goal
		if actor.habit == StreetActor.Habit.MERGES:
			# It must come from a lane that is empty, or it would drive through somebody.
			var from: int = -1
			for candidate: int in [lane - outward, lane + outward]:
				if candidate >= 0 and candidate < _map.lane_count and not closed.has(candidate):
					from = candidate
			actor.from_x = _map.lane_center_x(from) if from >= 0 else actor.lane_x


## Nobody crosses the street, or clears the way, through somebody else of the same row.
func _choose_sides(placed: Array[StreetActor]) -> void:
	for actor: StreetActor in placed:
		if actor.is_vehicle:
			continue
		var blocked: Dictionary[float, bool] = {-1.0: false, 1.0: false}
		for other: StreetActor in placed:
			if other != actor:
				blocked[1.0 if other.lane_x > actor.lane_x else -1.0] = true
		var near: float = signf(actor.meets_x) if absf(actor.meets_x) > 0.1 else signf(actor.escape_x)
		if blocked[near] and not blocked[-near]:
			near = -near
		var metre: float = actor.meets_at
		actor.room_left = _track.free_width(metre, -1.0, 0.4, config.half_width) - config.body_half_width
		actor.room_right = _track.free_width(metre, 1.0, 0.4, config.half_width) - config.body_half_width
		actor.escape_x = near * _track.half_width(metre, config.half_width)
		# From the wall that is further away, so that crossing takes a while.
		actor.side = near if blocked[-near] else -near


## An empty place along a wall for somebody who clears the way: no goods, nobody else.
func _find_room(metre: float, side: float, gap: float, who: StreetActor) -> Vector2:
	var best: Vector2 = Vector2.ZERO
	var best_cost: float = INF
	for shift: float in ROOM_SHIFTS:
		var at: float = metre + shift
		var free: float = minf(_track.free_width(at, side, 0.3, config.half_width), config.half_width + 0.5)
		var cost: float = absf(shift) + maxf(0.0, config.half_width - 0.3 - free) * 4.0
		# Never on the edge of a lane.
		if free - gap - who.cleared_reach < _map.lane_width * (_map.lane_count - 1) * 0.5:
			cost += 12.0
		for spot: Vector3 in _taken:
			if spot.y == side and absf(spot.x - at) < spot.z + gap:
				cost += 6.0
		if at > metre - 1.0 and at < _mover.distance + 0.5:
			cost += 3.0
		if cost < best_cost:
			best_cost = cost
			best = Vector2(at, side * (free - gap))
	_taken.append(Vector3(best.x, side, gap))
	_taken_by.append(who)
	return best


## Metres the player runs beside it, from the first touch to the last, halved.
func _reach_of(actor: StreetActor) -> float:
	var drift: float = absf(1.0 - (actor.pace if actor.habit != StreetActor.Habit.BRAKES else 0.0))
	return (actor.half_length + 0.5) / maxf(drift, 0.2)


func _open_lanes(closed: Array[int]) -> Array[int]:
	var open: Array[int] = []
	for lane: int in _map.lane_count:
		if not closed.has(lane):
			open.append(lane)
	_shuffle(open)
	return open


func _place(actor: StreetActor, d: float, delta: float) -> void:
	actor.act(d, _mover.lane_x, delta)
	var along: float = maxf(0.0, actor.meets_at + actor.offset)
	var x: float = actor.lane_x
	if actor.comes_from_behind():
		x += _way_round(along, x)
	actor.transform = _track.on_street(along, x) * Transform3D(Basis(Vector3.UP, actor.facing), Vector3.ZERO)


## Somebody on a moped rides round what cannot move, instead of through it.
func _way_round(metre: float, x: float) -> float:
	var shift: float = 0.0
	for obstacle: Obstacle in _track.obstacles():
		if obstacle.cleared_by_special or obstacle.comes_from_behind():
			continue
		var there: float = _mover.distance + obstacle.ahead
		if absf(obstacle.lane_x - x) < _map.lane_width * 0.7:
			var near: float = 1.0 - smoothstep(obstacle.half_length + 1.5, obstacle.half_length + 6.0, absf(there - metre))
			var way: float = -signf(x) if absf(x) > 0.1 else 1.0
			shift = way * maxf(absf(shift), near * _map.lane_width)
	return shift


func _is_gone(actor: StreetActor, d: float) -> bool:
	if actor.comes_from_behind():
		return d < 0.0 and actor.ahead > config.seen_from * 0.8
	return actor.ahead < -9.0 - actor.half_length


func _release(actor: StreetActor) -> void:
	_active.erase(actor)
	_warned.erase(actor)
	_track.remove_obstacle(actor)
	_leave(actor)
	actor.set_awake(false)
	_pool[_home[actor]].append(actor)


func _leave(who: Node3D) -> void:
	for i: int in range(_taken.size() - 1, -1, -1):
		if _taken_by[i] == who:
			_taken.remove_at(i)
			_taken_by.remove_at(i)


## Announces somebody who comes from behind, and lets the crowd press against the walls
## as they go through. A good player follows in the gap they open.
func _make_room_for(actor: StreetActor, d: float) -> void:
	var speed: float = maxf(_mover.speed, 1.0)
	if d > 0.0 and d < speed * config.warning_seconds + _reach_of(actor) and not _warned.has(actor):
		_warned[actor] = true
		EventBus.warned.emit(actor.lane_x, actor.words)
	if actor.ahead < 0.0:
		return
	for other: StreetActor in _active:
		if other != actor and not other.cleared and other.cleared_by_special and absf(other.lane_x - actor.lane_x) < _map.lane_width * 0.8 \
				and other.ahead - actor.ahead < other.half_length + actor.half_length + 4.0 and other.ahead > actor.ahead - 1.0:
			other.clear(actor.lane_x)


# --- Dirhams and babouches ------------------------------------------------------

## Mostly 1 dirham. The last of a line may be 5, and 10 waits where it takes a jump.
func _lay_coins(metre: float, x: float, over: bool, count: int = config.coins_in_line) -> void:
	for i: int in count:
		var worth: int = 1
		if over and i == count / 2:
			worth = 10
		elif i == count - 1 and _rng.randf() < config.five_chance:
			worth = 5
		var coin: Pickup = _spare_pickup(_coins, worth)
		if coin == null:
			continue
		var from_middle: float = i - (count - 1) * 0.5
		var rise: float = 1.0 - pow(from_middle / (count * 0.5), 2.0)
		_lay(coin, metre + from_middle * config.coin_spacing, x, config.coin_height + (rise * 1.15 if over else 0.0))
		coin.spin = -i * 0.5


## Babouches lie between two rows, sooner when the player has few left.
func _lay_babouches() -> void:
	if _babouches.is_empty():
		return
	var wanted: float = lerpf(config.babouche_gap_empty, config.babouche_gap_full, clampf(_held / float(config.babouche_plenty), 0.0, 1.0))
	var metre: float = _next_row - config.smallest_gap * 0.5
	if metre - _last_babouche < wanted:
		return
	var babouche: Pickup = _spare_pickup(_babouches, 0)
	if babouche == null:
		return
	_last_babouche = metre
	_lay(babouche, metre, _map.lane_center_x(_rng.randi_range(0, _map.lane_count - 1)), config.babouche_height)


func _spare_pickup(list: Array[Pickup], worth: int) -> Pickup:
	for pickup: Pickup in list:
		if pickup.worth == worth and pickup.metre == -INF:
			return pickup
	return null


func _lay(pickup: Pickup, metre: float, x: float, height: float) -> void:
	pickup.metre = metre
	pickup.x = x
	pickup.height = height
	pickup.node.top_level = false
	pickup.node.transform = _track.on_street(maxf(0.0, metre), x, height)
	pickup.node.visible = true
	pickup.node.reset_physics_interpolation()


func _hide(pickup: Pickup) -> void:
	pickup.metre = -INF
	pickup.node.visible = false
	pickup.node.top_level = true


func _tick_pickups(delta: float) -> void:
	for list: Array[Pickup] in [_coins, _babouches]:
		for pickup: Pickup in list:
			if pickup.metre == -INF:
				continue
			var ahead: float = pickup.metre - _mover.distance
			if ahead < -3.0:
				_hide(pickup)
				continue
			if ahead < 30.0:
				pickup.spin += delta * 3.4
				pickup.node.basis = _track.on_street(maxf(0.0, pickup.metre), 0.0).basis * Basis(Vector3.UP, pickup.spin)
			if absf(ahead) < 0.55 * coin_pull and absf(pickup.x - _mover.lane_x) < config.coin_reach * coin_pull \
					and (coin_pull > 1.0 or absf(pickup.height - config.coin_height - _mover.height) < 1.0):
				var worth: int = pickup.worth
				_hide(pickup)
				if worth > 0:
					EventBus.coin_taken.emit(worth)
				else:
					EventBus.babouche_found.emit()


# --- Passers-by ---------------------------------------------------------------

func _tick_passers(delta: float) -> void:
	for index: int in 2:
		var side: float = -1.0 if index == 0 else 1.0
		while _next_passer[index] < _mover.distance + config.passer_view:
			var metre: float = _next_passer[index]
			if not _anybody_spare():
				break
			var passer: Passer = null
			if not _crowded(null, metre, side, config.passer_room):
				passer = _spare_passer(metre, side)
			if passer == null:
				_next_passer[index] += 0.5
				continue
			var across: float = _beside_wall(metre, side, passer.depth(config.passer_depth))
			_next_passer[index] += (config.passer_gap + passer.half_long) * _rng.randf_range(0.6, 1.6)
			passer.appear(metre, across)
			_stand(passer)
			passer.reset_physics_interpolation()
	_passer_check -= delta
	var look: bool = _passer_check <= 0.0
	if look:
		_passer_check = 0.15
	for passer: Passer in _passers:
		if passer.metre == -INF or passer.walks == 0.0 or not passer.near:
			if passer.near and passer.walks == 0.0 and passer.metre != -INF and passer.step(delta, passer.x):
				_stand(passer)
			continue
		var side: float = signf(passer.x)
		var across: float = passer.x
		if look or passer.walking:
			var next: float = passer.metre + signf(passer.walks) * 0.6
			across = _way_past(passer, next, side)
			if look:
				# Walks behind somebody slower, passes in front of those who only stand, and
				# waits when there is no room.
				passer.walking = across != 0.0 and not _crowded(passer, next, side, config.passer_room)
				passer.pace = _pace_behind(passer, side)
			if across == 0.0:
				across = passer.x
		if passer.step(delta, across):
			_stand(passer)


## Where a passer-by this wide can stand near the wall, or zero where there is no place
## between the goods and the lanes.
func _beside_wall(metre: float, side: float, half_width: float) -> float:
	var wall: float = config.passer_x + config.body_half_width
	var x: float = minf(_track.free_width(metre, side, 0.35, wall), wall) - half_width
	return side * x if x - half_width >= config.passer_nearest else 0.0


## Where somebody who walks can go on: along the wall, or in front of those who stand there.
## Zero when it is too narrow.
func _way_past(me: Passer, metre: float, side: float) -> float:
	var wall: float = config.passer_x + config.body_half_width
	var free: float = minf(_track.free_width(metre, side, 0.35, wall), wall)
	for other: Passer in _passers:
		if other != me and other.walks == 0.0 and other.metre != -INF and signf(other.x) == side \
				and absf(other.metre - metre) < config.passer_room + other.half_long:
			free = minf(free, absf(other.x) - other.depth(config.passer_depth))
	return side * (free - me.half_width) if free - me.half_width * 2.0 >= config.passer_nearest - config.passer_squeeze else 0.0


## Speed of the first one who walks the same way just ahead, or its own.
func _pace_behind(me: Passer, side: float) -> float:
	var pace: float = absf(me.walks)
	for other: Passer in _passers:
		if other == me or other.metre == -INF or signf(other.x) != side or other.walks * me.walks <= 0.0:
			continue
		var gap: float = (other.metre - me.metre) * signf(me.walks)
		if gap > 0.0 and gap < config.passer_room * 2.0 + me.half_long + other.half_long:
			pace = minf(pace, other.pace if other.walking else 0.0)
	return pace


## True when somebody else walks, lands or crosses within `room` metres on this side. For a
## new place, also when somebody stands there.
func _crowded(me: Passer, metre: float, side: float, room: float) -> bool:
	var way: float = 0.0 if me == null else signf(me.walks)
	for other: Passer in _passers:
		if other == me or other.metre == -INF or signf(other.x) != side or me != null and other.walks == 0.0:
			continue
		var gap: float = other.metre - metre
		if absf(gap) < room + other.half_long + (0.0 if me == null else me.half_long) and (way == 0.0 or gap * way > -room * 0.5):
			return true
	for spot: Vector3 in _taken:
		if spot.y == side and absf(spot.x - metre) < spot.z + room * 0.6:
			return true
	for stop_at: float in stops:
		if absf(stop_at + 0.6 - metre) < 1.6:
			return true
	for actor: StreetActor in _active:
		if actor.cleared or actor.comes_from_behind():
			continue
		# Those who cross come from a wall and go to the other one. Wide loads fill the edge.
		if actor.habit == StreetActor.Habit.CROSSES or (actor.half_length > 0.9 and actor.lane_x * side > 0.5):
			if absf(actor.meets_at + actor.offset - metre) < actor.half_length + room:
				return true
	return false


func _anybody_spare() -> bool:
	for passer: Passer in _passers:
		if passer.metre < _mover.distance - 9.0:
			return true
	return false


## The first one waiting who is thin enough for this place. On the right people walk away from
## the player and on the left they come closer, so that two of them never meet.
func _spare_passer(metre: float, side: float) -> Passer:
	for passer: Passer in _passers:
		if passer.metre < _mover.distance - 9.0 and passer.walks * side >= 0.0 and _beside_wall(metre, side, passer.depth(config.passer_depth)) != 0.0:
			_passers.erase(passer)
			_passers.append(passer)
			return passer
	return null


func _stand(passer: Passer) -> void:
	passer.transform = _track.on_street(maxf(0.0, passer.metre), passer.x, config.passer_height) * Transform3D(Basis(Vector3.UP, passer.facing), Vector3.ZERO)


func _shuffle(list: Array) -> void:
	for i: int in range(list.size() - 1, 0, -1):
		var j: int = _rng.randi_range(0, i)
		var kept: Variant = list[i]
		list[i] = list[j]
		list[j] = kept


func _pick(lines: PackedStringArray) -> String:
	return "" if lines.is_empty() else lines[_rng.randi() % lines.size()]
