class_name SpinningTop
extends RefCounted
## One top on the roof: how fast it still turns, where it goes, how it staggers and falls.
## Pure logic, like LaneMover: the scene only draws what is decided here.

signal fell

## 1 is a perfect full spin, 0 is fallen.
var spin: float = 0.0
var place: Vector2 = Vector2.ZERO
var speed: Vector2 = Vector2.ZERO
## What the hand of its owner asks, no longer than 1.
var lean: Vector2 = Vector2.ZERO
## Angles in radians: around itself, away from upright, and the way it leans.
var turned: float = 0.0
var tilt: float = 0.0
var cone: float = 0.0
var standing: bool = false

var _config: TopConfig
var _wobble: float = 0.0
var _falling: float = 0.0
var _tilt_at_fall: float = 0.0
var _roll: float = 0.0
var _wander_way: float = 0.0


func _init(config: TopConfig) -> void:
	_config = config


## `wound` and `pulled` say how well it was thrown, from 0 to 1.
func throw_at(at: Vector2, towards: Vector2, wound: float, pulled: float) -> void:
	spin = strength(_config, wound, pulled)
	place = at
	speed = towards
	lean = Vector2.ZERO
	standing = true
	_falling = 0.0
	_wobble = deg_to_rad(_config.throw_wobble_degrees) * (1.15 - pulled)
	_wander_way = towards.angle()
	cone = _wander_way


## The share of a full spin that a throw gives.
static func strength(config: TopConfig, wound: float, pulled: float) -> float:
	var skill: float = clampf(wound, 0.0, 1.0) * (1.0 - config.pull_share) + clampf(pulled, 0.0, 1.0) * config.pull_share
	return lerpf(config.worst_seconds / config.best_seconds, 1.0, skill)


func outside() -> bool:
	return place.length() > _config.circle_radius


## Seconds left if nothing else touches it.
func seconds_left() -> float:
	return spin * _config.best_seconds


func lose(share: float) -> void:
	spin = maxf(0.0, spin - share)
	_wobble = minf(_wobble + share * 1.6, deg_to_rad(_config.stagger_degrees))


func tick(delta: float) -> void:
	if not standing:
		_lie(delta)
		return
	spin -= delta / _config.best_seconds * (_config.outside_drain if outside() else 1.0)
	if spin <= 0.0:
		_fall()
		return
	_wobble *= exp(-delta * 3.0 / _config.wobble_calms_in)
	var tired: float = clampf(1.0 - spin / _config.stagger_below, 0.0, 1.0)
	tilt = 0.03 + _wobble + tired * tired * deg_to_rad(_config.stagger_degrees)
	cone += TAU * lerpf(_config.cone_fast, _config.cone_slow, tired) * delta
	# The eye sees a top slow down only near the end.
	turned += TAU * _config.turns * lerpf(0.22, 1.0, sqrt(spin)) * delta
	_move(delta)


func _move(delta: float) -> void:
	_wander_way += delta * 0.9
	var wish: Vector2 = lean.limit_length(1.0) * _config.push + Vector2.from_angle(_wander_way) * _config.wander
	speed = (speed + wish * delta) * exp(-_config.drag * delta)
	speed = speed.limit_length(_config.fastest)
	place += speed * delta
	var far: float = place.length()
	if far > _config.wall_radius:
		var out: Vector2 = place / far
		place = out * _config.wall_radius
		if speed.dot(out) > 0.0:
			speed = speed.bounce(out) * 0.7


func _fall() -> void:
	spin = 0.0
	standing = false
	_falling = 0.0
	_tilt_at_fall = tilt
	_roll = 2.6
	fell.emit()


## Lies down on its side and rolls round its tip a little.
func _lie(delta: float) -> void:
	_falling = minf(1.0, _falling + delta / _config.fall_seconds)
	tilt = lerpf(_tilt_at_fall, deg_to_rad(_config.fall_degrees), _falling * _falling)
	_roll *= exp(-delta * 1.8)
	cone += _roll * delta
	turned -= _roll * delta * 1.4
	speed *= exp(-delta * 4.0)
	place += speed * delta


## The share of the blow that `a` gives to `b`: the one that turns faster hits harder.
static func upper_hand(a: SpinningTop, b: SpinningTop, config: TopConfig) -> float:
	var mine: float = pow(maxf(a.spin, 0.02), config.spin_counts)
	return mine / (mine + pow(maxf(b.spin, 0.02), config.spin_counts))


## Two tops meet: the one that turns faster, so the better thrown, sends the other away and
## makes it lose more. The one who drives also loses less, so attacking with a good top pays.
## Returns the speed of the meeting, or zero.
static func meet(a: SpinningTop, b: SpinningTop, config: TopConfig, hurts: bool) -> float:
	var apart: Vector2 = b.place - a.place
	var gap: float = apart.length()
	if gap >= config.top_radius * 2.0 or not (a.standing and b.standing):
		return 0.0
	var way: Vector2 = apart / gap if gap > 0.001 else Vector2.RIGHT
	var overlap: Vector2 = way * (config.top_radius * 2.0 - gap) * 0.5
	a.place -= overlap
	b.place += overlap
	var driven_a: float = a.speed.dot(way)
	var driven_b: float = -b.speed.dot(way)
	var closing: float = driven_a + driven_b
	if closing <= 0.0:
		return 0.0
	# They exchange what they have along the line between them. The turning wood also throws
	# them a little sideways, which makes them dance.
	var power: float = upper_hand(a, b, config)
	var push_apart: Vector2 = way * closing * (1.0 + config.bounce) * 0.5
	var aside: Vector2 = way.orthogonal() * closing * 0.25
	a.speed -= (push_apart + aside) * 2.0 * (1.0 - power)
	b.speed += (push_apart + aside) * 2.0 * power
	if hurts and closing >= config.knock_from:
		var loss: float = closing * config.knock_loss * 2.0
		a.lose(loss * (1.0 - power) * (config.driver_share if driven_a > driven_b else 1.0))
		b.lose(loss * power * (config.driver_share if driven_b > driven_a else 1.0))
	return closing
