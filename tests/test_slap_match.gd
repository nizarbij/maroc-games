extends GutTest
## The rules of the fifth round.

var config: SlapConfig
var game: SlapMatch
var rng: RandomNumberGenerator


func before_each() -> void:
	config = SlapConfig.new()
	rng = RandomNumberGenerator.new()
	rng.seed = 5
	game = SlapMatch.new(config, rng)
	_start()


func _start() -> void:
	var staked: Array[SlapMatch.Sticker] = []
	for who: int in 3:
		staked.append_array(game.some_stake(game.new_album(who)))
	game.start(staked)


func _alone(kind: int, bow: float) -> SlapMatch.Sticker:
	var one: SlapMatch.Sticker = game.stickers[0]
	one.kind = kind
	one.bow = bow
	one.place = Vector2.ZERO
	game.stickers = [one]
	return one


func test_everybody_stakes_the_same_number() -> void:
	assert_eq(game.stickers.size(), 12)
	for who: int in 3:
		assert_eq(game.stickers.filter(func(one: SlapMatch.Sticker) -> bool: return one.from == who).size(), config.stake)
	var order: Array[int] = game.order.duplicate()
	order.sort()
	assert_eq(order, [0, 1, 2] as Array[int])


func test_the_stickers_do_not_cover_each_other() -> void:
	for a: SlapMatch.Sticker in game.stickers:
		for b: SlapMatch.Sticker in game.stickers:
			if a != b:
				assert_gt(a.place.distance_to(b.place), config.card_size)


func test_a_good_slap_wins_the_sticker() -> void:
	for kind: int in 3:
		for bow: float in [0.0, 1.0]:
			_start()
			var one: SlapMatch.Sticker = _alone(kind, bow)
			var gesture: SlapMatch.Gesture = SlapMatch.best_gesture(one)
			var at: Vector2 = game.best_spot(one, gesture)
			var good: Vector2 = game.good_force(one, at, gesture)
			assert_gt(good.y, good.x, "it can be won")
			var who: int = game.who_plays()
			var done: Array[SlapMatch.Effect] = game.slap(at, gesture, (good.x + good.y) * 0.5)
			assert_eq(done[0].turns, 1)
			assert_eq(one.won_by, who)
			assert_eq(game.points(who), config.worth[kind])
			assert_true(game.is_over())


func test_force_alone_is_not_enough() -> void:
	var one: SlapMatch.Sticker = _alone(0, 1.0)
	var at: Vector2 = game.best_spot(one, SlapMatch.Gesture.FLAT)
	assert_eq(game.slap(at, SlapMatch.Gesture.FLAT, 1.0)[0].turns, 2, "too strong: it goes round and hides again")
	assert_eq(one.won_by, SlapMatch.NOBODY)
	one = _alone(0, 1.0)
	assert_eq(game.good_force(one, one.place, SlapMatch.Gesture.HOLLOW), Vector2.ZERO, "the wrong gesture")
	assert_eq(game.good_force(one, one.place - one.bow_dir() * 0.08, SlapMatch.Gesture.FLAT), Vector2.ZERO, "the wrong side")


func test_gold_is_harder_than_plain() -> void:
	var one: SlapMatch.Sticker = _alone(0, 0.0)
	var plain: Vector2 = game.good_force(one, one.place, SlapMatch.Gesture.HOLLOW)
	one.kind = 2
	assert_gt(game.good_force(one, one.place, SlapMatch.Gesture.HOLLOW).x, plain.x)


func test_the_next_player_tries_after_every_slap() -> void:
	for i: int in 6:
		assert_eq(game.who_plays(), game.order[i % 3])
		game.slap(Vector2(2.0, 2.0), SlapMatch.Gesture.FLAT, 0.5)
	assert_eq(game.lying().size(), 12, "a slap beside everything wins nothing")


func test_two_can_turn_over_together() -> void:
	var a: SlapMatch.Sticker = game.stickers[0]
	var b: SlapMatch.Sticker = game.stickers[1]
	for one: SlapMatch.Sticker in [a, b]:
		one.kind = 0
		one.bow = 1.0
	a.place = Vector2(-0.066, 0.0)
	a.bow_way = 0.0
	b.place = Vector2(0.066, 0.0)
	b.bow_way = PI
	game.stickers = [a, b]
	game.slap(Vector2.ZERO, SlapMatch.Gesture.FLAT, 0.5)
	assert_true(game.is_over())
	assert_eq(a.won_by, b.won_by)


func test_whole_games_end_and_share_the_points() -> void:
	var wins: Array[int] = [0, 0, 0]
	var most: int = 0
	for i: int in 60:
		_start()
		while not game.is_over() and game.slaps < 300:
			var way: Vector4 = game.choose(game.who_plays())
			game.slap(Vector2(way.x, way.y), int(way.w) as SlapMatch.Gesture, way.z)
		assert_true(game.is_over())
		most = maxi(most, game.slaps)
		var all: int = 0
		for one: SlapMatch.Sticker in game.stickers:
			all += config.worth[one.kind]
		assert_eq(game.points(0) + game.points(1) + game.points(2), all)
		for who: int in game.best_players():
			wins[who] += 1
	gut.p("wins %s, longest game %d slaps" % [wins, most])
	assert_lt(most, 120, "no endless game")
