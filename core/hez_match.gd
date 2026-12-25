class_name HezMatch
extends RefCounted
## The rules of the eighth round: "hez 2", the Moroccan game of getting rid of your cards, for two.
## Pure logic, without any scene. The cards are those of ronda: 0 to 39, ten for each suit.
##
## A card must have the face or the suit of the one on top of the pile. Who cannot play draws one,
## and who could play may draw too, to hide what he holds.
## 7 goes on everything and calls a suit, 2 makes the other draw, 1, 10 and 12 play again. What is
## left in the hand at the end is paid; the one who comes to the target loses.

## What one card did.
class Play:
	var who: int
	var card: int
	## The suit that a 7 calls, or -1.
	var called: int = -1
	## So many cards must be drawn by the next player.
	var bites: int = 0
	var again: bool = false
	## The hand is empty and the deal is over.
	var out: bool = false

## What somebody took from the deck.
class Draw:
	var who: int
	var cards: Array[int] = []
	## The pile was turned over to make a new deck before the card with this place in `cards`, or -1.
	var turned_at: int = -1
	## The cards that went back to the deck, then.
	var turned: Array[int] = []
	## Taken because of a 2.
	var bitten: bool = false
	## The turn goes on: the new card may be played.
	var fits: bool = false

const NOBODY: int = -1
const NO_SUIT: int = -1

var score: Array[int] = [0, 0]
var hands: Array[Array] = [[], []]
## The last one is on top.
var pile: Array[int] = []
var turn: int = 0
var dealer: int = 0
## The suit that must be followed because of a 7, or NO_SUIT.
var called: int = NO_SUIT
## Cards that wait for the next player because of the 2s.
var pending: int = 0
## The card that was just drawn and may be played at once, or -1.
var drawn: int = -1
var deal_winner: int = NOBODY
var target: int = 100
var winner: int = NOBODY

var _config: HezConfig
var _rng: RandomNumberGenerator
## The last one is on top.
var deck: Array[int] = []


func _init(config: HezConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng


func start(points: int) -> void:
	target = points
	score = [0, 0]
	winner = NOBODY
	dealer = _rng.randi_range(0, 1)
	new_deal()


## Shuffles, deals, and turns the first card up: always one without a power.
func new_deal() -> void:
	deck.clear()
	for card: int in RondaMatch.CARDS:
		deck.append(card)
	_shuffle()
	hands = [[], []]
	pile.clear()
	called = NO_SUIT
	pending = 0
	drawn = -1
	deal_winner = NOBODY
	for i: int in _config.cards_each:
		for who: int in [1 - dealer, dealer]:
			hands[who].append(deck.pop_back())
	for who: int in 2:
		sort_hand(hands[who])
	for i: int in range(deck.size() - 1, -1, -1):
		if RondaMatch.face(deck[i]) in [3, 4, 5, 6, 11]:
			pile.append(deck[i])
			deck.remove_at(i)
			break
	turn = 1 - dealer


func _shuffle() -> void:
	for i: int in range(deck.size() - 1, 0, -1):
		var j: int = _rng.randi_range(0, i)
		var kept: int = deck[i]
		deck[i] = deck[j]
		deck[j] = kept


## By suit, then by face: what can be played is found quickly.
static func sort_hand(hand: Array) -> void:
	hand.sort()


func cards_left() -> int:
	return deck.size()


func top() -> int:
	return pile.back()


## The suit to follow now.
func suit_now() -> int:
	return called if called != NO_SUIT else RondaMatch.suit(top())


func can_play(who: int, card: int) -> bool:
	var face: int = RondaMatch.face(card)
	if who != turn or deal_winner != NOBODY or card not in hands[who]:
		return false
	if drawn >= 0 and card != drawn:
		return false
	if pending > 0:
		return face == 2
	if face == 10 and hands[who].size() == 1:
		return false
	if face == 7:
		return true
	if called != NO_SUIT:
		return RondaMatch.suit(card) == called
	return RondaMatch.suit(card) == RondaMatch.suit(top()) or RondaMatch.rank(card) == RondaMatch.rank(top())


func playable(who: int) -> Array[int]:
	var found: Array[int] = []
	for card: int in hands[who]:
		if can_play(who, card):
			found.append(card)
	return found


## `suit` is what a 7 calls.
func play(who: int, card: int, suit: int = NO_SUIT) -> Play:
	var done: Play = Play.new()
	done.who = who
	done.card = card
	hands[who].erase(card)
	pile.append(card)
	drawn = -1
	match RondaMatch.face(card):
		7:
			called = suit if suit != NO_SUIT else RondaMatch.suit(card)
			done.called = called
		2:
			pending += _config.bite
			done.bites = pending
		1, 10, 12:
			done.again = true
	if RondaMatch.face(card) != 7 and not _config.call_lasts:
		called = NO_SUIT
	if hands[who].is_empty() and not (pending > 0 and _config.last_two_bites):
		deal_winner = who
		done.out = true
	if not done.again:
		turn = 1 - who
	return done


## One card, or all that the 2s have brought together: at any time, also with a card that fits. Then see `fits`: without it the turn is over.
func draw(who: int) -> Draw:
	var done: Draw = Draw.new()
	done.who = who
	done.bitten = pending > 0
	for i: int in maxi(1, pending):
		if deck.is_empty() and pile.size() > 1:
			done.turned_at = i
			deck.assign(pile.slice(0, -1))
			done.turned = deck.duplicate()
			pile.assign([pile.back()])
			_shuffle()
		if deck.is_empty():
			break
		var card: int = deck.pop_back()
		done.cards.append(card)
		hands[who].append(card)
	pending = 0
	if done.bitten:
		# Somebody has taken: now a last 2 counts.
		if hands[1 - who].is_empty():
			deal_winner = 1 - who
	elif not done.cards.is_empty():
		drawn = done.cards[0]
		done.fits = can_play(who, drawn)
	sort_hand(hands[who])
	if not done.fits:
		pass_turn()
	return done


## The new card stays in the hand.
func pass_turn() -> void:
	drawn = -1
	turn = 1 - turn


func cost(hand: Array) -> int:
	var sum: int = 0
	for card: int in hand:
		sum += _config.court_cost if RondaMatch.face(card) >= 10 else RondaMatch.face(card)
	return sum


## Everybody pays what is left in the hand. Returns the points of each.
func finish_deal() -> Array[int]:
	var paid: Array[int] = [cost(hands[0]), cost(hands[1])]
	for who: int in 2:
		score[who] += paid[who]
	if maxi(score[0], score[1]) >= target:
		winner = 0 if score[0] < score[1] else 1
	dealer = 1 - dealer
	return paid


# --- The other player ---------------------------------------------------------------------

## The card to play, or -1 to draw or to keep the new card.
func choose(who: int) -> int:
	var cards: Array[int] = playable(who)
	if cards.is_empty() or _bluffs(who):
		return -1
	if _rng.randf() < _config.mistakes:
		return cards[_rng.randi_range(0, cards.size() - 1)]
	var best: int = cards[0]
	var most: float = -INF
	for card: int in cards:
		var value: float = _value(who, card) + _rng.randf() * 0.1
		if value > most:
			most = value
			best = card
	return best


## Now and then the other player draws although a card fits. Never to swallow a 2, never near the end.
func _bluffs(who: int) -> bool:
	if drawn >= 0 or pending > 0 or mini(hands[0].size(), hands[1].size()) <= _config.few_cards:
		return false
	return _rng.randf() < _config.bluffs


## The suit he holds most of.
func choose_suit(who: int, without: int) -> int:
	var counts: Array[int] = [0, 0, 0, 0]
	for card: int in hands[who]:
		if card != without and RondaMatch.face(card) != 7:
			counts[RondaMatch.suit(card)] += 1
	if counts.max() == 0:
		return RondaMatch.suit(without)
	return counts.find(counts.max())


func _value(who: int, card: int) -> float:
	var face: int = RondaMatch.face(card)
	var hand: Array = hands[who]
	var value: float = cost([card]) * _config.values_cost
	var follows: int = 0
	for other: int in hand:
		if other != card:
			follows += int(RondaMatch.suit(other) == RondaMatch.suit(card) or RondaMatch.rank(other) == RondaMatch.rank(card))
	value += follows * _config.values_follow
	if face in [1, 10, 12]:
		value += _config.values_again if follows > 0 or hand.size() == 1 else 0.0
	elif face == 7 and hand.size() > 1:
		value -= _config.keeps_seven
	elif face == 2:
		value += _config.values_bite if hands[1 - who].size() <= _config.few_cards else -_config.keeps_two
	if hand.size() == 2:
		for other: int in hand:
			if other != card and RondaMatch.face(other) == 10:
				value -= _config.fears_sota
	return value
