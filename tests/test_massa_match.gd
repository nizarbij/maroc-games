extends GutTest
## The rules of the third round: a keeper and a player in each team, as many
## touches as wanted on the own pavement, one on the road, passes, tricks, tackles, five goals.

const STEP: float = 1.0 / 60.0

var _config: MassaConfig


func before_each() -> void:
	_config = load("res://maps/massa/massa_config.tres")


func _match(each: int, luck: int = 1) -> MassaMatch:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = luck
	var game: MassaMatch = MassaMatch.new(_config, rng)
	game.start(each)
	while game.phase == MassaMatch.Phase.KICKOFF:
		game.tick(STEP, Vector2.ZERO, false, false)
	return game


## A ball on the ground that nobody has.
func _loose(game: MassaMatch, at: Vector2) -> void:
	game.owner = null
	game.holder = null
	game.kicker = null
	game.ball = Vector3(at.x, 0.11, at.y)
	game.ball_speed = Vector3.ZERO


## `p` has the ball at the feet at this place.
func _gives(game: MassaMatch, p: MassaPlayer, at: Vector2) -> void:
	p.place = at
	p.facing = Vector2(p.attack(), 0.0)
	_loose(game, at + p.facing * 0.4)
	game._own(p)


func _wait(game: MassaMatch, seconds: float, lean: Vector2 = Vector2.ZERO) -> void:
	for i: int in roundi(seconds / STEP):
		game.tick(STEP, lean, false, false)


## The others go home, and only one player and the ball are left.
func _alone(luck: int = 1) -> MassaMatch:
	var game: MassaMatch = _match(1, luck)
	game.players[1].place = Vector2(4.6, -4.2)
	_loose(game, Vector2.ZERO)
	return game


func _fly(game: MassaMatch, from: Vector3, speed: Vector3, seconds: float = 1.0) -> void:
	_loose(game, Vector2.ZERO)
	game.ball = from
	game.ball_speed = speed
	for p: MassaPlayer in game.players:
		p.place = Vector2(-4.0 * p.attack(), -4.2)
	for i: int in roundi(seconds / STEP):
		if game.phase == MassaMatch.Phase.PLAYING:
			game.tick(STEP, Vector2.ZERO, false, false)


func test_each_team_has_the_chosen_number_of_players() -> void:
	assert_eq(_match(1).players.size(), 2)
	assert_eq(_match(2).players.size(), 4)


func test_a_ball_on_the_shutter_counts() -> void:
	var game: MassaMatch = _match(1)
	_fly(game, Vector3(2.0, 0.5, 0.5), Vector3(14.0, 1.0, 0.0), 0.5)
	assert_eq(game.goals, PackedInt32Array([1, 0]))
	assert_eq(game.phase, MassaMatch.Phase.GOAL)


func test_beside_or_above_the_frame_does_not_count() -> void:
	var game: MassaMatch = _match(1)
	_fly(game, Vector3(3.0, 0.5, 2.3), Vector3(14.0, 1.0, 0.0), 0.3)
	assert_eq(game.goals, PackedInt32Array([0, 0]), "beside")
	_fly(game, Vector3(3.6, 2.9, 0.0), Vector3(14.0, 2.0, 0.0), 0.3)
	assert_eq(game.goals, PackedInt32Array([0, 0]), "above")


func test_on_the_own_pavement_the_ball_stays_at_the_feet() -> void:
	var game: MassaMatch = _alone()
	_gives(game, game.you, Vector2(-4.2, -1.0))
	for i: int in 150:
		game.tick(STEP, Vector2(0.4 if i < 60 else -0.4, 1.0).normalized() if i < 110 else Vector2(1.0, 0.0), false, false)
		if game.owner != game.you or game.you.place.distance_to(Vector2(game.ball.x, game.ball.z)) > 1.0:
			fail_test("the ball got lost at step %d" % i)
			return
		if -game.ball.x < _config.kerb_at:
			fail_test("the ball was led on the road")
			return
	assert_gt(game.you.place.y, 0.5, "and the player really ran")


## Whole matches: the rule of the road, and the pavements that are not yours.
func test_on_the_road_everybody_has_one_touch_only() -> void:
	var on_road: int = 0
	for each: int in [1, 2]:
		for luck: int in 3:
			var game: MassaMatch = _match(each, luck + 1)
			game.alone = true
			var last: Dictionary[String, MassaPlayer] = {"kicker": null}
			var twice: Array[int] = [0]
			game.blocked.connect(func(_p: MassaPlayer) -> void: last["kicker"] = null)
			game.saved.connect(func(_p: MassaPlayer, _kept: bool) -> void: last["kicker"] = null)
			game.tackled.connect(func(_p: MassaPlayer, _from: MassaPlayer, _taken: bool) -> void: last["kicker"] = null)
			game.phase_changed.connect(func(_phase: MassaMatch.Phase) -> void: last["kicker"] = null)
			var road: Array[int] = [0]
			game.kicked.connect(func(p: MassaPlayer, _what: MassaPlayer.Want) -> void:
				if not game.at_home(p, game.ball.x):
					road[0] += 1
					twice[0] += int(last["kicker"] == p)
				last["kicker"] = p)
			for i: int in 60 * 50:
				game.tick(STEP, Vector2.ZERO, false, false)
				if game._lost_for == 0.0 and game.kicker == null and game.owner == null:
					last["kicker"] = null
				if game.owner != null and not game.at_home(game.owner, game.ball.x) and not game._dead:
					fail_test("the ball was controlled on the road")
					return
				for p: MassaPlayer in game.players:
					if p.place.x * p.attack() > _config.kerb_at:
						fail_test("somebody stood on the pavement of the others")
						return
			assert_eq(twice[0], 0, "%d v %d: nobody kicks twice on the road" % [each, each])
			on_road += road[0]
	assert_gt(on_road, 30, "and the road is really played on")


func test_one_against_one_stays_on_the_pavement_until_the_ball_comes_back() -> void:
	var game: MassaMatch = _alone()
	var me: MassaPlayer = game.you
	me.place = Vector2(-3.6, 0.0)
	_gives(game, game.players[1], Vector2(4.2, 0.0))
	for i: int in 60:
		game.tick(STEP, Vector2(1.0, 0.0), false, false)
	assert_lt(me.place.x, -_config.kerb_at + 0.01, "held at the kerb")
	_loose(game, Vector2(-0.5, 0.0))
	game._came_back = true
	assert_true(game.may_leave(me))
	game.players[1].place = Vector2(4.6, -4.0)
	for i: int in 15:
		game.tick(STEP, Vector2(1.0, 0.0), false, false)
	assert_gt(me.place.x, -2.9, "out for the ball on the road")
	me.ask(MassaPlayer.Want.SHOOT, 0.5)
	_wait(game, 0.5, Vector2(1.0, 0.0))
	assert_true(game.kicker == me or game.goals[0] == 1 or game.ball.x > 1.0, "one kick")
	_loose(game, Vector2(0.0, 1.0))
	game.kicker = me
	assert_false(game.may_kick(me), "and not a second one")


## In each team the nearest to the garage keeps it, and the two never go for the same ball.
func test_one_keeps_the_garage_and_the_other_plays() -> void:
	var together: int = 0
	var frames: int = 0
	var changes: int = 0
	for luck: int in 6:
		var game: MassaMatch = _match(2, luck + 1)
		game.alone = true
		var before: MassaPlayer = game.keeper_of(1)
		for i: int in 60 * 40:
			game.tick(STEP, Vector2.ZERO, false, false)
			if game.phase != MassaMatch.Phase.PLAYING:
				continue
			frames += 1
			var ball: Vector2 = Vector2(game.ball.x, game.ball.z)
			for team: int in 2:
				var keeper: MassaPlayer = game.keeper_of(team)
				var other: MassaPlayer = game.mate_of(keeper)
				if game._from_garage(other) < game._from_garage(keeper) - _config.change_places - 0.15:
					fail_test("the one near the garage must keep it")
					return
				together += int(keeper.place.distance_to(ball) < 1.0 and other.place.distance_to(ball) < 1.0)
			changes += int(game.keeper_of(1) != before)
			before = game.keeper_of(1)
	assert_lt(float(together) / frames, 0.08, "hardly ever both on the ball")
	assert_gt(changes, 3, "and they change places")


func test_with_the_ball_sometimes_both_go_forward() -> void:
	var out: int = 0
	var home: int = 0
	for luck: int in 30:
		var game: MassaMatch = _match(2, luck + 1)
		_gives(game, game.you, Vector2(-3.6, 0.0))
		game.tick(STEP, Vector2.ZERO, false, false)
		out += int(game._both_out[0])
		home += int(not game._both_out[0])
	assert_gt(out, 4)
	assert_gt(home, 4)


func test_a_trick_sends_the_keeper_the_wrong_way_sometimes() -> void:
	var fooled: int = 0
	for luck: int in 30:
		var game: MassaMatch = _alone(luck + 1)
		_gives(game, game.you, Vector2(-3.6, 0.0))
		game.players[1].place = Vector2(4.2, 0.0)
		game.tick(STEP, Vector2(0.0, 1.0), false, false, 1.0, 0.0, true)
		assert_true(game.you.tricking())
		fooled += int(game.players[1].stun > 0.0)
		_wait(game, 0.2)
		assert_gt(game.you.place.y, 0.3, "a quick step")
	assert_between(fooled, 5, 25)


func test_a_leg_from_the_road_takes_the_ball_only_sometimes() -> void:
	var taken: int = 0
	for luck: int in 30:
		var game: MassaMatch = _match(2, luck + 1)
		for p: MassaPlayer in game.players:
			p.place = Vector2(-4.4 * p.attack(), -2.0)
		_gives(game, game.players[2], Vector2(3.7, 0.0))
		game._room_left = 0.0
		game._take(game.players[0])
		game.you.place = Vector2(2.7, 0.0)
		game.tick(STEP, Vector2.ZERO, false, false, 1.0, 0.0, true)
		taken += int(game.owner == null)
	assert_between(taken, 6, 24)


func test_over_a_side_line_the_others_play_it_with_the_foot() -> void:
	for line: float in [_config.far_line, _config.near_line]:
		var game: MassaMatch = _match(2)
		_loose(game, Vector2(0.5, line * 0.9))
		for p: MassaPlayer in game.players:
			p.place = Vector2(-4.0 * p.attack(), 0.0)
		game._last_team = 0
		game.ball_speed = Vector3(0.0, 0.5, signf(line) * 6.0)
		watch_signals(game)
		_wait(game, 0.3)
		assert_signal_emitted(game, "went_out")
		assert_eq(game.phase, MassaMatch.Phase.TOUCH)
		while game.phase == MassaMatch.Phase.TOUCH:
			game.tick(STEP, Vector2.ZERO, false, false)
		assert_eq(game.owner.team, 1, "the others have it")
		assert_ne(game.owner, game.keeper_of(1), "not their keeper")
		assert_null(game.holder, "at the feet, not in the hands")
		assert_almost_eq(game.ball.z, line, 0.3)
		assert_true(game._dead, "one touch")


func test_the_pass_button_without_the_ball_changes_the_player() -> void:
	var game: MassaMatch = _match(2)
	_gives(game, game.players[2], Vector2(4.2, 0.0))
	var me: MassaPlayer = game.you
	game.tick(STEP, Vector2.ZERO, true, false)
	assert_eq(game.you, game.mate_of(me))
	_wait(game, 0.5)
	assert_eq(game.you, game.mate_of(me), "and stays there")


func test_a_shot_goes_to_the_other_garage_and_a_button_can_be_early() -> void:
	var game: MassaMatch = _alone()
	var me: MassaPlayer = game.you
	me.place = Vector2(-1.4, 0.0)
	watch_signals(game)
	game.tick(STEP, Vector2.ZERO, false, true)
	assert_signal_not_emitted(game, "kicked", "too far")
	game._came_back = true
	for i: int in 30:
		game.tick(STEP, Vector2(1.0, 0.0), false, false)
	assert_signal_emitted(game, "kicked", "kicked on arrival, without pressing again")
	assert_gt(game.ball.x, 1.0)


func test_a_pass_reaches_the_friend_who_then_has_the_buttons() -> void:
	for luck: int in 6:
		var game: MassaMatch = _match(2, luck + 1)
		var me: MassaPlayer = game.you
		var mate: MassaPlayer = game.mate_of(me)
		game.players[2].place = Vector2(4.6, -4.2)
		game.players[3].place = Vector2(4.6, 2.5)
		mate.place = Vector2(0.5, -1.5)
		_gives(game, me, Vector2(-3.7, 0.8))
		game.tick(STEP, Vector2.ZERO, true, false)
		assert_eq(game.you, mate, "the buttons follow the pass")
		var got: bool = false
		for i: int in 60:
			game.tick(STEP, Vector2.ZERO, false, false)
			got = got or game.in_reach(mate)
		assert_true(got, "the friend gets it, luck %d" % luck)


func test_nobody_leaves_the_street_and_matches_end() -> void:
	for each: int in [1, 2]:
		for luck: int in 4:
			var game: MassaMatch = _match(each, luck + 1)
			var seconds: float = 0.0
			while game.phase != MassaMatch.Phase.MATCH_OVER and seconds < 600.0:
				seconds += STEP
				var me: MassaPlayer = game.you
				var way: Vector2 = Vector2(0.3, 0.1) if game.owner == me else me.place.direction_to(Vector2(game.ball.x, game.ball.z))
				game.tick(STEP, way, false, game.in_reach(me))
				for p: MassaPlayer in game.players:
					if absf(p.place.x) > 5.0 or p.place.y < _config.far_line - 0.4 or p.place.y > _config.near_line + 0.4:
						fail_test("a player left the street: %s" % p.place)
						return
				if absf(game.ball.x) > 5.2 or game.ball.y < 0.0 or not game.ball.is_finite():
					fail_test("the ball left the street: %s" % game.ball)
					return
			assert_eq(maxi(game.goals[0], game.goals[1]), _config.goals_to_win, "%d v %d ends" % [each, each])


func test_far_or_badly_placed_shots_are_weak() -> void:
	var game: MassaMatch = _alone()
	var me: MassaPlayer = game.you
	var power: Callable = func(place: Vector2, ball: Vector3) -> float:
		me.place = place
		me.facing = place.direction_to(Vector2(ball.x, ball.z))
		game.ball = ball
		game.ball_speed = Vector3.ZERO
		return game.shot_power(me)
	var best: float = power.call(Vector2(1.6, 0.0), Vector3(2.0, 0.11, 0.0))
	assert_gt(best, 0.95, "close, behind the ball, in front of the garage")
	assert_lt(power.call(Vector2(-4.6, 0.0), Vector3(-4.2, 0.11, 0.0)), best * 0.85, "far")
	assert_lt(power.call(Vector2(2.4, 0.0), Vector3(2.0, 0.11, 0.0)), best * 0.5, "on the wrong side of the ball")
	assert_lt(power.call(Vector2(4.3, 2.5), Vector3(4.4, 0.11, 2.2)), best * 0.7, "beside the garage")


## Shots at a garage kept by one player, waiting in the middle.
func _shots(power: float) -> int:
	var goals: int = 0
	for luck: int in 12:
		var game: MassaMatch = _alone(luck + 1)
		game.alone = true
		var keeper: MassaPlayer = game.players[1]
		keeper.place = Vector2(4.2, 0.0)
		keeper.wish = Vector2.ZERO
		game.ball = Vector3(-2.0, 0.4, 0.0)
		game.ball_speed = Vector3(_config.shot_speed * power, 1.6, (1.35 if luck % 2 == 0 else -1.35) / 7.1 * _config.shot_speed * power)
		for i: int in 80:
			if game.phase == MassaMatch.Phase.PLAYING and game.ball_speed.x > 0.0:
				game.tick(STEP, Vector2.ZERO, false, false)
		goals += int(game.goals[0] == 1)
	return goals


func test_a_keeper_dives_and_stops_weak_shots_but_not_every_strong_one() -> void:
	assert_eq(_shots(0.5), 0, "weak shots are always stopped")
	assert_gt(_shots(1.0), 3, "a strong shot in the corner can score")


func test_a_keeper_holds_a_slow_ball_then_plays_it() -> void:
	var game: MassaMatch = _alone()
	var keeper: MassaPlayer = game.players[1]
	keeper.place = Vector2(4.2, 0.0)
	game.players[1].facing = Vector2.LEFT
	game.you.place = Vector2(-4.0, 0.0)
	game.ball = Vector3(1.4, 0.3, 0.1)
	game.ball_speed = Vector3(8.0, 1.5, 0.0)
	watch_signals(game)
	for i: int in 30:
		game.tick(STEP, Vector2.ZERO, false, false)
	assert_signal_emitted(game, "saved")
	assert_eq(game.holder, keeper)
	assert_false(game.may_kick(game.you), "nobody takes it from the hands")
	for i: int in 60:
		game.tick(STEP, Vector2.ZERO, false, false)
	assert_null(game.holder, "put down again")
	assert_eq(game.goals, PackedInt32Array([0, 0]))


## Where the ball meets the other garage, and how fast it left.
func _shot(held: float, curl: float) -> Array[Vector3]:
	var game: MassaMatch = _alone()
	game.you.place = Vector2(0.6, 0.0)
	game.you.facing = Vector2.RIGHT
	game.ball = Vector3(1.0, 0.11, 0.0)
	game.ball_speed = Vector3.ZERO
	game.tick(STEP, Vector2.ZERO, false, true, held, curl)
	var speed: Vector3 = game.ball_speed
	var highest: float = 0.0
	for i: int in 120:
		if game.phase == MassaMatch.Phase.PLAYING and game.ball_speed.x > 0.0:
			game.tick(STEP, Vector2.ZERO, false, false)
			highest = maxf(highest, game.ball.y)
	return [speed, game.ball, Vector3(highest, 0.0, 0.0)]


func test_a_held_button_shoots_harder_and_too_long_shoots_over() -> void:
	assert_gt(_shot(1.0, 0.0)[0].length(), _shot(0.0, 0.0)[0].length() * 1.4)
	assert_gt(_shot(1.7, 0.0)[2].x, _config.goal_height, "over the garage")


func test_a_curled_shot_leaves_outside_and_comes_back_into_its_corner() -> void:
	for side: float in [-1.0, 1.0]:
		var shot: Array[Vector3] = _shot(1.0, side)
		var straight: float = shot[0].z / shot[0].x * 4.1
		assert_gt(shot[1].z * side, 0.6, "ends in the chosen corner")
		assert_lt(straight * side, shot[1].z * side - 0.5, "but did not leave towards it")


func test_a_rolling_ball_bounces_off_the_edge_of_the_pavement() -> void:
	var game: MassaMatch = _alone()
	_fly(game, Vector3(1.5, 0.11, 2.0), Vector3(7.0, 0.0, 0.0), 0.5)
	assert_lt(game.ball_speed.x, -1.0, "sent back")
	assert_lt(game.ball.x, _config.kerb_at)
	_fly(game, Vector3(1.5, 0.6, 2.0), Vector3(9.0, 1.0, 0.0), 0.25)
	assert_gt(game.ball.x, _config.kerb_at, "a lifted one gets over it")


func test_after_the_touch_on_the_road_a_wall_does_not_give_another_one() -> void:
	var game: MassaMatch = _alone()
	var me: MassaPlayer = game.you
	game._came_back = true
	me.place = Vector2(-0.6, 0.0)
	game.ball = Vector3(-0.2, 0.11, 0.0)
	me.ask(MassaPlayer.Want.SHOOT, 0.3)
	game.tick(STEP, Vector2.ZERO, false, false)
	assert_eq(game.kicker, me)
	game.ball = Vector3(0.0, 0.11, 2.2)
	game._wall(5.0)
	assert_true(game.used_touch(me), "it is still for the other one")
	game.players[1].place = Vector2(0.3, 2.2)
	game.ball_speed = Vector3.ZERO
	game.players[1].ask(MassaPlayer.Want.PASS, 0.3)
	game.tick(STEP, Vector2.ZERO, false, false)
	assert_false(game.used_touch(me), "now it is free again")


## A shot of the others at the garage of the player, who stands in the middle.
func _under_fire(game: MassaMatch, side: float) -> void:
	_loose(game, Vector2.ZERO)
	game.you.place = Vector2(-4.4, 0.0)
	game.players[1].place = Vector2(4.4, -3.0)
	game._last_team = 1
	game.ball = Vector3(2.5, 0.5, side * 0.8)
	game.ball_speed = Vector3(-17.0, 2.0, side * 1.5)


func test_the_player_dives_with_the_button_and_not_alone() -> void:
	for side: float in [-1.0, 1.0]:
		var game: MassaMatch = _match(1)
		_under_fire(game, side)
		assert_true(game.shot_comes())
		for i: int in 60:
			if game.phase == MassaMatch.Phase.PLAYING:
				game.tick(STEP, Vector2.ZERO, false, false)
		assert_eq(game.goals[1], 1, "without the button it is a goal")
		game = _match(1)
		watch_signals(game)
		_under_fire(game, side)
		_wait(game, 0.2)
		assert_true(game.may_dive())
		game.dive(Vector2.ZERO)
		assert_eq(game.you.dive, side, "helped to the right side")
		_wait(game, 0.5)
		assert_signal_emitted(game, "saved")
		assert_eq(game.goals[1], 0)


func test_the_keeper_gets_the_buttons_when_a_shot_is_prepared() -> void:
	var game: MassaMatch = _match(2)
	var shooter: MassaPlayer = game.players[2]
	game.you = game._of(0, 0)
	game.you.place = Vector2(0.0, 2.0)
	game._of(0, 1).place = Vector2(-4.2, 0.0)
	_gives(game, shooter, Vector2(3.9, -1.0))
	game._choose_keepers()
	watch_signals(game)
	game._ask_shot(shooter)
	assert_signal_emitted(game, "winds_up")
	game.tick(STEP, Vector2.ZERO, false, false)
	assert_true(game.danger())
	assert_eq(game.you, game.keeper_of(0))
	_wait(game, 0.8)
	assert_signal_emitted(game, "kicked", "then he shoots")


func test_trick_lift_and_volley_make_a_burning_shot() -> void:
	var game: MassaMatch = _alone()
	var me: MassaPlayer = game.you
	_gives(game, me, Vector2(-3.8, -0.5))
	_wait(game, 0.1)
	game.tick(STEP, Vector2(0.0, 1.0), false, false, 1.0, 0.0, true)
	assert_eq(game.combo[0], 1, "a trick")
	_wait(game, 0.45)
	game.tick(STEP, Vector2.ZERO, false, false, 1.0, 0.0, true)
	assert_eq(game.combo[0], 2, "flicked up")
	_wait(game, 0.45)
	assert_gt(game.ball.y, 0.8, "in the air")
	game.tick(STEP, Vector2.ZERO, false, true)
	game.tick(STEP, Vector2.ZERO, false, false)
	assert_eq(game.combo[0], 3, "hit in the air")
	assert_true(game.fire)
	assert_gt(game.ball_speed.x, 14.0)


func test_a_combo_ends_when_it_takes_too_long() -> void:
	var game: MassaMatch = _alone()
	_gives(game, game.you, Vector2(-4.0, 0.0))
	game._combo(0, MassaMatch.Move.STEP)
	_wait(game, _config.combo_seconds + 0.1)
	assert_eq(game.combo[0], 0)


func test_nobody_sinks_into_the_edge_of_the_pavement() -> void:
	var game: MassaMatch = _match(1)
	assert_eq(game.stands_at(-_config.kerb_at + 0.1), _config.kerb_height)
	assert_eq(game.stands_at(-_config.kerb_at + 0.5), 0.0)
