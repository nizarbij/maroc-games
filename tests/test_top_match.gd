extends GutTest
## The rules of the second round: throwing, turning, knocking, winning, and the last smash.

const STEP: float = 1.0 / 60.0

var _config: TopConfig


func before_each() -> void:
	_config = load("res://maps/rooftop/top_config.tres")


func _top(spin: float, at: Vector2 = Vector2.ZERO, speed: Vector2 = Vector2.ZERO) -> SpinningTop:
	var top: SpinningTop = SpinningTop.new(_config)
	top.throw_at(at, speed, 1.0, 1.0)
	top.spin = spin
	return top


func _match(luck: int = 1) -> TopMatch:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = luck
	return TopMatch.new(_config, rng)


## Plays until `phase`, winding to the golden zone and pulling with an error of `miss`.
func _play_to(game: TopMatch, phase: TopMatch.Phase, miss: float = 0.0, pushes: bool = true) -> void:
	for i: int in 60 * 600:
		if game.phase == phase:
			return
		var held: bool = game.phase == TopMatch.Phase.WINDING and game.wound < _config.wind_good_from + 0.05
		var needles: bool = game.phase == TopMatch.Phase.PULLING or game.phase == TopMatch.Phase.AIMING
		var press: bool = needles and absf(game.needle - miss) < 0.12
		var lean: Vector2 = Vector2.ZERO
		if pushes and game.phase == TopMatch.Phase.SPINNING:
			lean = (game.tops[1].place - game.tops[0].place).normalized()
			if game.tops[0].place.length() > _config.circle_radius * 0.8:
				lean = -game.tops[0].place.normalized()
		game.tick(STEP, held, press, lean)
	fail_test("the match never reached phase %d" % phase)


func test_a_perfect_throw_turns_longest() -> void:
	assert_almost_eq(SpinningTop.strength(_config, 1.0, 1.0) * _config.best_seconds, _config.best_seconds, 0.01)
	assert_almost_eq(SpinningTop.strength(_config, 0.0, 0.0) * _config.best_seconds, _config.worst_seconds, 0.01)
	assert_gt(SpinningTop.strength(_config, 1.0, 0.2), SpinningTop.strength(_config, 0.5, 0.2))


func test_a_lonely_top_falls_when_its_time_is_over() -> void:
	var top: SpinningTop = _top(0.5)
	var seconds: float = 0.0
	while top.standing and seconds < 60.0:
		top.tick(STEP)
		seconds += STEP
	assert_almost_eq(seconds, 0.5 * _config.best_seconds, 0.5)


func test_the_faster_top_hits_harder() -> void:
	var fast: SpinningTop = _top(0.9, Vector2(-0.1, 0.0), Vector2(0.6, 0.0))
	var slow: SpinningTop = _top(0.45, Vector2(0.1, 0.0), Vector2(-0.6, 0.0))
	assert_gt(SpinningTop.meet(fast, slow, _config, true), _config.knock_from)
	assert_gt(0.45 - slow.spin, (0.9 - fast.spin) * 2.0, "the slow one loses more")
	assert_gt(absf(slow.speed.x), absf(fast.speed.x), "and is sent further away")


func test_equal_tops_lose_the_same() -> void:
	var a: SpinningTop = _top(0.7, Vector2(-0.1, 0.0), Vector2(0.5, 0.0))
	var b: SpinningTop = _top(0.7, Vector2(0.1, 0.0), Vector2(-0.5, 0.0))
	SpinningTop.meet(a, b, _config, true)
	assert_almost_eq(a.spin, b.spin, 0.0001)


func test_the_string_slips_when_wound_too_far() -> void:
	var game: TopMatch = _match()
	watch_signals(game)
	game.start()
	for i: int in roundi((_config.wind_seconds + 0.1) * 60.0):
		game.tick(STEP, true, false, Vector2.ZERO)
	assert_signal_emitted(game, "slipped")
	assert_lt(game.wound, _config.wind_good_from)


func test_the_match_ends_with_a_smash_that_breaks_the_other_top() -> void:
	var game: TopMatch = _match()
	game.start()
	watch_signals(game)
	_play_to(game, TopMatch.Phase.AIMING)
	assert_eq(game.points[game.last_winner], _config.games_to_win)
	assert_false(game.tops[game.loser()].standing, "the target lies on the ground")
	_play_to(game, TopMatch.Phase.SMASHED)
	assert_signal_emitted(game, "smashed")
	if game.last_winner == TopMatch.Who.PLAYER:
		assert_true(game.broke, "a well aimed smash breaks it")
	assert_true(game.tops[game.last_winner].standing, "the winner's top goes on turning")
	_play_to(game, TopMatch.Phase.MATCH_OVER)
	assert_eq(game.phase, TopMatch.Phase.MATCH_OVER)


func test_a_badly_aimed_smash_breaks_nothing() -> void:
	var game: TopMatch = _match()
	game.start()
	game.points = [_config.games_to_win, 0]
	game.last_winner = TopMatch.Who.PLAYER
	game.phase = TopMatch.Phase.AIMING
	game.tick(STEP, false, true, Vector2.ZERO)
	_play_to(game, TopMatch.Phase.SMASHED)
	assert_false(game.broke)


## Somebody who throws well wins most matches, and somebody who does nothing does not.
func test_skill_decides() -> void:
	var good: int = 0
	var lazy: int = 0
	for luck: int in 20:
		var game: TopMatch = _match(luck + 1)
		game.start()
		_play_to(game, TopMatch.Phase.MATCH_OVER)
		good += int(game.last_winner == TopMatch.Who.PLAYER)
		game = _match(luck + 1)
		game.start()
		_play_to(game, TopMatch.Phase.MATCH_OVER, 0.85, false)
		lazy += int(game.last_winner == TopMatch.Who.PLAYER)
	gut.p("wins out of 20: good %d, lazy %d" % [good, lazy])
	assert_gt(good, 12)
	assert_lt(lazy, 10)
