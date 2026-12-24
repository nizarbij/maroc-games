class_name TopMatch
extends RefCounted
## The rules of the second round. Each game: wind the string, pull at the right moment, then
## keep the top turning longer than the other one. The winner of the match ends it with a
## smash: his top thrown on the fallen one, to break it. Pure logic, without any scene.

enum Phase { WAITING, WINDING, PULLING, THROWING, SPINNING, GAME_OVER, AIMING, SMASHING, SMASHED, MATCH_OVER }
enum Who { PLAYER, RIVAL }

signal phase_changed(phase: Phase)
## The string slipped off, because it was wound too far.
signal slipped
## `strength` is the share of a full spin of each top.
signal thrown
signal knocked(place: Vector2, strength: float)
signal game_won(side: Who)
## The top of the winner struck the fallen one.
signal smashed(broke: bool)

var phase: Phase = Phase.WAITING
## Share of the string around the player's top.
var wound: float = 0.0
## From -1 to 1. Zero is the perfect moment.
var needle: float = -1.0
var pulled: float = 0.0
var points: PackedInt32Array = [0, 0]
var game: int = 0
var tops: Array[SpinningTop] = []
var last_winner: Who = Who.PLAYER
## How well the last throw was aimed, and what it did.
var aim: float = 0.0
var broke: bool = false

var _config: TopConfig
var _rng: RandomNumberGenerator
var _clock: float = 0.0
var _knock_rest: float = 0.0
var _think_left: float = 0.0
var _rival_wound: float = 0.0
var _rival_pulled: float = 0.0
var _rival_wish: Vector2 = Vector2.ZERO


func _init(config: TopConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng
	for i: int in 2:
		tops.append(SpinningTop.new(config))


func start() -> void:
	points = [0, 0]
	game = 0
	_new_game()


func _new_game() -> void:
	wound = 0.0
	pulled = 0.0
	needle = -1.0
	broke = false
	for top: SpinningTop in tops:
		top.standing = false
		top.spin = 0.0
	_go(Phase.WINDING)


func _go(to: Phase) -> void:
	phase = to
	_clock = 0.0
	phase_changed.emit(to)


## `held` is the button. `lean` is where the player pushes the top: x right, y towards the camera.
func tick(delta: float, held: bool, just_pressed: bool, lean: Vector2) -> void:
	_clock += delta
	match phase:
		Phase.WINDING:
			_wind(delta, held)
		Phase.PULLING:
			_pull(just_pressed)
		Phase.THROWING:
			if _clock >= _config.throw_seconds:
				_land()
		Phase.SPINNING:
			_spin(delta, lean)
		Phase.GAME_OVER:
			for top: SpinningTop in tops:
				top.tick(delta)
			if _clock >= _config.after_game_seconds:
				if points[last_winner] >= _config.games_to_win:
					needle = -1.0
					_go(Phase.AIMING)
				else:
					game += 1
					_new_game()
		Phase.AIMING:
			tops[loser()].tick(delta)
			_aim(just_pressed)
		Phase.SMASHING:
			if _clock >= _config.throw_seconds:
				_strike()
		Phase.SMASHED:
			for top: SpinningTop in tops:
				top.tick(delta)
			if _clock >= _config.smash_seconds:
				_go(Phase.MATCH_OVER)
		Phase.MATCH_OVER:
			for top: SpinningTop in tops:
				top.tick(delta)


func _wind(delta: float, held: bool) -> void:
	if held:
		wound += delta / _config.wind_seconds
		if wound > 1.0:
			wound = _config.wind_slipped
			slipped.emit()
	elif wound >= _config.wind_least:
		_go(Phase.PULLING)


## How good a string is: perfect in the golden zone, less before it and a little less after.
func wind_quality(share: float) -> float:
	if share < _config.wind_good_from:
		return share / _config.wind_good_from * 0.9
	return 1.0 if share <= _config.wind_good_to else 0.9


func pull_quality(at: float) -> float:
	var off: float = absf(at)
	return 1.0 if off <= _config.needle_gold else 1.0 - (off - _config.needle_gold) / (1.0 - _config.needle_gold)


func _pull(just_pressed: bool) -> void:
	needle = -cos(_clock / _config.needle_seconds * PI)
	if not just_pressed and _clock < _config.needle_patience:
		return
	pulled = pull_quality(needle)
	var least: float = _config.rival_least[mini(game, _config.rival_least.size() - 1)]
	var most: float = _config.rival_most[mini(game, _config.rival_most.size() - 1)]
	_rival_wound = _rng.randf_range(least, most)
	_rival_pulled = _rng.randf_range(least, most)
	_go(Phase.THROWING)
	thrown.emit()


## Seconds since the phase began.
func phase_seconds() -> float:
	return _clock


## Where each top touches the roof.
func landing(side: Who) -> Vector2:
	return Vector2(-0.35, 0.55) if side == Who.PLAYER else Vector2(0.35, -0.55)


func _land() -> void:
	tops[Who.PLAYER].throw_at(landing(Who.PLAYER), Vector2(0.45, -0.25), wind_quality(wound), pulled)
	tops[Who.RIVAL].throw_at(landing(Who.RIVAL), Vector2(-0.45, 0.25), _rival_wound, _rival_pulled)
	_knock_rest = 0.0
	_think_left = _config.rival_thinks
	_rival_wish = Vector2.ZERO
	_go(Phase.SPINNING)


func _spin(delta: float, lean: Vector2) -> void:
	var mine: SpinningTop = tops[Who.PLAYER]
	var other: SpinningTop = tops[Who.RIVAL]
	mine.lean = lean
	_think(delta)
	other.lean = _rival_wish
	mine.tick(delta)
	other.tick(delta)
	_knock_rest -= delta
	var strength: float = SpinningTop.meet(mine, other, _config, _knock_rest <= 0.0)
	if strength >= _config.knock_from and _knock_rest <= 0.0:
		_knock_rest = _config.knock_rest
		knocked.emit((mine.place + other.place) * 0.5, strength)
	if mine.standing and other.standing:
		return
	# Both down in the same instant is a win for the player: it is their game.
	last_winner = Who.PLAYER if mine.standing or not other.standing else Who.RIVAL
	points[last_winner] += 1
	game_won.emit(last_winner)
	_go(Phase.GAME_OVER)


func loser() -> Who:
	return Who.RIVAL if last_winner == Who.PLAYER else Who.PLAYER


func _aim(just_pressed: bool) -> void:
	if last_winner == Who.RIVAL:
		if _clock < _config.rival_aims:
			return
		aim = _rng.randf_range(_config.rival_smash_least, 1.0)
	else:
		needle = -cos(_clock / _config.smash_needle_seconds * PI)
		if not just_pressed and _clock < _config.smash_patience:
			return
		aim = pull_quality(needle)
	_go(Phase.SMASHING)
	thrown.emit()


## The tip comes down on the wood of the fallen top, and the winner goes on turning beside it.
func _strike() -> void:
	var under: SpinningTop = tops[loser()]
	broke = aim >= _config.smash_needed
	var away: Vector2 = (-under.place).normalized() if under.place.length() > 0.2 else Vector2.RIGHT
	tops[last_winner].throw_at(under.place + away * _config.top_radius * 1.6, away * 0.75, 1.0, 1.0)
	if not broke:
		under.speed = -away * 0.9
	_go(Phase.SMASHED)
	smashed.emit(broke)


## The other player looks at both tops now and then: strong enough, they attack; weaker, they
## keep away. They always come back from the edge of the circle.
func _think(delta: float) -> void:
	_think_left -= delta
	if _think_left > 0.0:
		return
	_think_left = _config.rival_thinks * _rng.randf_range(0.7, 1.4)
	var me: SpinningTop = tops[Who.RIVAL]
	var them: SpinningTop = tops[Who.PLAYER]
	var skill: float = _config.rival_push[mini(game, _config.rival_push.size() - 1)]
	var towards: Vector2 = (them.place + them.speed * 0.3 - me.place).normalized()
	var wish: Vector2 = towards if me.spin > them.spin - _config.rival_nerve else -towards
	if me.place.length() > _config.circle_radius * 0.72:
		wish = wish * 0.3 - me.place.normalized()
	_rival_wish = wish.rotated(_rng.randf_range(-0.5, 0.5)).limit_length(1.0) * skill
