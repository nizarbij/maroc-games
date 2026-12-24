class_name SlapMatch
extends RefCounted
## The rules of Ta9 Rba9, without any picture. Everybody owns the same number of stickers. For
## each pile everybody lays down as many as the others, one on top of the other, face down. The
## players strike the pile in turn with the hand: whatever turns over belongs to the striker.
## When the pile is gone a new one is laid, until somebody has nothing left or they stop. The
## most stickers win. Force alone is not enough: a pile with a raised edge wants the flat hand
## just beside that edge, sweeping under it; a flat one wants the hollow hand straight on top.

enum Gesture { FLAT, HOLLOW }

const PLAYERS: int = 3
const PICTURES: int = 12


class Sticker:
	extends RefCounted
	var picture: int
	## Only its looks: 0 plain, 1 silver, 2 gold.
	var kind: int
	## Who laid it on the pile. It goes back there when the players stop.
	var from: int
	var place: Vector2
	var turn: float


## A slap as somebody makes it. `effect` is the sweep of the hand over the ground, at most 1 long.
class Blow:
	extends RefCounted
	var at: Vector2
	var gesture: Gesture
	var force: float
	var effect: Vector2


## What one slap did to one sticker.
class Effect:
	extends RefCounted
	var sticker: Sticker
	## 0 stays, 1 shows its picture and is won, 2 goes round completely and hides again.
	var turns: int
	## 0 to 1: how much of the slap it felt.
	var felt: float


var config: SlapConfig
## The stickers of each player, the last one on top.
var hands: Array[Array] = [[], [], []]
## The stickers in play, the first one on top.
var pile: Array[Sticker] = []
var pile_place: Vector2 = Vector2.ZERO
## Which way the raised edge of the pile looks, and how much it is raised (0 to 1).
var bow_way: float = 0.0
var bow: float = 0.0
## The players in the order in which they strike.
var order: Array[int] = [0, 1, 2]
var turn: int = 0
var slaps: int = 0
var piles_laid: int = 0
## Slaps in a row that won something.
var streak: Array[int] = [0, 0, 0]

var _rng: RandomNumberGenerator


func _init(with: SlapConfig, rng: RandomNumberGenerator) -> void:
	config = with
	_rng = rng


# --- The stickers -------------------------------------------------------------------------

## A new game: the same number for everybody, and a draw for who begins.
func deal() -> void:
	pile.clear()
	turn = 0
	slaps = 0
	piles_laid = 0
	streak = [0, 0, 0]
	for who: int in PLAYERS:
		hands[who] = []
		for i: int in config.cards:
			var one: Sticker = Sticker.new()
			one.from = who
			one.picture = _rng.randi_range(0, PICTURES - 1)
			one.kind = _some_kind()
			hands[who].append(one)
	order = [0, 1, 2]
	for i: int in range(PLAYERS - 1, 0, -1):
		var k: int = _rng.randi_range(0, i)
		var who: int = order[i]
		order[i] = order[k]
		order[k] = who


func _some_kind() -> int:
	var at: float = _rng.randf()
	for kind: int in config.kinds.size():
		at -= config.kinds[kind]
		if at < 0.0:
			return kind
	return 0


func count(who: int) -> int:
	return hands[who].size()


## Nobody can be asked for more than the poorest owns.
func most_stake() -> int:
	return mini(config.most_stake, mini(count(0), mini(count(1), count(2))))


## Everybody lays down the same number.
func lay(each: int) -> void:
	each = clampi(each, 1, most_stake())
	for i: int in each:
		for who: int in PLAYERS:
			var one: Sticker = hands[who].pop_back()
			one.from = who
			pile.append(one)
	for i: int in range(pile.size() - 1, 0, -1):
		var k: int = _rng.randi_range(0, i)
		var one: Sticker = pile[i]
		pile[i] = pile[k]
		pile[k] = one
	pile_place = Vector2.ZERO
	piles_laid += 1
	_settle()


## The players stop: what still lies in the pile goes back to those who laid it.
func give_back() -> void:
	for one: Sticker in pile:
		hands[one.from].append(one)
	pile.clear()


## How the pile comes to rest: untidy, half of the time with an edge in the air.
func _settle() -> void:
	var turned: float = _rng.randf_range(-config.untidy, config.untidy)
	for one: Sticker in pile:
		one.place = pile_place + Vector2(_rng.randf_range(-1.0, 1.0), _rng.randf_range(-1.0, 1.0)) * config.untidy_place
		one.turn = turned + _rng.randf_range(-config.untidy, config.untidy) * 0.6
	if not pile.is_empty():
		pile[0].turn = turned
	bow_way = turned + _rng.randi_range(0, 3) * PI * 0.5
	bow = _rng.randf_range(0.65, 1.0) if _rng.randf() < 0.5 else _rng.randf_range(0.0, 0.12)


func is_over() -> bool:
	return pile.is_empty() and most_stake() == 0


## Everybody with the most stickers: one player, or several who are equal.
func best_players() -> Array[int]:
	var most: int = maxi(count(0), maxi(count(1), count(2)))
	var best: Array[int] = []
	for who: int in PLAYERS:
		if count(who) == most:
			best.append(who)
	return best


# --- The slap -----------------------------------------------------------------------------

func who_plays() -> int:
	return order[turn]


func bow_dir() -> Vector2:
	return Vector2.from_angle(bow_way)


## The gesture that suits how the pile lies.
func best_gesture() -> Gesture:
	return Gesture.FLAT if bow > 0.4 else Gesture.HOLLOW


## Where the palm must land for a gesture.
func best_spot(gesture: Gesture) -> Vector2:
	if gesture == Gesture.HOLLOW:
		return pile_place
	return pile_place + bow_dir() * (config.card_size * 0.5 + config.beside)


## A thick pile wants more force.
func best_force() -> float:
	return lerpf(config.force_one, config.force_thick, clampf((pile.size() - 1.0) / (PLAYERS * config.most_stake - 1.0), 0.0, 1.0))


## 0 to 1: how well the palm lands there with this gesture.
func fit(at: Vector2, gesture: Gesture) -> float:
	var suits: float = bow if gesture == Gesture.FLAT else 1.0 - bow
	var well: float = exp(-at.distance_squared_to(best_spot(gesture)) / (config.spread * config.spread)) * lerpf(config.wrong_gesture, 1.0, suits)
	var on_top: float = exp(-at.distance_squared_to(pile_place) / (config.on_top_spread * config.on_top_spread)) * config.on_top
	return maxf(well, on_top)


## The sweep that suits how the pile lies.
func best_effect() -> Vector2:
	return -bow_dir() if bow > 0.4 else Vector2.ZERO


## 0 to 1: place, gesture and sweep together. The force is still missing.
func technique(at: Vector2, gesture: Gesture, effect: Vector2) -> float:
	var off: float = effect.distance_to(best_effect()) / config.effect_width
	return fit(at, gesture) * lerpf(config.no_effect, 1.0, exp(-off * off))


## 0 to 1: everything together.
func quality(at: Vector2, gesture: Gesture, force: float, effect: Vector2) -> float:
	var off: float = (force - best_force()) / config.force_width
	return technique(at, gesture, effect) * exp(-off * off)


## The forces that turn something over, from here with this gesture and sweep: from x to y. Zero
## when none does.
func good_force(at: Vector2, gesture: Gesture, effect: Vector2) -> Vector2:
	var fits: float = technique(at, gesture, effect)
	if pile.is_empty() or fits <= config.turns_from:
		return Vector2.ZERO
	var half: float = sqrt(log(fits / config.turns_from)) * config.force_width
	return Vector2(maxf(0.0, best_force() - half), minf(1.0, best_force() + half))


## How many stickers a slap of this quality turns over. A better one turns more.
func turned_by(good: float) -> int:
	if good < config.turns_from:
		return 0
	var better: float = (good - config.turns_from) / (1.0 - config.turns_from)
	return mini(pile.size(), 1 + floori(better * config.turns_share * (pile.size() - 1)))


## The hand comes down. Gives what happened to every sticker of the pile, from the top.
func slap(blow: Blow) -> Array[Effect]:
	var who: int = who_plays()
	var at: Vector2 = blow.at
	var force: float = blow.force
	var fits: float = technique(at, blow.gesture, blow.effect)
	var good: float = quality(at, blow.gesture, force, blow.effect)
	var turned: int = turned_by(good)
	var too_much: bool = turned == 0 and fits > config.turns_from and force > best_force()
	var done: Array[Effect] = []
	for i: int in pile.size():
		var effect: Effect = Effect.new()
		effect.sticker = pile[i]
		effect.felt = maxf(good, fits * force * 0.6) * (1.0 - 0.5 * i / pile.size())
		effect.turns = 1 if i < turned else (2 if too_much and i < 3 else 0)
		done.append(effect)
	for i: int in turned:
		var one: Sticker = pile.pop_front()
		hands[who].append(one)
	if at.distance_to(pile_place) < config.feels_within:
		var away: Vector2 = pile_place - at
		if away.length() < 0.01:
			away = Vector2.from_angle(_rng.randf() * TAU)
		pile_place = (pile_place + away.normalized() * config.slides * force).clamp(-config.area, config.area)
		_settle()
	slaps += 1
	streak[who] = streak[who] + 1 if turned > 0 else 0
	turn = (turn + 1) % PLAYERS
	return done


# --- The others ---------------------------------------------------------------------------

static func blow(at: Vector2, gesture: Gesture, force: float, effect: Vector2) -> Blow:
	var made: Blow = Blow.new()
	made.at = at
	made.gesture = gesture
	made.force = force
	made.effect = effect.limit_length(1.0)
	return made


## What another player tries.
func choose(who: int) -> Blow:
	var skill: int = clampi(who - 1, 0, 1)
	var gesture: Gesture = best_gesture()
	if _rng.randf() < config.wrong_choice[skill]:
		gesture = Gesture.HOLLOW if gesture == Gesture.FLAT else Gesture.FLAT
	var miss: Vector2 = Vector2(_rng.randfn(), _rng.randfn()) * config.aim_error[skill]
	var spot: Vector2 = best_spot(gesture) + miss.limit_length(config.misses_most)
	var effect: Vector2 = best_effect() + Vector2(_rng.randfn(), _rng.randfn()) * config.effect_error[skill]
	return blow(spot, gesture, clampf(best_force() + _rng.randfn() * config.force_error[skill], 0.15, 1.0), effect)
