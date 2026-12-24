extends GutTest
## The rules of the fourth round: what a card takes, the calls, the count of a deal.

var _config: RondaConfig


func before_each() -> void:
	_config = RondaConfig.new()


func _match(luck: int = 1) -> RondaMatch:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = luck
	var game: RondaMatch = RondaMatch.new(_config, rng)
	game.start(41)
	return game


## A card by its face and suit.
func _card(face: int, suit: int = 0) -> int:
	return RondaMatch.FACES.find(face) + suit * 10


func _cards(faces: Array[int], suit: int = 0) -> Array[int]:
	var found: Array[int] = []
	for face: int in faces:
		found.append(_card(face, suit))
	return found


func _put(game: RondaMatch, on_table: Array[int], mine: Array[int], theirs: Array[int]) -> void:
	game.table = on_table
	game.hands = [mine, theirs]
	game.score = [0, 0]
	game._forget_hit()


func test_four_cards_on_the_table_are_neither_equal_nor_neighbours() -> void:
	for luck: int in 200:
		var game: RondaMatch = _match(luck)
		assert_eq(game.table.size() + game.cards_left(), 40)
		for a: int in 4:
			for b: int in a:
				if absi(RondaMatch.rank(game.table[a]) - RondaMatch.rank(game.table[b])) <= 1:
					fail_test("a pair or a run on the table, luck %d" % luck)
					return


func test_a_card_takes_its_equal_and_the_run_above() -> void:
	var game: RondaMatch = _match()
	_put(game, _cards([5, 6, 7, 10, 12]), _cards([1, 2, 5], 1), _cards([3, 3, 4], 2))
	var done: RondaMatch.Play = game.play(0, _card(5, 1))
	assert_eq(done.taken, _cards([5, 6, 7, 10]), "the ten follows the seven, the twelve stays")
	assert_eq(game.table, _cards([12]))
	assert_eq(game.won[0].size(), 5)
	assert_eq(done.points, 0)


func test_a_card_without_its_equal_stays_on_the_table() -> void:
	var game: RondaMatch = _match()
	_put(game, _cards([6, 7]), _cards([5, 1, 2], 1), _cards([3, 3, 4], 2))
	var done: RondaMatch.Play = game.play(0, _card(5, 1))
	assert_false(done.takes(), "a run alone is not taken")
	assert_eq(game.table.size(), 3)


func test_bount_khamsa_achra() -> void:
	var game: RondaMatch = _match()
	_put(game, _cards([1, 12]), [_card(5, 0), _card(5, 1), _card(2, 1)], [_card(5, 2), _card(5, 3), _card(3, 2)])
	game.play(0, _card(5, 0))
	var second: RondaMatch.Play = game.play(1, _card(5, 2))
	assert_eq([second.equals, second.points], [2, 1])
	assert_eq(game.score, [0, 1] as Array[int])
	var third: RondaMatch.Play = game.play(0, _card(5, 1))
	assert_eq([third.equals, third.points, third.cancelled], [3, 5, 1])
	assert_eq(game.score, [5, 0] as Array[int], "the others gain nothing")
	assert_eq(game.won[0].size(), 3, "the pair comes back")
	assert_eq(game.won[1].size(), 0)
	game.play(1, _card(5, 3))
	assert_eq(game.score, [0, 10] as Array[int])
	assert_eq(game.won[1].size(), 4)


func test_a_hit_must_follow_at_once() -> void:
	var game: RondaMatch = _match()
	_put(game, _cards([1, 12]), [_card(5, 0), _card(5, 1), _card(2, 1)], [_card(3, 2), _card(5, 2), _card(7, 2)])
	game.play(0, _card(5, 0))
	game.play(1, _card(3, 2))
	var later: RondaMatch.Play = game.play(0, _card(5, 1))
	assert_true(later.takes())
	assert_eq(later.points, 0)


func test_an_empty_table_is_a_missa_but_not_with_the_last_card() -> void:
	var game: RondaMatch = _match()
	_put(game, _cards([4]), _cards([4, 1, 2], 1), _cards([7, 6, 10], 2))
	var done: RondaMatch.Play = game.play(0, _card(4, 1))
	assert_true(done.missa)
	assert_eq(game.score[0], 1)
	_put(game, _cards([4]), _cards([4], 1), [])
	game._deck.clear()
	assert_false(game.play(0, _card(4, 1)).missa)


func test_a_bount_with_a_missa_gives_two() -> void:
	var game: RondaMatch = _match()
	_put(game, [], _cards([4, 1, 2], 1), _cards([4, 6, 10], 2))
	game.play(0, _card(4, 1))
	assert_eq(game.play(1, _card(4, 2)).points, 2)


func test_the_stronger_call_takes_the_points_of_the_other() -> void:
	var game: RondaMatch = _match()
	_put(game, [], [_card(3, 0), _card(3, 1), _card(7, 0)], [_card(1), _card(2), _card(4)])
	assert_eq(game.announce(), [Vector3i(0, RondaMatch.Call.RONDA, 1)] as Array[Vector3i])
	_put(game, [], [_card(3, 0), _card(3, 1), _card(7, 0)], [_card(6, 0), _card(6, 1), _card(4)])
	game.announce()
	assert_eq(game.score, [0, 2] as Array[int])
	_put(game, [], [_card(1, 0), _card(1, 1), _card(1, 2)], [_card(6, 0), _card(6, 1), _card(4)])
	game.announce()
	assert_eq(game.score, [6, 0] as Array[int], "a tringla beats every ronda")


func test_whole_matches_keep_all_cards_and_end() -> void:
	for luck: int in 30:
		var game: RondaMatch = _match(luck)
		var deals: int = 0
		while game.winner == RondaMatch.NOBODY and deals < 60:
			while not game.deal_is_over():
				if game.hands_are_empty():
					game.deal_hands()
					game.announce()
				game.play(game.turn, game.choose(game.turn))
				if game.table.size() + game.won[0].size() + game.won[1].size() + game.hands[0].size() + game.hands[1].size() + game.cards_left() != 40:
					fail_test("a card got lost")
					return
			game.finish_deal()
			assert_eq(game.won[0].size() + game.won[1].size(), 40)
			deals += 1
			if game.winner == RondaMatch.NOBODY:
				game.new_deal()
		assert_ne(game.winner, RondaMatch.NOBODY)
