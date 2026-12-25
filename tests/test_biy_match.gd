extends GutTest
## The four games of marbles, without a scene.

var config: BiyConfig
var game: BiyMatch
var _rng: RandomNumberGenerator


func before_each() -> void:
	config = BiyConfig.new()
	config.slip = 0.0
	config.slip_strong = 0.0
	_rng = RandomNumberGenerator.new()
	_rng.seed = 7
	game = BiyMatch.new(config, _rng)


func _shot(angle: float, force: float) -> BiyMatch.Shot:
	var shot: BiyMatch.Shot = BiyMatch.Shot.new()
	shot.angle = angle
	shot.force = force
	return shot


func _roll(all_of_them: bool = true) -> BiyMatch.Outcome:
	for i: int in 900:
		if not game.step(1.0 / 60.0):
			return game.settle(all_of_them)
	fail_test("the marbles never stop")
	return game.settle()


func _marble(place: Vector2, radius: float = 0.0135) -> BiyMatch.Marble:
	var marble: BiyMatch.Marble = BiyMatch.Marble.new()
	marble.place = place
	marble.radius = radius
	return marble


func _circle(places: Array[Vector2]) -> void:
	game.start(BiyMatch.Kind.CIRCLE, BiyMatch.YOU)
	game.begin_round(BiyMatch.YOU)
	game.marbles.clear()
	for place: Vector2 in places:
		game.marbles.append(_marble(place))


func test_the_nearer_one_to_the_line_begins() -> void:
	for near: int in 2:
		game.start(BiyMatch.Kind.CIRCLE, BiyMatch.YOU)
		assert_true(game.opening)
		assert_eq(game.marbles.size(), 0)
		for who: int in 2:
			assert_eq(game.turn, who)
			var far: float = config.line_throw + (0.02 if who == near else 0.3)
			game.shoot(_shot(PI * 0.5, game.force_for(far, 0.0)))
			var out: BiyMatch.Outcome = _roll()
			assert_almost_eq(out.off_line, 0.02 if who == near else 0.3, 0.03)
			assert_eq(out.begins, near if who == 1 else BiyMatch.NOBODY)
		assert_false(game.opening)
		assert_eq(game.turn, near)
		assert_eq(game.owned, [config.pocket - config.stake, config.pocket - config.stake] as Array[int])


func test_both_put_the_same_stake() -> void:
	for kind: BiyMatch.Kind in [BiyMatch.Kind.CIRCLE, BiyMatch.Kind.ROW]:
		game.start(kind, BiyMatch.YOU)
		game.begin_round(BiyMatch.YOU)
		assert_eq(game.marbles.size(), config.stake * 2)
		for one: BiyMatch.Marble in game.marbles:
			assert_true(kind == BiyMatch.Kind.ROW or one.place.length() < config.circle - config.radius)
			for other: BiyMatch.Marble in game.marbles:
				assert_true(one == other or one.place.distance_to(other.place) > config.radius * 2.0 + 0.01)
		assert_eq(game.start_place(0.2), Vector2(0.2, config.line), "they shoot from the line")


func test_a_marble_pushed_out_belongs_to_the_shooter_who_goes_on_from_there() -> void:
	_circle([Vector2(0.0, 0.1), Vector2(0.15, 0.0)])
	game.shoot(_shot(-PI * 0.5, 0.9))
	var out: BiyMatch.Outcome = _roll()
	assert_eq(out.won.size(), 1)
	assert_eq(game.owned[0], config.pocket - config.stake + 1)
	assert_eq(game.marbles.size(), 1)
	assert_true(out.again)
	assert_eq(game.turn, BiyMatch.YOU)
	assert_false(game.from_line())
	assert_gt(game.start_place(0.0).length(), config.circle)


func test_who_misses_leaves_his_marble_there_and_the_other_plays() -> void:
	_circle([Vector2(0.15, 0.0)])
	game.shoot(_shot(-PI * 0.5, 0.95))
	assert_false(_roll().again)
	assert_eq(game.turn, BiyMatch.RIVAL)
	assert_not_null(game.shooters[BiyMatch.YOU], "it can be hit now")


func test_who_stays_in_the_circle_is_out_and_the_other_takes_the_rest() -> void:
	_circle([Vector2(0.15, 0.0), Vector2(-0.15, 0.0)])
	game.shoot(_shot(-PI * 0.5, game.force_for(config.line, 0.0)))
	var out: BiyMatch.Outcome = _roll()
	assert_true(out.stuck)
	assert_true(out.round_over)
	assert_eq(out.winner, BiyMatch.RIVAL)
	assert_eq(out.won.size(), 2)
	assert_eq(game.owned, [3, 5] as Array[int], "after both have laid down a new stake")
	assert_eq(game.turn, BiyMatch.RIVAL, "the other begins the next round")


func test_who_hits_the_marble_of_the_other_says_mour_and_takes_the_rest() -> void:
	_circle([Vector2(0.15, 0.0), Vector2(-0.15, 0.0)])
	game.shooters[BiyMatch.RIVAL] = _marble(Vector2(0.5, 0.6), config.shooter_radius)
	var from: Vector2 = game.start_place(0.0)
	game.shoot(_shot((Vector2(0.5, 0.6) - from).angle(), 0.7))
	var out: BiyMatch.Outcome = _roll()
	assert_true(out.dead)
	assert_eq(out.winner, BiyMatch.YOU)
	assert_eq(game.owned, [5, 3] as Array[int])


func test_two_of_the_rows_need_halal() -> void:
	for fast: bool in [true, false]:
		game.start(BiyMatch.Kind.ROW, BiyMatch.YOU)
		game.begin_round(BiyMatch.YOU)
		game.shoot(_shot(-PI * 0.5, 0.95))
		var out: BiyMatch.Outcome = _roll(fast)
		assert_eq(game.hits_now(), 2, "the first one rolls against the one behind it")
		assert_eq(out.won.size(), 2 if fast else 1)
		assert_eq(out.refused, not fast)
		assert_true(out.again)
		assert_true(game.from_line(), "always from the line")
		assert_eq(game.owned[0], config.pocket - config.stake + (2 if fast else 1))


func test_a_miss_of_the_rows_passes_the_turn() -> void:
	game.start(BiyMatch.Kind.ROW, BiyMatch.YOU)
	game.begin_round(BiyMatch.YOU)
	game.shoot(_shot(-PI * 0.5 + 0.4, 0.95))
	assert_false(_roll().again)
	assert_eq(game.turn, BiyMatch.RIVAL)


func test_who_cannot_lay_down_his_stake_has_lost() -> void:
	_circle([Vector2(0.0, 0.1)])
	game.owned = [12, 2]
	game.shoot(_shot(-PI * 0.5, 0.95))
	assert_true(_roll().round_over)
	assert_eq(game.winner, BiyMatch.YOU)


## Puts so many marbles in the hole, without rolling.
func _throw(fell: int) -> BiyMatch.Outcome:
	for i: int in game.handful.size():
		game.handful[i].in_hole = i < fell
	return game.settle()


func test_even_wins_and_throws_again_odd_gives_them_away() -> void:
	config.pocket = 8
	game.start(BiyMatch.Kind.HOLE, BiyMatch.YOU)
	assert_eq(game.handful.size(), config.hole_stake * 2)
	assert_true(_throw(2).again)
	assert_eq(game.owned, [10, 6] as Array[int])
	assert_eq(game.turn, BiyMatch.YOU)
	assert_false(_throw(3).again)
	assert_eq(game.owned, [8, 8] as Array[int])
	assert_eq(game.turn, BiyMatch.RIVAL)
	assert_true(_throw(4).again)
	assert_eq(game.owned, [6, 10] as Array[int])


func test_a_throw_beside_the_hole_is_not_even() -> void:
	game.start(BiyMatch.Kind.HOLE, BiyMatch.YOU)
	assert_false(_throw(0).again)
	assert_eq(game.owned[1], config.pocket + config.hole_stake)


func test_the_hole_ends_when_one_cannot_pay() -> void:
	game.start(BiyMatch.Kind.HOLE, BiyMatch.RIVAL)
	for i: int in 4:
		assert_eq(game.winner, BiyMatch.NOBODY)
		_throw(4)
	assert_eq(game.winner, BiyMatch.RIVAL)


func test_a_good_throw_falls_and_a_wild_one_jumps_over() -> void:
	config.spread = 0.0
	config.spread_speed = 0.0
	game.start(BiyMatch.Kind.HOLE, BiyMatch.YOU)
	var good: Vector2 = game.good_force(game.start_place(0.0), Vector2.ZERO)
	assert_lt(good.x, good.y)
	game.shoot(_shot(-PI * 0.5, (good.x + good.y) * 0.5))
	assert_eq(_roll().fell, 4)
	game.start(BiyMatch.Kind.HOLE, BiyMatch.YOU)
	game.shoot(_shot(-PI * 0.5, 1.0))
	assert_eq(_roll().fell, 0)


func test_a_touch_wins_the_marble_in_the_chase() -> void:
	game.start(BiyMatch.Kind.CHASE, BiyMatch.YOU)
	assert_gte(game.shooters[0].place.distance_to(game.shooters[1].place), config.chase_least)
	var from: Vector2 = game.start_place(0.0)
	var angle: float = (game.shooters[1].place - from).angle()
	game.shoot(_shot(angle + PI, 0.1))
	assert_eq(_roll().won.size(), 0)
	assert_eq(game.turn, BiyMatch.RIVAL, "missed: the other shoots from where his marble lies")
	assert_almost_eq(game.shooters[0].place.distance_to(from), pow(0.1 * config.most_speed, 2.0) / (2.0 * config.brake), 0.01)
	game.turn = BiyMatch.YOU
	from = game.start_place(0.0)
	game.shoot(_shot((game.shooters[1].place - from).angle(), 0.9))
	assert_eq(_roll().won.size(), 1)
	assert_eq(game.owned, [1, 0] as Array[int])
	assert_eq(game.turn, BiyMatch.RIVAL, "who lost shoots first")


func test_no_energy_comes_from_nowhere() -> void:
	game.start(BiyMatch.Kind.CIRCLE, BiyMatch.YOU)
	game.begin_round(BiyMatch.YOU)
	game.shoot(_shot(-PI * 0.5, 1.0))
	var before: float = INF
	while game.step(1.0 / 60.0):
		var energy: float = 0.0
		for one: BiyMatch.Marble in game.rolling():
			energy += one.speed.length_squared() * pow(one.radius, 3.0)
			assert_lte(one.place.length(), config.ground + 0.04)
		assert_lte(energy, before + 0.0000001)
		before = energy


## Whole games between two like the rival: they end, nobody wins much more often, and not every
## shot is good.
func test_whole_games_end() -> void:
	config.slip = BiyConfig.new().slip
	config.slip_strong = BiyConfig.new().slip_strong
	for kind: BiyMatch.Kind in [BiyMatch.Kind.CIRCLE, BiyMatch.Kind.ROW, BiyMatch.Kind.HOLE, BiyMatch.Kind.CHASE]:
		var wins: Array[int] = [0, 0, 0]
		var shots: int = 0
		var gains: int = 0
		var stuck: int = 0
		var dead: int = 0
		var doubles: int = 0
		for i: int in 40:
			game.start(kind, i % 2)
			while game.winner == BiyMatch.NOBODY and game.shots < 500:
				game.shoot(game.choose())
				var out: BiyMatch.Outcome = _roll()
				gains += 1 if out.winner == out.who else 0
				stuck += int(out.stuck)
				dead += int(out.dead)
				doubles += int(kind == BiyMatch.Kind.ROW and out.won.size() > 1)
				if kind != BiyMatch.Kind.CHASE:
					assert_eq(game.owned[0] + game.owned[1] + game.marbles.size(), config.pocket * 2, "no marble gets lost")
			assert_ne(game.winner, BiyMatch.NOBODY)
			wins[game.winner] += 1
			shots += game.shots
		gut.p("%s: wins %s, %.1f shots a game, %.0f%% good, %d stuck, %d mour, %d doubles" % [BiyMatch.Kind.keys()[kind], wins, shots / 40.0, 100.0 * gains / shots, stuck, dead, doubles])
		assert_between(wins[0], 8, 32)
