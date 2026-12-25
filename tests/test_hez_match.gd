extends GutTest
## The rules of hez 2: what fits, the 7, the 2, the cards that play again, the price of a hand.

var _config: HezConfig


func before_each() -> void:
	_config = HezConfig.new()


func _match(luck: int = 1) -> HezMatch:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = luck
	var game: HezMatch = HezMatch.new(_config, rng)
	game.start(100)
	return game


## A card by its face and suit.
func _card(face: int, suit: int = 0) -> int:
	return RondaMatch.FACES.find(face) + suit * 10


func _put(game: HezMatch, top: int, mine: Array[int], theirs: Array[int]) -> void:
	game.pile = [top]
	game.hands = [mine, theirs]
	game.deck.clear()
	for card: int in RondaMatch.CARDS:
		if card != top and card not in mine and card not in theirs:
			game.deck.append(card)
	game.turn = 0


func test_five_cards_each_and_a_first_card_without_a_power() -> void:
	for luck: int in 100:
		var game: HezMatch = _match(luck)
		assert_eq([game.hands[0].size(), game.hands[1].size(), game.pile.size(), game.cards_left()], [5, 5, 1, 29])
		assert_has([3, 4, 5, 6, 11], RondaMatch.face(game.top()))


func test_a_card_fits_by_its_face_or_its_suit() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(5, 2), _card(3, 0), _card(4, 1), _card(7, 3)], [_card(6)])
	assert_eq(game.playable(0), [_card(5, 2), _card(3, 0), _card(7, 3)] as Array[int])
	assert_eq(game.playable(1), [] as Array[int], "it is not their turn")


func test_who_cannot_play_draws_one_and_may_play_it() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(4, 1), _card(3, 2)], [_card(6)])
	game.deck.append(_card(6, 1))
	game.deck.erase(_card(6, 1))
	game.deck.append(_card(6, 1))
	var bad: HezMatch.Draw = game.draw(0)
	assert_false(bad.fits)
	assert_eq(game.turn, 1, "it does not fit: the turn is over")
	_put(game, _card(5, 0), [_card(4, 1), _card(3, 2)], [_card(6)])
	game.deck.erase(_card(5, 3))
	game.deck.append(_card(5, 3))
	assert_true(game.draw(0).fits)
	assert_eq(game.turn, 0)
	assert_eq(game.playable(0), [_card(5, 3)] as Array[int], "only the new card")
	game.pass_turn()
	assert_eq(game.turn, 1, "or he keeps it")
	assert_eq(game.hands[0].size(), 3)


func test_who_could_play_may_draw_too() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(4, 0), _card(3, 2)], [_card(6)])
	game.deck.erase(_card(5, 3))
	game.deck.append(_card(5, 3))
	assert_true(game.draw(0).fits)
	assert_eq(game.playable(0), [_card(5, 3)] as Array[int], "after that only the new card, not the old one")
	_put(game, _card(5, 0), [_card(2, 1), _card(3, 2)], [_card(6)])
	game.drawn = -1
	game.pending = 2
	assert_eq(game.draw(0).cards.size(), 2, "also instead of answering a 2")
	assert_eq(game.turn, 1)


func test_the_other_player_bluffs_but_not_near_the_end() -> void:
	_config.bluffs = 1.0
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(4, 0), _card(3, 0), _card(6, 0)], [_card(6, 1), _card(4, 1), _card(3, 1)])
	assert_eq(game.choose(0), -1)
	_put(game, _card(5, 0), [_card(4, 0), _card(3, 0), _card(6, 0)], [_card(6, 1), _card(4, 1)])
	assert_ne(game.choose(0), -1, "the other has two cards left")
	_put(game, _card(5, 0), [_card(2, 0), _card(3, 0), _card(6, 0)], [_card(6, 1), _card(4, 1), _card(3, 1)])
	game.pending = 2
	assert_eq(game.choose(0), _card(2, 0), "nobody swallows a 2 for a bluff")


func test_a_seven_goes_on_everything_and_calls_a_suit() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(7, 3), _card(3, 0)], [_card(7, 1), _card(4, 2), _card(4, 3), _card(5, 0)])
	assert_eq(game.play(0, _card(7, 3), 2).called, 2)
	assert_eq(game.playable(1), [_card(7, 1), _card(4, 2)] as Array[int], "the called suit, or another 7")
	game.play(1, _card(4, 2))
	assert_eq(game.called, HezMatch.NO_SUIT, "the call is answered")
	_config.call_lasts = true
	_put(game, _card(5, 0), [_card(7, 3), _card(4, 0)], [_card(4, 2), _card(4, 3)])
	game.play(0, _card(7, 3), 2)
	game.play(1, _card(4, 2))
	assert_false(game.can_play(0, _card(4, 0)), "with the long rule only a 7 ends the call")


func test_the_twos_pile_up() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(2, 0), _card(2, 3), _card(3)], [_card(2, 1), _card(5, 1), _card(7, 1)])
	assert_eq(game.play(0, _card(2, 0)).bites, 2)
	assert_eq(game.playable(1), [_card(2, 1)] as Array[int], "only a 2 answers a 2, not even a 7")
	game.play(1, _card(2, 1))
	assert_eq(game.play(0, _card(2, 3)).bites, 6)
	var taken: HezMatch.Draw = game.draw(1)
	assert_eq(taken.cards.size(), 6)
	assert_true(taken.bitten)
	assert_eq(game.turn, 0, "who draws because of a 2 loses the turn")
	assert_eq(game.pending, 0)


func test_one_ten_and_twelve_play_again() -> void:
	for face: int in [1, 10, 12]:
		var game: HezMatch = _match()
		_put(game, _card(5, 0), [_card(face, 0), _card(3), _card(4)], [_card(6)])
		assert_true(game.play(0, _card(face, 0)).again)
		assert_eq(game.turn, 0)


func test_nobody_ends_with_a_ten() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(10, 0)], [_card(6)])
	assert_false(game.can_play(0, _card(10, 0)))
	_put(game, _card(5, 0), [_card(1, 0)], [_card(6)])
	assert_true(game.play(0, _card(1, 0)).out, "but a 1 or a 12 may be the last")
	assert_eq(game.deal_winner, 0)


func test_a_last_two_must_bite_somebody() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(2, 0)], [_card(3, 1), _card(4, 1)])
	assert_false(game.play(0, _card(2, 0)).out)
	game.draw(1)
	assert_eq(game.deal_winner, 0, "somebody took: the deal is won")
	_put(game, _card(5, 0), [_card(2, 0)], [_card(2, 1), _card(4, 1)])
	game.deal_winner = HezMatch.NOBODY
	game.play(0, _card(2, 0))
	game.play(1, _card(2, 1))
	assert_eq(game.draw(0).cards.size(), 4, "it comes back: he takes and goes on")
	assert_eq(game.deal_winner, HezMatch.NOBODY)
	assert_eq(game.turn, 1)


func test_the_pile_becomes_the_new_deck() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [_card(4, 1)], [_card(6)])
	game.pile = [_card(3, 3), _card(4, 3), _card(5, 0)]
	game.deck.clear()
	var taken: HezMatch.Draw = game.draw(0)
	assert_eq(taken.turned_at, 0)
	assert_eq(taken.turned.size(), 2)
	assert_eq(game.pile, [_card(5, 0)] as Array[int])
	assert_eq(game.cards_left(), 1)


func test_the_cards_that_are_left_are_paid() -> void:
	var game: HezMatch = _match()
	_put(game, _card(5, 0), [], [_card(6), _card(12), _card(10, 1), _card(1)])
	assert_eq(game.finish_deal(), [0, 27] as Array[int])
	game.score = [98, 40]
	game.hands = [[_card(3)], []]
	game.finish_deal()
	assert_eq(game.winner, 1, "who comes to the points loses")


func test_whole_matches_keep_all_cards_and_end() -> void:
	for luck: int in 40:
		var game: HezMatch = _match(luck)
		var steps: int = 0
		while game.winner == HezMatch.NOBODY and steps < 6000:
			while game.deal_winner == HezMatch.NOBODY and steps < 6000:
				steps += 1
				var who: int = game.turn
				var card: int = game.choose(who)
				if card >= 0:
					game.play(who, card, game.choose_suit(who, card))
				elif game.drawn >= 0:
					game.pass_turn()
				else:
					game.draw(who)
				if game.hands[0].size() + game.hands[1].size() + game.pile.size() + game.cards_left() != 40:
					fail_test("a card got lost")
					return
			game.finish_deal()
			if game.winner == HezMatch.NOBODY:
				game.new_deal()
		assert_ne(game.winner, HezMatch.NOBODY)
		assert_lt(game.score[game.winner], 100)
