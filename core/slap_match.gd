class_name SlapMatch
extends RefCounted
## The rules of Ta9 Rba9, without any picture. Stickers lie face down; the players strike them in
## turn with the hand. One that falls on the other side is won. Force alone is not enough: a
## sticker with a raised edge wants the flat hand just beside that edge, a flat one wants the
## hollow hand right on top, and too much force turns it round completely.

enum Gesture { FLAT, HOLLOW }

const NOBODY: int = -1
const PLAYERS: int = 3
const PICTURES: int = 12


class Sticker:
	extends RefCounted
	var picture: int
	## 0 plain, 1 silver, 2 gold.
	var kind: int
	## Who staked it.
	var from: int
	var place: Vector2
	var turn: float
	## Which way its raised edge looks, as an angle on the ground, and how much it is raised (0 to 1).
	var bow_way: float
	var bow: float
	## Who has won it.
	var won_by: int = NOBODY

	func bow_dir() -> Vector2:
		return Vector2.from_angle(bow_way)


## What one slap did to one sticker.
class Effect:
	extends RefCounted
	var sticker: Sticker
	## In half turns, as the force gave it.
	var spin: float
	## Whole half turns: 0 stays, 1 shows its picture, 2 goes round and hides again.
	var turns: int
	var from_place: Vector2


var config: SlapConfig
var stickers: Array[Sticker] = []
## The players in the order in which they strike.
var order: Array[int] = []
var turn: int = 0
var slaps: int = 0
## Slaps in a row that won something.
var streak: Array[int] = [0, 0, 0]

var _rng: RandomNumberGenerator


func _init(with: SlapConfig, rng: RandomNumberGenerator) -> void:
	config = with
	_rng = rng


# --- Before the game ----------------------------------------------------------------------

## The stickers a player has in the pocket: some of each kind.
func new_album(who: int) -> Array[Sticker]:
	var album: Array[Sticker] = []
	var pictures: Array = range(PICTURES)
	for i: int in config.album:
		var one: Sticker = Sticker.new()
		one.from = who
		one.picture = pictures.pop_at(_rng.randi_range(0, pictures.size() - 1))
		# Everybody owns at least one of each.
		one.kind = i if i < 3 else _some_kind()
		album.append(one)
	album.sort_custom(func(a: Sticker, b: Sticker) -> bool: return a.kind < b.kind)
	return album


func _some_kind() -> int:
	var at: float = _rng.randf()
	for kind: int in config.kinds.size():
		at -= config.kinds[kind]
		if at < 0.0:
			return kind
	return 0


## What another player puts on the ground.
func some_stake(album: Array[Sticker]) -> Array[Sticker]:
	var rest: Array[Sticker] = album.duplicate()
	var staked: Array[Sticker] = []
	while staked.size() < config.stake:
		staked.append(rest.pop_at(_rng.randi_range(0, rest.size() - 1)))
	return staked


## Mixes all the stakes on the ground and draws who begins.
func start(staked: Array[Sticker]) -> void:
	stickers = staked.duplicate()
	turn = 0
	slaps = 0
	streak = [0, 0, 0]
	for i: int in range(stickers.size() - 1, 0, -1):
		var k: int = _rng.randi_range(0, i)
		var one: Sticker = stickers[i]
		stickers[i] = stickers[k]
		stickers[k] = one
	var columns: int = ceili(sqrt(stickers.size() * config.area.x / config.area.y))
	var rows: int = ceili(float(stickers.size()) / columns)
	var gap: Vector2 = Vector2(config.area.x * 2.0 / maxi(1, columns - 1), config.area.y * 2.0 / maxi(1, rows - 1))
	for i: int in stickers.size():
		var one: Sticker = stickers[i]
		one.won_by = NOBODY
		one.place = Vector2(-config.area.x + gap.x * (i % columns), -config.area.y + gap.y * floorf(float(i) / columns))
		one.place += Vector2(_rng.randf_range(-1.0, 1.0), _rng.randf_range(-1.0, 1.0)) * 0.012
		_lie(one)
	order = [0, 1, 2]
	for i: int in range(2, 0, -1):
		var k: int = _rng.randi_range(0, i)
		var who: int = order[i]
		order[i] = order[k]
		order[k] = who


## How a sticker comes to rest: half of them flat, half with an edge in the air.
func _lie(one: Sticker) -> void:
	one.turn = _rng.randf_range(-0.6, 0.6)
	# One of its four edges.
	one.bow_way = one.turn + _rng.randi_range(0, 3) * PI * 0.5
	one.bow = _rng.randf_range(0.65, 1.0) if _rng.randf() < 0.5 else _rng.randf_range(0.0, 0.12)


# --- The slap -----------------------------------------------------------------------------

func who_plays() -> int:
	return order[turn]


func lying() -> Array[Sticker]:
	return stickers.filter(func(one: Sticker) -> bool: return one.won_by == NOBODY)


func is_over() -> bool:
	return lying().is_empty()


## The gesture that suits how a sticker lies.
static func best_gesture(one: Sticker) -> Gesture:
	return Gesture.FLAT if one.bow > 0.4 else Gesture.HOLLOW


## Where the palm must land for a gesture.
func best_spot(one: Sticker, gesture: Gesture) -> Vector2:
	if gesture == Gesture.HOLLOW:
		return one.place
	return one.place + one.bow_dir() * (config.card_size * 0.5 + config.beside)


## 0 to 1: how well the palm at a point would lift this sticker.
func fit(one: Sticker, at: Vector2, gesture: Gesture) -> float:
	var suits: float = one.bow if gesture == Gesture.FLAT else 1.0 - one.bow
	return exp(-at.distance_squared_to(best_spot(one, gesture)) / (config.spread * config.spread)) * lerpf(config.wrong_gesture, 1.0, suits)


func spin(one: Sticker, at: Vector2, gesture: Gesture, force: float) -> float:
	return config.strength * force * fit(one, at, gesture) / config.weight[one.kind]


## The forces that turn a sticker exactly once, from here with this gesture: from x to y. Empty
## when y <= x.
func good_force(one: Sticker, at: Vector2, gesture: Gesture) -> Vector2:
	var full: float = spin(one, at, gesture, 1.0)
	if full < config.turns_from:
		return Vector2.ZERO
	return Vector2(config.turns_from / full, minf(1.0, config.turns_too_far / full))


## The sticker this hand would move most, or null.
func aimed_at(at: Vector2, gesture: Gesture) -> Sticker:
	var best: Sticker = null
	var most: float = 0.12
	for one: Sticker in lying():
		var fits: float = fit(one, at, gesture)
		if fits > most:
			most = fits
			best = one
	return best


## The hand comes down. Gives what happened to every sticker that felt it, the aimed one first.
func slap(at: Vector2, gesture: Gesture, force: float) -> Array[Effect]:
	var who: int = who_plays()
	var done: Array[Effect] = []
	for one: Sticker in lying():
		if one.place.distance_to(at) > config.feels_within:
			continue
		var effect: Effect = Effect.new()
		effect.sticker = one
		effect.from_place = one.place
		effect.spin = spin(one, at, gesture, force)
		effect.turns = 0 if effect.spin < config.turns_from else (1 if effect.spin < config.turns_too_far else 2)
		done.append(effect)
	done.sort_custom(func(a: Effect, b: Effect) -> bool: return a.spin > b.spin)
	var won: int = 0
	for effect: Effect in done:
		if effect.turns == 1 and (won == 0 or config.all_turned_count):
			effect.sticker.won_by = who
			won += 1
	for effect: Effect in done:
		if effect.sticker.won_by == NOBODY:
			_push(effect.sticker, at, force)
	slaps += 1
	streak[who] = streak[who] + 1 if won > 0 else 0
	turn = (turn + 1) % PLAYERS
	return done


## The wind of the hand moves what it did not win.
func _push(one: Sticker, at: Vector2, force: float) -> void:
	var away: Vector2 = one.place - at
	if away.length() < 0.01:
		away = Vector2.from_angle(_rng.randf() * TAU)
	var near: float = 1.0 - minf(1.0, away.length() / config.feels_within)
	var to: Vector2 = one.place + away.normalized() * config.slides * force * near
	to = to.clamp(-config.area - Vector2.ONE * 0.02, config.area + Vector2.ONE * 0.02)
	var free: bool = true
	for other: Sticker in lying():
		if other != one and other.place.distance_to(to) < config.apart * 0.85:
			free = false
	if free:
		one.place = to
	if near * force > 0.25:
		_lie(one)


## The worth of what a player has won.
func points(who: int) -> int:
	var sum: int = 0
	for one: Sticker in stickers:
		if one.won_by == who:
			sum += config.worth[one.kind]
	return sum


func won_cards(who: int) -> int:
	return stickers.filter(func(one: Sticker) -> bool: return one.won_by == who).size()


## Everybody with the most points: one player, or several who share.
func best_players() -> Array[int]:
	var most: int = maxi(points(0), maxi(points(1), points(2)))
	var best: Array[int] = []
	for who: int in PLAYERS:
		if points(who) == most:
			best.append(who)
	return best


# --- The others ---------------------------------------------------------------------------

## What another player tries: x and y the place, z the force, w the gesture.
func choose(who: int) -> Vector4:
	var skill: int = clampi(who - 1, 0, 1)
	var target: Sticker = null
	var most: float = -1.0
	for one: Sticker in lying():
		var likes: float = config.worth[one.kind] * 0.4 + _rng.randf() * 1.5
		if likes > most:
			most = likes
			target = one
	var gesture: Gesture = best_gesture(target)
	if _rng.randf() < config.wrong_choice[skill]:
		gesture = Gesture.HOLLOW if gesture == Gesture.FLAT else Gesture.FLAT
	var spot: Vector2 = best_spot(target, gesture)
	var good: Vector2 = good_force(target, spot, gesture)
	var force: float = (good.x + good.y) * 0.5 if good.y > good.x else 1.0
	spot += Vector2(_rng.randfn(), _rng.randfn()) * config.aim_error[skill] * 0.7
	return Vector4(spot.x, spot.y, clampf(force + _rng.randfn() * config.force_error[skill], 0.15, 1.0), gesture)
