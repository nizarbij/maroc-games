class_name HezController
extends CardTable
## The eighth round: hez 2. HezMatch holds the rules. This node asks it what happens and shows it
## on the card table: the deck and the pile in the middle, the hands on both sides.

## What the player answers instead of a card: draw, or keep the new card.
const DRAW: int = -1

var game: HezMatch

var _rules: HezConfig
var _words: HezWords
var _own_hud: HezHud


func _set_rules(rng: RandomNumberGenerator) -> void:
	_rules = config as HezConfig
	_own_hud = _hud as HezHud
	_words = _hud.words as HezWords
	game = HezMatch.new(_rules, rng)
	_own_hud.draw_pressed.connect(take)


func _show_waiting() -> void:
	for card: int in RondaMatch.CARDS:
		_put(card, _deck_place(card))
	_held = [[1, 12, 16, 25, 38], [6, 19, 22, 30, 33]]
	for card: int in [13, 3, 23]:
		_put(card, _pile_place(card, card % 10))


func _begin(points: int) -> void:
	game.start(points)
	_show_score()


func _show_score() -> void:
	_hud.show_score(game.score, [_held[YOU].size(), _held[RIVAL].size()])


# --- The match ----------------------------------------------------------------------------

func _play_match() -> void:
	while game.winner == HezMatch.NOBODY:
		await _show_new_deal()
		while game.deal_winner == HezMatch.NOBODY:
			var who: int = game.turn
			var card: int = (await _your_card()) if who == YOU else (await _their_card())
			state = State.SHOWING
			if card >= 0:
				var suit: int = HezMatch.NO_SUIT
				if RondaMatch.face(card) == 7 and _held[who].size() > 1:
					suit = (await _your_suit(card)) if who == YOU else game.choose_suit(who, card)
				await _show_play(game.play(who, card, suit))
			elif game.drawn >= 0:
				game.pass_turn()
			else:
				await _show_draw(game.draw(who))
		await _show_count()
		if game.winner == HezMatch.NOBODY:
			game.new_deal()
	_finish(game.winner == YOU)


func _your_card() -> int:
	var cards: Array[int] = game.playable(YOU)
	if game.drawn >= 0:
		_picked = _held[YOU].find(game.drawn)
	elif cards.is_empty():
		_picked = -1
	elif _picked < 0 or _picked >= _held[YOU].size() or _held[YOU][_picked] not in cards:
		_picked = _held[YOU].find(cards[0])
	state = State.YOURS
	_hud.say(_what_to_do(cards), true)
	if game.drawn >= 0:
		_own_hud.offer_draw(_words.hez_keep)
	else:
		_own_hud.offer_draw(_words.hez_take % game.pending if game.pending > 0 else _words.hez_draw)
	_show_choice()
	var card: int = await card_chosen
	_hud.say("", true)
	_own_hud.offer_draw("")
	_shine([])
	return card


func _what_to_do(cards: Array[int]) -> String:
	if game.drawn >= 0:
		return _words.hez_new_card
	if game.pending > 0:
		return _words.hez_must % game.pending if cards.is_empty() else _words.hez_answer
	if not cards.is_empty():
		return _words.ronda_turn
	if game.hands[YOU].size() == 1 and RondaMatch.face(game.hands[YOU][0]) == 10:
		return _words.hez_sota
	return _words.hez_nothing


func _their_card() -> int:
	state = State.THEIRS
	_hud.say(_words.ronda_waits, false)
	await _wait(lerpf(config.thinks_least, config.thinks_most, randf()) * (0.5 if game.drawn >= 0 else 1.0))
	_hud.say("", false)
	return game.choose(RIVAL)


## Simo played a 7: which suit now?
func _your_suit(card: int) -> int:
	state = State.CALLING
	_own_hud.ask_suit(game.choose_suit(YOU, card))
	var suit: int = await _own_hud.suit_chosen
	state = State.SHOWING
	return suit


func _show_new_deal() -> void:
	_held = [[], []]
	_shine([])
	_own_hud.show_called(HezMatch.NO_SUIT)
	_show_score()
	# The cards that will be dealt first lie on top.
	var order: Array[int] = game.deck.duplicate()
	order.append_array(game.pile)
	for i: int in range(_rules.cards_each - 1, -1, -1):
		for who: int in [game.dealer, 1 - game.dealer]:
			order.append(game.hands[who][i])
	for i: int in order.size():
		_fly(order[i], _deck_place(i), config.take_seconds, 0.004 * i, 0.10)
	await _wait(config.take_seconds + 0.3)
	for i: int in _rules.cards_each:
		for who: int in [1 - game.dealer, game.dealer]:
			var card: int = game.hands[who][i]
			_held[who].append(card)
			_flying[card] = true
			_fly(card, _hand_place(who, i, _rules.cards_each), config.deal_seconds, 0.0, 0.12)
			await _wait(config.deal_gap)
	await _wait(config.deal_seconds)
	_flying.clear()
	_fly(game.top(), _pile_place(game.top(), 0), config.deal_seconds, 0.0, 0.10)
	_show_score()
	await _wait(config.deal_seconds + config.after_play)


func _show_play(done: HezMatch.Play) -> void:
	if done.who == RIVAL:
		_bring_near(done.card)
	_held[done.who].erase(done.card)
	_flying[done.card] = true
	var lands: Transform3D = _pile_place(done.card, game.pile.size() - 1)
	if done.who == RIVAL:
		await _their_hand(done.card, lands.origin)
	_fly(done.card, lands, config.throw_seconds, 0.0, 0.07)
	await _wait(config.throw_seconds)
	_flying.erase(done.card)
	_own_hud.show_called(game.called)
	_show_score()
	if done.out:
		return
	var line: String = ""
	if done.called != HezMatch.NO_SUIT:
		line = "%s: %s" % [_words.hez_called, _own_hud.suit_name(done.called)]
	elif done.bites > 0:
		line = _words.hez_bite % done.bites
	elif done.again:
		line = _words.hez_king if RondaMatch.face(done.card) == 12 else _words.hez_again
	if line != "":
		_hud.toast(line, 0, done.who == YOU)
		_crowd.excite(0.3 + 0.2 * done.bites)
		await _wait(_rules.event_seconds)
	await _wait(config.after_play)


func _show_draw(done: HezMatch.Draw) -> void:
	if done.bitten:
		_hud.toast("%s: %s" % [_hud.name_of(done.who), _words.hez_took % done.cards.size()], 0, done.who == RIVAL)
		_crowd.excite(0.8)
	for i: int in done.cards.size():
		if i == done.turned_at:
			await _show_shuffle(done.turned)
		var card: int = done.cards[i]
		_held[done.who].append(card)
		HezMatch.sort_hand(_held[done.who])
		_flying[card] = true
		_fly(card, _hand_place(done.who, _held[done.who].find(card), _held[done.who].size()), config.deal_seconds, 0.0, 0.12)
		_show_score()
		await _wait(_rules.draw_gap)
	await _wait(config.deal_seconds)
	_flying.clear()
	await _wait(config.after_play)


## The pile, without its top card, is the new deck.
func _show_shuffle(cards: Array[int]) -> void:
	_hud.toast(_words.hez_shuffle, 0, true)
	for i: int in cards.size():
		_fly(cards[i], _deck_place(i), _rules.shuffle_seconds, 0.008 * i, 0.12)
	_put(game.top(), _pile_place(game.top(), 0))
	await _wait(_rules.shuffle_seconds + 0.008 * cards.size())


## The cards that are left are shown and paid.
func _show_count() -> void:
	var left: Array[int] = []
	left.assign(_held[RIVAL])
	_own_hud.show_called(HezMatch.NO_SUIT)
	for i: int in left.size():
		_flying[left[i]] = true
		_fly(left[i], _shown_place(i, left.size()), config.take_seconds, 0.05 * i, 0.10)
	if not left.is_empty():
		await _wait(config.take_seconds + _rules.event_seconds * 1.6)
	var cards: Array[int] = [_held[YOU].size(), left.size()]
	var paid: Array[int] = game.finish_deal()
	_hud.show_score(game.score, cards)
	_own_hud.show_count(cards, paid)
	_crowd.excite(0.8)
	await _wait(config.count_seconds)
	_hud.hide_count()
	_flying.clear()


# --- Where the cards are ------------------------------------------------------------------

func _pile_place(card: int, order: int) -> Transform3D:
	var place: Vector3 = _rules.pile_at + Vector3(_untidy(card, 0.008), config.card_thick * (order + 1), _untidy(card + 7, 0.008))
	return _flat(place, _untidy(card + 3, _rules.pile_untidy), true).scaled_local(Vector3(_rules.pile_scale, _rules.pile_scale, 1.0))


## The last cards of the other player, face up in a row.
func _shown_place(i: int, count: int) -> Transform3D:
	var gap: float = minf(_rules.shown_gap, _rules.shown_width / maxf(1.0, count - 1.0))
	return _flat(_rules.shown_at + Vector3((i - (count - 1) * 0.5) * gap, config.card_thick * i, 0.0), 0.0, true)


# --- Choosing -----------------------------------------------------------------------------

## The chosen card shines, the others that fit a little.
func _show_choice() -> void:
	var lit: Array[int] = []
	if _picked >= 0:
		lit.append(_held[YOU][_picked])
	elif not game.deck.is_empty():
		lit.append(game.deck.back())
	_shine(lit, game.playable(YOU))


func _pick(place: int) -> void:
	if place >= 0 and place < _held[YOU].size() and game.can_play(YOU, _held[YOU][place]):
		super(place)


func choose(place: int) -> void:
	if place >= 0 and place < _held[YOU].size() and game.can_play(YOU, _held[YOU][place]):
		super(place)


## Draws a card, or keeps the new one. Always allowed, also with a card that fits: that is the bluff.
func take() -> void:
	if state == State.YOURS:
		state = State.SHOWING
		card_chosen.emit(DRAW)


## The arrows jump from one card that fits to the next.
func _step(way: int) -> void:
	var place: int = _picked + way
	while place >= 0 and place < _held[YOU].size():
		if game.can_play(YOU, _held[YOU][place]):
			_pick(place)
			return
		place += way


func _unhandled_input(event: InputEvent) -> void:
	if state == State.CALLING:
		_own_hud.on_suit_input(event)
	else:
		super(event)


func _on_your_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"special") or (event.is_action_pressed(&"shoot") and _picked < 0):
		take()
	elif event is InputEventMouseButton and event.is_pressed() and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT and _deck_is_under((event as InputEventMouseButton).position):
		take()
	else:
		super(event)


func _deck_is_under(at: Vector2) -> bool:
	return not game.deck.is_empty() and _is_under(game.deck.back(), at)
