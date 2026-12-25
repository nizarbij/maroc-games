class_name BiyMatch
extends RefCounted
## The rules of the marbles, and how they roll. Four games of Moroccan children, as written down in
## "Models of popular games in Morocco" (folkculturebh.org, number 67): karimor (the circle), krista
## (the rows), ahfour (the hole, even or odd) and tibou3 (the chase). It works with places on the
## ground (x, z) and never touches the scene.

enum Kind { CIRCLE, ROW, HOLE, CHASE }

const YOU: int = 0
const RIVAL: int = 1
const NOBODY: int = -1
const DRAW: int = 2


class Marble:
	var place: Vector2
	var speed: Vector2 = Vector2.ZERO
	var radius: float = 0.0135
	var look: int = 0
	var in_hole: bool = false
	## In which order it was hit since the last shot, from 1. 0: nothing hit it.
	var touched: int = 0


class Shot:
	## Metres along the line, to the right, before the marble is played from there.
	var side: float = 0.0
	## The way on the ground, in radians, and the force from 0 to 1.
	var angle: float = 0.0
	var force: float = 0.5


## What a shot brought.
class Outcome:
	var who: int = NOBODY
	## Marbles that change hands, and to whom.
	var won: Array[Marble] = []
	var winner: int = NOBODY
	## How many lie in the hole.
	var fell: int = 0
	var again: bool = false
	## The throw at the line that decides who begins: metres beside it.
	var off_line: float = -1.0
	## Set after the second of these throws: who begins.
	var begins: int = NOBODY
	## Two or more were hit, but the other was faster with his "haram": only one is taken.
	var refused: bool = false
	## The marble of the shooter stays in the circle: he is out of this round.
	var stuck: bool = false
	## The marble of the other was hit: "mour", he is out of this round.
	var dead: bool = false
	var round_over: bool = false


var kind: Kind = Kind.CIRCLE
var turn: int = YOU
var winner: int = NOBODY
## The marbles in the pocket. In the chase: the marbles won.
var owned: Array[int] = [0, 0]
## The marbles on the ground that are not shot: the stake of the circle and of the rows.
var marbles: Array[Marble] = []
## The marble each player shoots with. It is in the hand (null) until it is played.
var shooters: Array[Marble] = [null, null]
## The handful of the hole.
var handful: Array[Marble] = []
var shots: int = 0
## Both still throw at the line to see who begins.
var opening: bool = false
var rounds: int = 0

var _config: BiyConfig
var _rng: RandomNumberGenerator
var _off: Array[float] = [-1.0, -1.0]
var _first: int = YOU
var _round_shots: int = 0
var _hits: int = 0


func _init(config: BiyConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng


func start(which: Kind, first: int) -> void:
	kind = which
	turn = first
	_first = first
	winner = NOBODY
	shots = 0
	rounds = 0
	_hits = 0
	marbles.clear()
	handful.clear()
	shooters = [null, null]
	_off = [-1.0, -1.0]
	var begins: int = 0 if kind == Kind.CHASE else _config.pocket
	owned = [begins, begins]
	opening = with_line()
	if kind == Kind.HOLE:
		_fill_hand()
	elif kind == Kind.CHASE:
		_lay_chase()


## The circle and the rows are shot at from a line, "l-lari".
func with_line() -> bool:
	return kind == Kind.CIRCLE or kind == Kind.ROW


## A test, or a game without the throws at the line.
func begin_round(first: int) -> void:
	opening = false
	_first = first
	turn = first
	rounds += 1
	_round_shots = 0
	shooters = [null, null]
	marbles.clear()
	for who: int in 2:
		owned[who] -= _config.stake
	if kind == Kind.CIRCLE:
		_lay_circle()
	else:
		_lay_rows()


func _new_marble(place: Vector2, radius: float) -> Marble:
	var marble: Marble = Marble.new()
	marble.place = place
	marble.radius = radius
	marble.look = _rng.randi() % 8
	return marble


## A small heap, spread out flat: one in the middle, the others around it.
func _lay_circle() -> void:
	marbles.append(_new_marble(Vector2.ZERO, _config.radius))
	var around: int = _config.stake * 2 - 1
	var turned: float = _rng.randf() * TAU
	for i: int in around:
		marbles.append(_new_marble(Vector2.from_angle(turned + i * TAU / around) * _config.circle_gap, _config.radius))


## Each player lays his marbles side by side; about two spans lie between the two rows.
func _lay_rows() -> void:
	for row: int in 2:
		for i: int in _config.stake:
			marbles.append(_new_marble(Vector2((i - (_config.stake - 1) * 0.5) * _config.row_gap, (0.5 - row) * _config.rows_apart), _config.radius))


func _fill_hand() -> void:
	handful.clear()
	for i: int in _config.hole_stake * 2:
		handful.append(_new_marble(line_place(turn, 0.0) + _in_hand(i), _config.radius))


func _in_hand(i: int) -> Vector2:
	return Vector2.from_angle(i * TAU / (_config.hole_stake * 2.0)) * _config.radius * 1.6


func _lay_chase() -> void:
	var angle: float = _rng.randf() * TAU
	var first: Vector2 = Vector2.from_angle(angle) * _config.chase_far * _rng.randf_range(0.8, 1.0)
	var second: Vector2 = first
	while first.distance_to(second) < _config.chase_least:
		second = Vector2.from_angle(_rng.randf() * TAU) * _config.chase_far * _rng.randf_range(0.3, 1.0)
	shooters = [_new_marble(first, _config.chase_radius), _new_marble(second, _config.chase_radius)]


## Where a player shoots from when his marble is in the hand. Simo is on the side of +z.
func line_place(who: int, side: float) -> Vector2:
	if kind == Kind.HOLE:
		return Vector2(0.0, _config.hole_line if who == YOU else -_config.hole_line)
	if opening:
		# Side by side, so that the second does not knock the first one away.
		return Vector2(_config.line_beside if who == YOU else -_config.line_beside, _config.line - _config.line_throw)
	return Vector2(side, _config.line)


## Where the next shot starts.
func start_place(side: float) -> Vector2:
	return line_place(turn, side) if shooters[turn] == null else shooters[turn].place


func from_line() -> bool:
	return shooters[turn] == null


func shooter_radius() -> float:
	return _config.chase_radius if kind == Kind.CHASE else _config.radius if kind == Kind.HOLE else _config.shooter_radius


## Everything that can roll now.
func rolling() -> Array[Marble]:
	var all: Array[Marble] = marbles + handful
	for one: Marble in shooters:
		if one != null:
			all.append(one)
	return all


# --- A shot ---------------------------------------------------------------------------------

func shoot(shot: Shot) -> void:
	shots += 1
	_round_shots += 1
	_hits = 0
	for one: Marble in rolling():
		one.touched = 0
	# The thumb slips a little more when it pushes hard.
	var slips: float = _config.slip + _config.slip_strong * shot.force * shot.force
	var way: Vector2 = Vector2.from_angle(shot.angle + deg_to_rad(_rng.randfn(0.0, slips)))
	var speed: float = clampf(shot.force, 0.03, 1.0) * _config.most_speed
	if kind == Kind.HOLE:
		var from: Vector2 = line_place(turn, shot.side)
		for i: int in handful.size():
			var one: Marble = handful[i]
			one.place = from + _in_hand(i)
			one.speed = way.rotated(deg_to_rad(_rng.randfn(0.0, _config.spread))) * speed * maxf(0.5, _rng.randfn(1.0, _config.spread_speed))
		return
	if shooters[turn] == null:
		shooters[turn] = _new_marble(line_place(turn, shot.side), shooter_radius())
	shooters[turn].speed = way * speed


## Moves everything. False when all of them lie still.
func step(delta: float) -> bool:
	var all: Array[Marble] = rolling()
	var part: float = delta / _config.steps
	for i: int in _config.steps:
		if not _part(all, part):
			return false
	return true


func _part(all: Array[Marble], delta: float) -> bool:
	var moves: bool = false
	for one: Marble in all:
		if one.in_hole:
			continue
		if kind == Kind.HOLE:
			_near_hole(one, delta)
		if one.speed == Vector2.ZERO:
			continue
		one.place += one.speed * delta
		one.speed = one.speed.move_toward(Vector2.ZERO, _config.brake * delta)
		if one.place.length() > _config.ground:
			var out: Vector2 = one.place.normalized()
			one.place = out * _config.ground
			if one.speed.dot(out) > 0.0:
				one.speed = one.speed.bounce(out) * _config.edge_bounce
		moves = moves or one.speed != Vector2.ZERO
	for i: int in all.size():
		for j: int in range(i + 1, all.size()):
			_meet(all[i], all[j])
	return moves


## The slope pulls it in; slow enough, it falls.
func _near_hole(one: Marble, delta: float) -> void:
	var far: float = one.place.length()
	if far >= _config.slope:
		return
	if far < _config.hole and one.speed.length() < _config.falls_below:
		one.in_hole = true
		one.speed = Vector2.ZERO
		var below: int = 0
		for other: Marble in handful:
			below += 1 if other.in_hole else 0
		one.place = Vector2.from_angle(below * 2.4) * _config.radius * (0.0 if below == 1 else 1.7)
		return
	one.speed -= one.place / maxf(far, 0.001) * _config.slope_pull * delta


## The big marble of the shooter is heavier: it goes on after it has hit a small one.
func _meet(a: Marble, b: Marble) -> void:
	if a.in_hole or b.in_hole:
		return
	var between: Vector2 = b.place - a.place
	var far: float = between.length()
	if far >= a.radius + b.radius or far < 0.0001:
		return
	var way: Vector2 = between / far
	var share: float = pow(a.radius, 3.0) / (pow(a.radius, 3.0) + pow(b.radius, 3.0))
	var push: Vector2 = way * (a.radius + b.radius - far)
	a.place -= push * (1.0 - share)
	b.place += push * share
	var closing: float = (a.speed - b.speed).dot(way)
	if closing <= 0.0:
		return
	var change: Vector2 = way * closing * (1.0 + _config.bounce)
	a.speed -= change * (1.0 - share)
	b.speed += change * share
	for one: Marble in [a, b]:
		if one.touched == 0 and one != shooters[turn]:
			_hits += 1
			one.touched = _hits


## How many marbles this shot has hit until now.
func hits_now() -> int:
	return _hits


## When everything lies still: who wins what, and who plays now. `all_of_them`: whoever hit two
## marbles of the rows was fast enough with his "halal".
func settle(all_of_them: bool = true) -> Outcome:
	for one: Marble in rolling():
		one.speed = Vector2.ZERO
	var out: Outcome = Outcome.new()
	out.who = turn
	if opening:
		_settle_line(out)
		return out
	match kind:
		Kind.CIRCLE:
			_settle_circle(out)
		Kind.ROW:
			_settle_rows(out, all_of_them)
		Kind.HOLE:
			_settle_hole(out)
		Kind.CHASE:
			_settle_chase(out)
	if winner == NOBODY and not out.again and not out.round_over:
		turn = 1 - turn
	if out.round_over and winner == NOBODY:
		begin_round(1 - _first)
	if kind == Kind.HOLE and winner == NOBODY:
		_fill_hand()
	return out


## Whose marble lies nearer to the line begins.
func _settle_line(out: Outcome) -> void:
	out.off_line = absf(shooters[turn].place.y - _config.line)
	_off[turn] = out.off_line
	if _off[1 - turn] < 0.0:
		turn = 1 - turn
		return
	out.begins = YOU if _off[YOU] <= _off[RIVAL] else RIVAL
	begin_round(out.begins)


func _settle_circle(out: Outcome) -> void:
	for one: Marble in marbles:
		if one.place.length() > _config.circle:
			out.won.append(one)
	for one: Marble in out.won:
		marbles.erase(one)
	owned[turn] += out.won.size()
	if not out.won.is_empty():
		out.winner = turn
	out.stuck = shooters[turn].place.length() <= _config.circle and not marbles.is_empty()
	out.dead = shooters[1 - turn] != null and shooters[1 - turn].touched > 0
	if out.stuck or out.dead:
		# Who is left alone takes everything that still lies in the circle.
		var takes: int = 1 - turn if out.stuck else turn
		owned[takes] += marbles.size()
		out.winner = takes
		if out.stuck:
			out.won.clear()
		out.won.append_array(marbles)
		marbles.clear()
	out.again = not out.won.is_empty() and out.winner == turn
	_end_of_round(out)


## What was hit is his, and he shoots again. Two at once: only with "halal", before the other says
## "haram"; then the one that was hit first is enough.
func _settle_rows(out: Outcome, all_of_them: bool) -> void:
	for one: Marble in marbles:
		if one.touched > 0:
			out.won.append(one)
	out.won.sort_custom(func(a: Marble, b: Marble) -> bool: return a.touched < b.touched)
	if out.won.size() > 1 and not all_of_them:
		out.refused = true
		out.won.resize(1)
	for one: Marble in out.won:
		marbles.erase(one)
	owned[turn] += out.won.size()
	if not out.won.is_empty():
		out.winner = turn
		out.again = true
	shooters[turn] = null
	_end_of_round(out)


func _end_of_round(out: Outcome) -> void:
	if not marbles.is_empty() and _round_shots < _config.most_shots:
		return
	# Nobody gets the last ones: they go back to whoever has less.
	while not marbles.is_empty():
		marbles.pop_back()
		owned[YOU if owned[YOU] <= owned[RIVAL] else RIVAL] += 1
	out.round_over = true
	out.again = false
	for who: int in 2:
		if owned[who] < _config.stake:
			winner = 1 - who
	if winner == NOBODY and rounds >= _config.most_rounds and (owned[YOU] != owned[RIVAL] or rounds >= _config.most_rounds + 2):
		winner = _ahead()


## Even: the thrower wins the whole stake and throws again. Odd: the other takes it. With no
## marble at all in the hole he has missed: that is not "even".
func _settle_hole(out: Outcome) -> void:
	for one: Marble in handful:
		out.fell += 1 if one.in_hole else 0
	out.again = out.fell > 0 and out.fell % 2 == 0
	out.winner = turn if out.again else 1 - turn
	out.won = handful.duplicate()
	owned[out.winner] += _config.hole_stake
	owned[1 - out.winner] -= _config.hole_stake
	if owned[1 - out.winner] < _config.hole_stake:
		winner = out.winner
	elif shots >= _config.most_throws:
		winner = _ahead()


## Touched: the marble is his. Both lay down new ones, and the one who lost shoots first.
func _settle_chase(out: Outcome) -> void:
	if shooters[1 - turn].touched == 0:
		return
	out.won.append(shooters[1 - turn])
	out.winner = turn
	owned[turn] += 1
	if owned[turn] >= _config.chase_wins:
		winner = turn
	else:
		_lay_chase()


func _ahead() -> int:
	return DRAW if owned[YOU] == owned[RIVAL] else YOU if owned[YOU] > owned[RIVAL] else RIVAL


# --- Aiming ---------------------------------------------------------------------------------

## What the player looks at: the hole, the line, the marble of the other, or one of the stake.
func targets(from: Vector2) -> Array[Vector2]:
	var found: Array[Vector2] = []
	if opening:
		return [Vector2(from.x, _config.line)]
	if kind == Kind.HOLE:
		return [Vector2.ZERO]
	if kind == Kind.CHASE:
		return [shooters[1 - turn].place]
	for one: Marble in marbles:
		found.append(one.place)
	if kind == Kind.CIRCLE and shooters[1 - turn] != null:
		found.append(shooters[1 - turn].place)
	found.sort_custom(func(a: Vector2, b: Vector2) -> bool: return _costs(from, a) < _costs(from, b))
	return found


## How bad a target is: far away, far from the edge of the circle, or with another one before it.
func _costs(from: Vector2, marble: Vector2) -> float:
	var costs: float = from.distance_to(marble)
	if kind == Kind.CIRCLE and marble.length() <= _config.circle:
		costs += _to_leave(marble, (marble - from).normalized())
	if hits(from, (marble - from).angle()) < from.distance_to(marble) - _config.radius * 4.0:
		costs += 0.4
	return costs


## Metres from a place inside the circle to its edge.
func _to_leave(place: Vector2, way: Vector2) -> float:
	var along: float = place.dot(way)
	return -along + sqrt(maxf(0.0, along * along + _config.circle * _config.circle - place.length_squared()))


## The first marble on this way, as metres to it, or INF.
func hits(from: Vector2, angle: float) -> float:
	var way: Vector2 = Vector2.from_angle(angle)
	var least: float = INF
	for one: Marble in rolling():
		if one == shooters[turn] or one in handful:
			continue
		var both: float = one.radius + shooter_radius()
		var to: Vector2 = one.place - from
		var along: float = to.dot(way)
		var aside: float = absf(to.cross(way))
		if along > 0.0 and aside < both:
			least = minf(least, along - sqrt(both * both - aside * aside))
	return least


## The force that lets a marble roll so far, with this speed left at the end.
func force_for(metres: float, left: float) -> float:
	return clampf(sqrt(2.0 * _config.brake * maxf(0.0, metres) + left * left) / _config.most_speed, 0.05, 1.0)


## From which to which force a shot at this target is good.
func good_force(from: Vector2, target: Vector2) -> Vector2:
	var far: float = from.distance_to(target)
	if opening:
		return Vector2(force_for(far - _config.line_good, 0.0), force_for(far + _config.line_good, 0.0))
	if kind == Kind.HOLE:
		return Vector2(force_for(far - _config.slope * 0.5, 0.0), force_for(far, _config.falls_below * 0.75))
	if kind != Kind.CIRCLE or target.length() > _config.circle:
		return Vector2(force_for(far + 0.06, 0.0), 1.0)
	# Both must leave the circle: the marble, and the one that hit it, which has lost much of its speed.
	var share: float = pow(_config.shooter_radius, 3.0) / (pow(_config.shooter_radius, 3.0) + pow(_config.radius, 3.0))
	var kept: float = 1.0 - (1.0 + _config.bounce) * (1.0 - share)
	var out: float = _to_leave(target, (target - from).normalized()) + 0.05
	return Vector2(minf(0.92, force_for(far, sqrt(2.0 * _config.brake * out) / maxf(0.2, kept))), 1.0)


## What the other player does: the best marble, with the mistakes of a boy.
func choose() -> Shot:
	var best: Shot = Shot.new()
	var aim: Vector2 = Vector2.ZERO
	var least: float = INF
	var sides: Array[float] = [0.0]
	if from_line() and with_line() and not opening:
		sides = [0.0, -0.3, 0.3, -0.15, 0.15]
	for side: float in sides:
		var from: Vector2 = start_place(side)
		for target: Vector2 in targets(from):
			var costs: float = _costs(from, target) + _rng.randf() * 0.05
			if costs < least:
				least = costs
				best.side = side
				aim = target
	var start: Vector2 = start_place(best.side)
	var good: Vector2 = good_force(start, aim)
	best.force = lerpf(good.x, good.y, 0.5 if kind == Kind.HOLE or opening else 0.25)
	best.force = clampf(best.force * _rng.randfn(1.0, _config.force_error), 0.1, 1.0)
	best.angle = (aim - start).angle() + deg_to_rad(_rng.randfn(0.0, _config.throw_error if kind == Kind.HOLE else _config.aim_error))
	return best
