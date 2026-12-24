class_name RondaMatch
extends RefCounted
## The rules of the fourth round: ronda, the Moroccan card game, for two. Pure logic, without any
## scene. 40 Spanish cards: a card is a number from 0 to 39, ten for each of the four suits, with
## the faces 1 to 7, 10, 11 and 12. Player 0 is Simo.
##
## Three cards each, four on the table. A card takes the one of the same face, and the run above
## it. Else it stays on the table. The cards are dealt six times, then the taken ones are counted.

enum Call { RONDA, TRINGLA, HIT, MISSA }

## What one card did.
class Play:
	var who: int
	var card: int
	## From the table, without the card that was played.
	var taken: Array[int] = []
	## Taken back from the other player: the third or fourth equal card in a row.
	var stolen: Array[int] = []
	## 0, or 2, 3, 4: so many equal cards one after the other.
	var equals: int = 0
	var points: int = 0
	## Points of the last hit that the other player loses again.
	var cancelled: int = 0
	var missa: bool = false

	func takes() -> bool:
		return not taken.is_empty() or not stolen.is_empty()

const FACES: Array[int] = [1, 2, 3, 4, 5, 6, 7, 10, 11, 12]
const CARDS: int = 40
const NOBODY: int = -1

var score: Array[int] = [0, 0]
var hands: Array[Array] = [[], []]
var table: Array[int] = []
## The cards everybody has taken in this deal.
var won: Array[Array] = [[], []]
var dealer: int = 0
var turn: int = 0
var target: int = 21
var winner: int = NOBODY
## Cards both players have seen in this deal: they are not in a hand any more.
var seen: Array[int] = []

var _config: RondaConfig
var _rng: RandomNumberGenerator
var _deck: Array[int] = []
var _last_taker: int = NOBODY
## The face that was just played, how many times in a row, and the cards it moved.
var _hot_rank: int = -1
var _hot_count: int = 0
var _hot_cards: Array[int] = []
var _hot_points: int = 0


func _init(config: RondaConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng


static func rank(card: int) -> int:
	return card % 10


static func suit(card: int) -> int:
	return floori(card / 10.0)


static func face(card: int) -> int:
	return FACES[rank(card)]


func start(points: int) -> void:
	target = points
	score = [0, 0]
	winner = NOBODY
	dealer = _rng.randi_range(0, 1)
	new_deal()


## Shuffles, and lays four cards that are neither equal nor neighbours.
func new_deal() -> void:
	_deck.clear()
	for card: int in CARDS:
		_deck.append(card)
	for i: int in range(CARDS - 1, 0, -1):
		var j: int = _rng.randi_range(0, i)
		var kept: int = _deck[i]
		_deck[i] = _deck[j]
		_deck[j] = kept
	table.clear()
	won = [[], []]
	hands = [[], []]
	seen.clear()
	_last_taker = NOBODY
	_forget_hit()
	while table.size() < 4:
		var card: int = _deck.pop_back()
		if table.any(func(other: int) -> bool: return absi(rank(other) - rank(card)) <= 1):
			_deck.insert(_rng.randi_range(0, _deck.size()), card)
		else:
			table.append(card)
			seen.append(card)
	turn = 1 - dealer


func cards_left() -> int:
	return _deck.size()


func hands_are_empty() -> bool:
	return hands[0].is_empty() and hands[1].is_empty()


func deal_is_over() -> bool:
	return hands_are_empty() and _deck.is_empty()


## Three cards for each. Then see `announce`.
func deal_hands() -> void:
	for i: int in 3:
		for who: int in [1 - dealer, dealer]:
			hands[who].append(_deck.pop_back())
	for who: int in 2:
		hands[who].sort_custom(func(a: int, b: int) -> bool: return rank(a) < rank(b))
	turn = 1 - dealer


## Two equal cards in a hand are a ronda, three a tringla. The stronger one takes the points of
## the other. Returns what is called: [who, Call, points].
func announce() -> Array[Vector3i]:
	var calls: Array[Vector3i] = []
	var strength: Array[int] = [_strength(0), _strength(1)]
	var pot: int = 0
	for who: int in 2:
		if strength[who] >= 0:
			pot += _config.tringla_points if strength[who] >= 100 else _config.ronda_points
	for who: int in 2:
		if strength[who] < 0:
			continue
		var points: int = 0
		if strength[who] > strength[1 - who]:
			points = pot
		elif strength[who] == strength[1 - who]:
			points = floori(pot / 2.0)
		score[who] += points
		calls.append(Vector3i(who, Call.TRINGLA if strength[who] >= 100 else Call.RONDA, points))
	return calls


## -1 without a pair, the rank of a pair, 100 more for three equal cards.
func _strength(who: int) -> int:
	var best: int = -1
	var counts: Dictionary[int, int] = {}
	for card: int in hands[who]:
		counts[rank(card)] = counts.get(rank(card), 0) + 1
		if counts[rank(card)] == 2:
			best = maxi(best, rank(card))
		elif counts[rank(card)] == 3:
			best = 100 + rank(card)
	return best


## What `card` would take from the table: its equal, then the run above it.
func takes(card: int) -> Array[int]:
	var found: Array[int] = []
	var wanted: int = rank(card)
	while true:
		var next: int = -1
		for other: int in table:
			if rank(other) == wanted:
				next = other
		if next < 0:
			return found
		found.append(next)
		wanted += 1
	return found


func play(who: int, card: int) -> Play:
	var done: Play = Play.new()
	done.who = who
	done.card = card
	hands[who].erase(card)
	seen.append(card)
	turn = 1 - who
	var last_card: bool = deal_is_over()
	var again: bool = rank(card) == _hot_rank
	done.taken = takes(card)
	if again and done.taken.is_empty():
		# The pair of the last hit is still warm: the third card takes it back.
		done.stolen = _hot_cards.duplicate()
		for other: int in done.stolen:
			won[1 - who].erase(other)
	if again:
		_hot_count += 1
		done.equals = _hot_count
		done.points = _config.hit_points[_hot_count - 2]
		done.cancelled = _hot_points
		score[1 - who] -= _hot_points
		_hot_points = done.points
		_hot_cards = [card]
		if done.stolen.is_empty():
			_hot_cards.append(done.taken[0])
		else:
			_hot_cards.append_array(done.stolen)
	elif done.taken.is_empty():
		_hot_rank = rank(card)
		_hot_count = 1
		_hot_points = 0
		_hot_cards = [card]
	else:
		_forget_hit()
	if done.takes():
		_last_taker = who
		for other: int in done.taken:
			table.erase(other)
		won[who].append_array(done.taken)
		won[who].append_array(done.stolen)
		won[who].append(card)
		if table.is_empty() and not done.taken.is_empty() and not last_card:
			done.missa = true
			done.points += _config.missa_points
	else:
		table.append(card)
	score[who] += done.points
	return done


func _forget_hit() -> void:
	_hot_rank = -1
	_hot_count = 0
	_hot_points = 0
	_hot_cards = []


## Who gets what is left on the table: the last one who took something.
func last_taker() -> int:
	return _last_taker


## Counts the cards. Returns the points of each for the cards after the twentieth.
func finish_deal() -> Array[int]:
	if _last_taker != NOBODY:
		won[_last_taker].append_array(table)
		table.clear()
	var points: Array[int] = [0, 0]
	for who: int in 2:
		points[who] = maxi(0, won[who].size() - _config.half_of_cards)
		score[who] += points[who]
	dealer = 1 - dealer
	if maxi(score[0], score[1]) >= target and score[0] != score[1]:
		winner = 0 if score[0] > score[1] else 1
	return points


# --- The other player ---------------------------------------------------------------------

## The best card of a hand, by what it takes and what it leaves behind.
func choose(who: int) -> int:
	var hand: Array = hands[who]
	if _rng.randf() < _config.mistakes:
		return hand[_rng.randi_range(0, hand.size() - 1)]
	var best: int = hand[0]
	var most: float = -INF
	for card: int in hand:
		var value: float = _value(who, card) + _rng.randf() * 0.1
		if value > most:
			most = value
			best = card
	return best


func _value(who: int, card: int) -> float:
	var taken: Array[int] = takes(card)
	var value: float = 0.0
	var again: bool = rank(card) == _hot_rank
	if again:
		value += _config.hit_points[_hot_count - 1] * _config.values_hit + (0.0 if not taken.is_empty() else 3.0)
	if not taken.is_empty():
		value += taken.size() + 1.0
		if taken.size() == table.size():
			value += _config.values_missa
		return value
	if again:
		return value
	# Laid on the table: the others may hit it, or take a longer run with it.
	var out: int = 0
	for other: int in seen:
		out += int(rank(other) == rank(card))
	var mine: int = 0
	for other: int in hands[who]:
		mine += int(rank(other) == rank(card))
	var hidden: int = maxi(0, 4 - out - mine)
	value -= hidden * _config.fears_hit / 3.0
	if mine >= 2 and hidden > 0:
		# Bait: the hit can be answered with the other card of the pair.
		value += 1.0
	if table.any(func(other: int) -> bool: return absi(rank(other) - rank(card)) == 1):
		value -= _config.fears_run
	if table.is_empty():
		value -= _config.fears_missa * minf(1.0, hidden)
	return value
