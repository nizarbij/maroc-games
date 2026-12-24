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
	game.deal()


func _all() -> int:
	return game.count(0) + game.count(1) + game.count(2) + game.pile.size()


## The best slap there is.
func _perfect() -> Array[SlapMatch.Effect]:
	var gesture: SlapMatch.Gesture = game.best_gesture()
	return game.slap(SlapMatch.blow(game.best_spot(gesture), gesture, game.best_force(), game.best_effect()))


func test_everybody_begins_with_the_same_number() -> void:
	for who: int in 3:
		assert_eq(game.count(who), config.cards)
	var order: Array[int] = game.order.duplicate()
	order.sort()
	assert_eq(order, [0, 1, 2] as Array[int])


func test_all_three_lay_as_many_as_the_first() -> void:
	for each: int in [1, 2, 5]:
		game.deal()
		game.lay(each)
		assert_eq(game.pile.size(), each * 3)
		for who: int in 3:
			assert_eq(game.count(who), config.cards - each)
			assert_eq(game.pile.filter(func(one: SlapMatch.Sticker) -> bool: return one.from == who).size(), each)


func test_nobody_lays_more_than_the_poorest_owns() -> void:
	game.hands[2].resize(2)
	assert_eq(game.most_stake(), 2)
	game.lay(5)
	assert_eq(game.pile.size(), 6)


func test_they_lie_on_top_of_each_other() -> void:
	game.lay(5)
	for one: SlapMatch.Sticker in game.pile:
		assert_lt(one.place.distance_to(game.pile_place), config.card_size * 0.2)


func test_what_turns_over_belongs_to_the_striker() -> void:
	for each: int in [1, 2, 5]:
		for bow: float in [0.0, 1.0]:
			game.deal()
			game.lay(each)
			game.bow = bow
			var who: int = game.who_plays()
			var before: int = game.count(who)
			var top: SlapMatch.Sticker = game.pile[0]
			var turned: int = _perfect().filter(func(e: SlapMatch.Effect) -> bool: return e.turns == 1).size()
			assert_gt(turned, 0)
			assert_eq(game.count(who), before + turned)
			assert_true(top in game.hands[who], "the top one first")
			assert_eq(_all(), 30)


func test_a_perfect_slap_turns_several() -> void:
	game.lay(2)
	assert_gte(game.turned_by(1.0), 3)
	assert_eq(game.turned_by(config.turns_from), 1)


func test_force_alone_is_not_enough() -> void:
	game.lay(1)
	game.bow = 1.0
	var beside: Vector2 = game.best_spot(SlapMatch.Gesture.FLAT)
	assert_eq(game.good_force(game.pile_place, SlapMatch.Gesture.HOLLOW, Vector2.ZERO), Vector2.ZERO, "straight on top, with the wrong hand")
	var plain: Vector2 = game.good_force(beside, SlapMatch.Gesture.FLAT, Vector2.ZERO)
	var swept: Vector2 = game.good_force(beside, SlapMatch.Gesture.FLAT, game.best_effect())
	assert_gt(swept.y - swept.x, (plain.y - plain.x) * 1.4, "the sweep under the edge helps")
	var clumsy: int = game.turned_by(game.quality(beside, SlapMatch.Gesture.FLAT, game.best_force(), Vector2.ZERO))
	assert_lt(clumsy, game.turned_by(game.quality(beside, SlapMatch.Gesture.FLAT, game.best_force(), game.best_effect())), "and turns more")
	assert_eq(game.good_force(game.pile_place * 2.0 - beside, SlapMatch.Gesture.FLAT, game.best_effect()), Vector2.ZERO, "the wrong side")
	assert_eq(game.slap(SlapMatch.blow(beside, SlapMatch.Gesture.FLAT, 1.0, game.best_effect()))[0].turns, 2, "too strong: it goes round and hides again")
	assert_eq(game.pile.size(), 3)


func test_the_right_sweep_gives_green_on_the_stickers() -> void:
	for each: int in [1, 5]:
		for bow: float in [0.0, 1.0]:
			game.deal()
			game.lay(each)
			game.bow = bow
			for way: int in 8:
				var at: Vector2 = game.pile_place + Vector2.from_angle(way * PI / 4.0) * 0.03
				var good: Vector2 = game.good_force(at, game.best_gesture(), game.best_effect())
				assert_gt(good.y - good.x, 0.1)


func test_the_green_part_tells_the_truth() -> void:
	for each: int in [1, 3, 5]:
		for miss: float in [0.0, 0.012, 0.02]:
			game.deal()
			game.lay(each)
			var gesture: SlapMatch.Gesture = game.best_gesture()
			var at: Vector2 = game.best_spot(gesture) + Vector2(miss, 0.0)
			var good: Vector2 = game.good_force(at, gesture, game.best_effect())
			for i: int in 21:
				var force: float = i / 20.0
				if minf(absf(force - good.x), absf(force - good.y)) > 0.001:
					assert_eq(game.turned_by(game.quality(at, gesture, force, game.best_effect())) > 0, force > good.x and force < good.y)


func test_the_next_player_tries_after_every_slap() -> void:
	game.lay(2)
	for i: int in 6:
		assert_eq(game.who_plays(), game.order[i % 3])
		game.slap(SlapMatch.blow(Vector2(2.0, 2.0), SlapMatch.Gesture.FLAT, 0.5, Vector2.ZERO))
	assert_eq(game.pile.size(), 6, "a slap beside the pile wins nothing")


func test_stopping_gives_the_pile_back() -> void:
	game.lay(3)
	game.give_back()
	for who: int in 3:
		assert_eq(game.count(who), config.cards)


func test_whole_games_end_when_somebody_has_nothing() -> void:
	var wins: Array[int] = [0, 0, 0]
	var slaps: int = 0
	var most: int = 0
	var hits: int = 0
	for i: int in 200:
		game.deal()
		while not game.is_over() and game.slaps < 3000:
			if game.pile.is_empty():
				game.lay(1 + i % 3)
				continue
			var left: int = game.pile.size()
			game.slap(game.choose(game.who_plays()))
			hits += int(game.pile.size() < left)
			assert_true(_all() == 30)
		assert_true(game.is_over())
		assert_eq(mini(game.count(0), mini(game.count(1), game.count(2))), 0)
		most = maxi(most, game.slaps)
		slaps += game.slaps
		for who: int in game.best_players():
			wins[who] += 1
	gut.p("wins %s, %d slaps in a game, longest %d, %d %% turn something" % [wins, slaps / 200, most, hits * 100 / slaps])
	assert_lt(slaps / 200, 350, "long with small stakes, but not endless: Simo can stop")
