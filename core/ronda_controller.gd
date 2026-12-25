class_name RondaController
extends CardTable
## The fourth round: ronda. RondaMatch holds the rules. This node asks it what happens and shows it
## on the card table.

var game: RondaMatch

var _rules: RondaConfig
var _words: RondaWords
## Where each card lies on the table: a card, or -1.
var _slots: Array[int] = []
var _piles: Array[int] = [0, 0]


func _set_rules(rng: RandomNumberGenerator) -> void:
	_rules = config as RondaConfig
	_words = _hud.words as RondaWords
	game = RondaMatch.new(_rules, rng)


func _begin(points: int) -> void:
	game.start(points)
	_hud.show_score(game.score, [0, 0])


## Before the game: both already hold cards, a few lie on the table.
func _show_waiting() -> void:
	_empty_table()
	for card: int in RondaMatch.CARDS:
		_put(card, _deck_place(card))
	_held = [[2, 15, 28], [6, 19, 32]]
	for card: int in [37, 11, 4, 23]:
		_put(card, _table_place(_take_slot(card), card))


# --- The match ----------------------------------------------------------------------------

func _play_match() -> void:
	while game.winner == RondaMatch.NOBODY:
		await _show_new_deal()
		while not game.deal_is_over():
			if game.hands_are_empty():
				game.deal_hands()
				await _show_hands()
				await _show_calls(game.announce())
			var who: int = game.turn
			var card: int = -1
			if who == YOU:
				card = await _your_card()
			else:
				card = await _their_card()
			state = State.SHOWING
			await _show_play(game.play(who, card))
		await _show_count()
		if game.winner == RondaMatch.NOBODY:
			game.new_deal()
	_finish(game.winner == YOU)


func _your_card() -> int:
	_picked = clampi(_picked, 0, _held[YOU].size() - 1)
	state = State.YOURS
	_hud.say(_words.ronda_turn, true)
	_show_choice()
	var card: int = await card_chosen
	_hud.say("", true)
	_shine([])
	return card


func _their_card() -> int:
	state = State.THEIRS
	_hud.say(_words.ronda_waits, false)
	await _wait(lerpf(config.thinks_least, config.thinks_most, randf()))
	_hud.say("", false)
	return game.choose(RIVAL)


func _show_new_deal() -> void:
	_empty_table()
	_held = [[], []]
	_piles = [0, 0]
	_hud.show_score(game.score, _piles)
	_shine([])
	for card: int in RondaMatch.CARDS:
		_fly(card, _deck_place(card), config.take_seconds, 0.004 * card, 0.10)
	await _wait(config.take_seconds + 0.3)
	for card: int in game.table:
		_fly(card, _table_place(_take_slot(card), card), config.deal_seconds, 0.0, 0.10)
		await _wait(config.deal_gap * 2.0)
	await _wait(config.deal_seconds)


func _show_hands() -> void:
	_held = [[], []]
	for i: int in 3:
		for who: int in [1 - game.dealer, game.dealer]:
			var card: int = game.hands[who][i]
			_held[who].append(card)
			_flying[card] = true
			_fly(card, _hand_place(who, i, 3), config.deal_seconds, 0.0, 0.12)
			await _wait(config.deal_gap)
	await _wait(config.deal_seconds)
	_flying.clear()


func _show_calls(calls: Array[Vector3i]) -> void:
	for call: Vector3i in calls:
		var line: String = _words.ronda_tringla if call.y == RondaMatch.Call.TRINGLA else _words.ronda_call
		_hud.toast("%s  %s" % [_hud.name_of(call.x), line], call.z, call.x == YOU)
		_hud.show_score(game.score, _piles)
		_crowd.excite(0.6)
		await _wait(_rules.call_seconds)


func _show_play(done: RondaMatch.Play) -> void:
	var held: Array = _held[done.who]
	if done.who == RIVAL:
		_bring_near(done.card)
	held.erase(done.card)
	_flying[done.card] = true
	var all: Array[int] = [done.card]
	all.append_array(done.taken)
	all.append_array(done.stolen)
	var lands: Transform3D
	if not done.taken.is_empty():
		lands = _beside(_cards[done.taken[0]].transform, 0.045)
	elif not done.stolen.is_empty():
		lands = _table_place(2, done.card).translated(Vector3(0.0, 0.02, 0.0))
	else:
		lands = _table_place(_take_slot(done.card), done.card)
	if done.who == RIVAL:
		await _their_hand(done.card, lands.origin)
	_fly(done.card, lands, config.throw_seconds, 0.0, 0.07)
	await _wait(config.throw_seconds)
	_flying.erase(done.card)
	if done.takes():
		_shine(all)
		_tell(done)
		for i: int in done.stolen.size():
			_fly(done.stolen[i], _beside(lands, -0.05 * (i + 1)), config.throw_seconds, 0.0, 0.14)
		await _wait(_rules.shown_seconds + (_rules.call_seconds if done.points > 0 else 0.0))
		_shine([])
		for i: int in all.size():
			_free_slot(all[i])
			_fly(all[i], _pile_place(done.who, _piles[done.who] + i), config.take_seconds, 0.03 * i, 0.10)
		_piles[done.who] += all.size()
		_piles[1 - done.who] -= done.stolen.size()
		_hud.show_score(game.score, _piles)
		await _wait(config.take_seconds)
	await _wait(config.after_play)


func _tell(done: RondaMatch.Play) -> void:
	var line: String = ""
	if done.equals >= 2:
		line = [_words.ronda_hit, _words.ronda_five, _words.ronda_ten][mini(done.equals, 4) - 2]
	if done.missa:
		line = (line + "  " + _words.ronda_missa).strip_edges()
	if line == "":
		return
	_hud.toast(line, done.points, done.who == YOU)
	_hud.show_score(game.score, _piles)
	_crowd.excite(0.5 + 0.3 * done.points)


## The last one who took something gets the rest of the table, then everybody counts.
func _show_count() -> void:
	var rest: Array[int] = game.table.duplicate()
	var last: int = game.last_taker()
	var points: Array[int] = game.finish_deal()
	if last != RondaMatch.NOBODY:
		for i: int in rest.size():
			_fly(rest[i], _pile_place(last, _piles[last] + i), config.take_seconds, 0.05 * i, 0.10)
		_piles[last] += rest.size()
	await _wait(config.take_seconds + 0.4)
	_hud.show_score(game.score, _piles)
	_hud.show_count(_piles, points)
	await _wait(config.count_seconds)
	_hud.hide_count()


# --- Where the cards are ------------------------------------------------------------------

func _table_place(slot: int, card: int) -> Transform3D:
	var column: int = slot % 5
	var place: Vector3 = _rules.table_at + Vector3((column - 2) * _rules.table_gap.x, config.card_thick * 2.0, (0.5 - floorf(slot / 5.0)) * -_rules.table_gap.y)
	return _flat(place + Vector3(_untidy(card, 0.006), 0.0, _untidy(card + 7, 0.006)), _untidy(card + 3, 0.07), true).scaled_local(Vector3(_rules.table_scale, _rules.table_scale, 1.0))


func _pile_place(who: int, order: int) -> Transform3D:
	var place: Vector3 = _rules.pile_at if who == YOU else _rules.his_pile_at
	return _flat(place + Vector3(0.0, config.card_thick * (order + 1), 0.0), _untidy(order + 11, 0.16), false)


## On top of a card that lies there, a little aside.
static func _beside(other: Transform3D, aside: float) -> Transform3D:
	return other.translated(Vector3(aside, 0.006 + absf(aside) * 0.05, aside * 0.5))


func _empty_table() -> void:
	_slots.resize(10)
	_slots.fill(-1)


## The free place nearest to the middle.
func _take_slot(card: int) -> int:
	for slot: int in [2, 7, 1, 8, 3, 6, 0, 9, 4, 5]:
		if _slots[slot] < 0:
			_slots[slot] = card
			return slot
	return 2


func _free_slot(card: int) -> void:
	var slot: int = _slots.find(card)
	if slot >= 0:
		_slots[slot] = -1


# --- Choosing -----------------------------------------------------------------------------

## The chosen card, and what it would take, shine.
func _show_choice() -> void:
	var card: int = _held[YOU][_picked]
	var lit: Array[int] = [card]
	lit.append_array(game.takes(card))
	_shine(lit)


## The keys 1 to 3 play a card at once.
func _on_your_input(event: InputEvent) -> void:
	super(event)
	if event is InputEventKey and event.is_pressed() and not event.is_echo():
		var number: int = (event as InputEventKey).physical_keycode - KEY_1
		if number >= 0 and number < 3:
			_pick(number)
			choose(number)
