class_name MassaMatch
extends RefCounted
## The rules of the third round: massa, street football between two garage shutters, one against
## one or two against two. Pure logic, without any scene. x goes from Simo's garage (-) to the
## other one (+), y of a Vector2 is z in the scene: up the street (-) or towards the camera (+).
##
## On the own pavement a player touches the ball as often as wanted: it stays at the feet
## (`owner`). On the road everybody touches it only once, then leaves it to somebody else.
## A ball that rolls against the kerb bounces back to the road: only a lifted one gets over it.
## Moves that follow each other quickly are a combo: the shot gets faster, and from the third on it
## burns. In front of the own garage the player dives with the shoot button.
## Nobody steps on the pavement of the others. One against one, the players stay on their own one,
## and only come out when the ball came back from a wall or a player and lies on the road.
## In each team the player nearest to the garage keeps it, the other one plays; they change places
## as they move. Over a side line it is a touch for the other team, played with the foot.

enum Phase { WAITING, KICKOFF, PLAYING, GOAL, MATCH_OVER, TOUCH }
enum Move { STEP, LIFT, VOLLEY, ONE_TWO, REBOUND, STEAL }

signal phase_changed(phase: Phase)
signal kicked(player: MassaPlayer, what: MassaPlayer.Want)
## The ball hit a wall, a shutter outside the count, the kerb or the ground.
signal bounced(place: Vector3, strength: float)
signal blocked(player: MassaPlayer)
## A keeper stopped a shot, and kept it or pushed it away.
signal saved(player: MassaPlayer, kept: bool)
signal dived(player: MassaPlayer)
signal tricked(player: MassaPlayer)
## The ball was flicked up, to be hit in the air.
signal lifted(player: MassaPlayer)
signal combo_grew(team: int, count: int, move: Move)
## One of the others prepares a shot.
signal winds_up(player: MassaPlayer)
## Somebody went for the ball of `from`, and took it or not.
signal tackled(player: MassaPlayer, from: MassaPlayer, taken: bool)
## Over the side line. `team` plays it.
signal went_out(team: int, place: Vector3)
signal scored(team: int, place: Vector3)

const NOBODY: int = -1
const PATH_STEP: float = 0.1
const PATH_POINTS: int = 18

var phase: Phase = Phase.WAITING
var goals: PackedInt32Array = [0, 0]
var players: Array[MassaPlayer] = []
var ball: Vector3 = Vector3.ZERO
var ball_speed: Vector3 = Vector3.ZERO
## The air pushes a turning ball sideways: metres per second, each second.
var ball_curl: Vector2 = Vector2.ZERO
## Who has the ball at the feet, and who holds it in the hands. Nobody: it is loose.
var owner: MassaPlayer
var holder: MassaPlayer
## The one who kicked last.
var kicker: MassaPlayer
## The player the buttons move.
var you: MassaPlayer
var winner: int = NOBODY
## The shoot button is held: the player turns to the garage.
var aiming: bool = false
## Nobody at the buttons: the computer plays both sides. For the tests.
var alone: bool = false
## Good moves one after the other, for each team.
var combo: PackedInt32Array = [0, 0]
## The ball that flies now was the end of a long combo.
var fire: bool = false

var _config: MassaConfig
var _rng: RandomNumberGenerator
var _clock: float = 0.0
var _think_left: float = 0.0
var _switch_rest: float = 0.0
var _starts: int = 0
var _taker: MassaPlayer
var _path: PackedVector3Array = []
var _hold_left: float = 0.0
var _lost_for: float = 0.0
var _block_rest: float = 0.0
var _since_kick: float = 9.0
var _last_team: int = 0
## After a touch or a kick-off the others leave a little room.
var _room_left: float = 0.0
## A touch on the road: the ball lies still at the foot of `owner`, who kicks it once.
var _dead: bool = false
## Since the last kick the ball met a wall or a player, or almost stopped: it is anybody's.
var _came_back: bool = false
## The keeper of each team, and whether both go forward in this attack.
var _keepers: Array[MassaPlayer] = [null, null]
var _both_out: Array[bool] = [false, false]
var _plan_left: float = 0.0
var _combo_left: float = 0.0
var _last_move: int = -1
## Who flicked the ball up, and who passed it last.
var _lifter: MassaPlayer
var _passer: MassaPlayer
## The arrows are used.
var _steers: bool = false


func _init(config: MassaConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng


## `each` is 1 or 2 players in each team.
func start(each: int) -> void:
	goals = [0, 0]
	winner = NOBODY
	players.clear()
	for team: int in 2:
		for number: int in each:
			players.append(MassaPlayer.new(team, number))
	you = players[0]
	_starts = 0 if _rng.randf() < 0.5 else 1
	_kick_off()
	for p: MassaPlayer in players:
		p.place = p.home
		p.facing = Vector2(p.attack(), 0.0)


func phase_seconds() -> float:
	return _clock


func _go(to: Phase) -> void:
	phase = to
	_clock = 0.0
	phase_changed.emit(to)


func _free_ball() -> void:
	owner = null
	holder = null
	kicker = null
	ball_speed = Vector3.ZERO
	ball_curl = Vector2.ZERO
	_lost_for = 0.0
	_dead = false
	_came_back = false
	_lifter = null
	_passer = null
	_end_combo()
	for p: MassaPlayer in players:
		p.want = MassaPlayer.Want.NOTHING
		p.had_ball = 0.0
		p.dive = 0.0
		p.shot_for = 0.0
		p.trick_left = 0.0
		p.stun = 0.0
		p.rest = 0.0
		p.tackle_for = 0.0
		p.near_for = 0.0
		p.wind_left = 0.0


func _end_combo() -> void:
	combo = [0, 0]
	fire = false
	_last_move = -1


## The same move twice counts once.
func _combo(team: int, move: Move) -> void:
	if combo[1 - team] > 0:
		_end_combo()
	_combo_left = _config.combo_seconds
	if move == _last_move and combo[team] > 0:
		return
	_last_move = move
	combo[team] += 1
	combo_grew.emit(team, combo[team], move)


## The ball starts on the pavement of `_starts`, at the feet of the keeper.
func _kick_off() -> void:
	_free_ball()
	_taker = _of(_starts, players.size() / 2 - 1)
	for p: MassaPlayer in players:
		var back: float = _config.half_length - _config.guard_depth
		if p.number == 0 and players.size() > 2:
			back = _config.kickoff_back
		p.home = Vector2(-p.attack() * back, 0.0)
	ball = Vector3(-_taker.attack() * _at_kerb(), ground_at(_config.half_length) + _config.ball_radius, 0.0)
	_choose_keepers()
	_go(Phase.KICKOFF)


## Where a ball is put down on a pavement, from the middle of the street.
func _at_kerb() -> float:
	return _config.kerb_at + _config.kerb_room


## This place across the street is on the own pavement of `p`.
func at_home(p: MassaPlayer, x: float) -> bool:
	return -x * p.attack() > _config.kerb_at


## The only touch on the road is used.
func used_touch(p: MassaPlayer) -> bool:
	return p == kicker and owner == null and holder == null and not at_home(p, ball.x)


## One against one: nobody leaves the own pavement, except for a ball that came back to the road.
func may_leave(p: MassaPlayer) -> bool:
	if mate_of(p) != null:
		return true
	return _came_back and owner == null and holder == null and absf(ball.x) <= _config.kerb_at


func _of(team: int, number: int) -> MassaPlayer:
	for p: MassaPlayer in players:
		if p.team == team and p.number == number:
			return p
	return null


## Another street, before a match starts.
func play_on(config: MassaConfig) -> void:
	_config = config


## `lean`: the arrows. The buttons are true on the frame they are pressed. `held` and `curl` say
## how to shoot: see MassaPlayer.
func tick(delta: float, lean: Vector2, pass_pressed: bool, shoot_pressed: bool, held: float = 1.0, curl: float = 0.0, trick_pressed: bool = false) -> void:
	_clock += delta
	match phase:
		Phase.WAITING, Phase.MATCH_OVER:
			return
		Phase.KICKOFF, Phase.TOUCH:
			_walk_home(delta)
		Phase.GOAL:
			_move_ball(delta)
			for p: MassaPlayer in players:
				p.wish = Vector2.ZERO
				_move(p, delta)
			if _clock >= _config.goal_seconds:
				if winner != NOBODY:
					_go(Phase.MATCH_OVER)
				else:
					_kick_off()
		Phase.PLAYING:
			if shoot_pressed:
				you.ask(MassaPlayer.Want.SHOOT, _config.button_waits, held, curl)
			elif pass_pressed:
				_press_pass()
			if trick_pressed:
				_press_trick(lean)
			_play(delta, lean)


## Everybody goes to the own place, then the taker has the ball.
func _walk_home(delta: float) -> void:
	var least: float = _config.kickoff_seconds if phase == Phase.KICKOFF else _config.touch_seconds
	var ready: bool = true
	for p: MassaPlayer in players:
		var way: Vector2 = p.home - p.place
		p.wish = way.normalized() * clampf(way.length() / 0.5, 0.0, 1.0) if way.length() > 0.06 else Vector2.ZERO
		if phase == Phase.KICKOFF or p == _taker:
			ready = ready and way.length() < 0.3
		_move(p, delta)
	_keep_apart()
	if _clock >= least and (ready or _clock >= _config.kickoff_longest):
		_own(_taker)
		_room_left = _config.room_seconds
		_go(Phase.PLAYING)


## With the ball: to the friend. Without it: the buttons move the friend.
func _press_pass() -> void:
	var mate: MassaPlayer = mate_of(you)
	if mate == null:
		return
	var near: bool = owner == you or holder == you or (owner == null and _reaches(you))
	if near:
		you.ask(MassaPlayer.Want.PASS, _config.button_waits)
	else:
		_take(mate)
		_switch_rest = _config.switch_stays


## With the ball: a trick. Without it: a quick leap to the ball, or a tackle.
func _press_trick(lean: Vector2) -> void:
	if owner == you:
		if absf(lean.y) > 0.3:
			_trick(you, lean)
		else:
			_lift(you)
	elif you.trick_rest <= 0.0 and you.rest <= 0.0 and you.stun <= 0.0 and not you.diving():
		you.trick_left = _config.tackle_lunge
		you.trick_way = you.place.direction_to(Vector2(ball.x, ball.z))
		you.trick_rest = _config.trick_rest
		if owner != null and owner.team != you.team and not _dead and _room_left <= 0.0 and you.place.distance_to(owner.place) < _config.lunge_reach:
			_tackle(you, _config.your_lunge)


## A quick step with the ball. Somebody close is beaten, and the keeper of the others may believe
## it and lean to the wrong side: the moment to shoot.
func _trick(p: MassaPlayer, lean: Vector2) -> void:
	if p.trick_rest > 0.0 or p.stun > 0.0 or _dead:
		return
	var way: Vector2 = Vector2(0.0, signf(lean.y)) if absf(lean.y) > 0.3 else Vector2(0.0, -1.0 if p.place.y > 0.0 else 1.0)
	p.trick_way = way
	p.trick_left = _config.trick_seconds
	p.trick_rest = _config.trick_rest
	for q: MassaPlayer in players:
		if q.team == p.team or q.diving():
			continue
		var close: bool = q.place.distance_to(p.place) < _config.trick_beats
		if close and _rng.randf() < _config.trick_works or not close and _keepers[q.team] == q and _rng.randf() < _config.trick_fools:
			q.stun = _config.trick_stun
			q.speed = way * _config.trick_leads
	tricked.emit(p)
	_combo(p.team, Move.STEP)


## Flicks the ball up. It may be hit in the air, or falls back to the feet.
func _lift(p: MassaPlayer) -> void:
	if p.rest > 0.0 or p.stun > 0.0 or _dead or p.tricking():
		return
	owner = null
	kicker = null
	_lifter = p
	_since_kick = 0.0
	p.rest = _config.lift_rest
	p.wind_left = 0.0
	ball_speed = Vector3(p.attack() * _config.lift_ahead, _config.lift_speed, 0.0)
	lifted.emit(p)
	_combo(p.team, Move.LIFT)


## The ball is in the air above this player, who flicked it up.
func lifts(p: MassaPlayer) -> bool:
	return _lifter == p


## The own garage is in danger: one of the others prepares a shot, or the ball is on its way.
func danger() -> bool:
	if phase != Phase.PLAYING or holder != null:
		return false
	if owner != null:
		return owner.team == 1 and owner.wind_left > 0.0
	return shot_comes()


## A shot of the others flies to the garage of the player.
func shot_comes() -> bool:
	return phase == Phase.PLAYING and owner == null and holder == null and _keepers[0] != null and _last_team == 1 and _shot_at(_keepers[0]).x >= 0.0


## The shoot button is a dive now.
func may_dive() -> bool:
	if phase != Phase.PLAYING or not keeps(you) or holder != null or owner == you or you.diving() or you.rest > 0.0 or you.stun > 0.0:
		return false
	if owner != null:
		return owner.team == 1
	return danger() or not _reaches(you) and ball_speed.x * you.attack() < -3.0


## To the side of the arrows, else to the side of the ball. The leap is as long as it must be.
func dive(lean: Vector2) -> void:
	var shot: Vector3 = _shot_at(you)
	var gap: float = (shot.z if shot.x >= 0.0 else ball.z) - you.place.y
	var side: float = signf(lean.y) if absf(lean.y) > 0.3 else (signf(gap) if gap != 0.0 else 1.0)
	you.dive_pace = _config.dive_speed
	if shot.x >= 0.0 and signf(gap) == side:
		var room: float = absf(gap) - _config.your_dive_reach * 0.7
		you.dive_pace = clampf(room / maxf(0.06, minf(shot.x, _config.dive_opens * 1.6)), _config.dive_speed * 0.2, _config.dive_speed * _config.dive_help)
	_leap(you, side)


func _leap(p: MassaPlayer, side: float) -> void:
	p.dive = side
	p.dive_for = 0.0
	p.want = MassaPlayer.Want.NOTHING
	p.facing = Vector2(p.attack(), 0.0)
	dived.emit(p)


func _play(delta: float, lean: Vector2) -> void:
	_foresee()
	_room_left -= delta
	_since_kick += delta
	_combo_left -= delta
	if _combo_left <= 0.0 and combo[0] + combo[1] > 0 and not fire:
		_end_combo()
	_choose_keepers()
	_choose_you(delta, lean)
	if _dead:
		_room_left = _config.room_seconds
	if owner == null and holder == null and Vector2(ball_speed.x, ball_speed.z).length() < _config.slow_ball:
		_came_back = true
	_plan_left -= delta
	if _plan_left <= 0.0:
		_plan()
	_think_left -= delta
	if _think_left <= 0.0:
		_think_left = _config.thinks
		for p: MassaPlayer in players:
			_think(p)
	if not alone:
		_obey(lean)
	for p: MassaPlayer in players:
		_watch_garage(p, delta)
		_wind(p, delta)
		_move(p, delta)
	_keep_apart()
	if holder != null:
		_hold(delta)
		return
	if owner != null:
		_carry(delta)
		_defend(delta)
		if owner != null and owner.want != MassaPlayer.Want.NOTHING and owner.rest <= 0.0 and _turned(owner):
			_kick(owner)
		_forget(delta)
		return
	for p: MassaPlayer in players:
		if _save(p):
			return
	_move_ball(delta)
	if phase != Phase.PLAYING:
		return
	for p: MassaPlayer in players:
		_touch(p, delta)
		if owner != null:
			break
	_forget(delta)
	_block_rest -= delta
	_lost_for += delta
	if _lost_for > _config.lost_seconds and absf(ball.x) + absf(ball.z) > 1.0:
		_lost_for = 0.0
		kicker = null
		_came_back = true
		var back: Vector2 = -Vector2(ball.x, ball.z).normalized() * _config.lost_speed
		ball_speed = Vector3(back.x, 2.4, back.y)


## With the ball at the feet, a shot waits until the player looks at the other garage.
func _turned(p: MassaPlayer) -> bool:
	if p.want != MassaPlayer.Want.SHOOT:
		return true
	return absf(p.facing.angle_to(Vector2(p.attack() * _config.half_length, 0.0) - p.place)) < deg_to_rad(_config.strike_good * 0.7)


## The others prepare a shot for a moment: time to go to the right corner.
func _wind(p: MassaPlayer, delta: float) -> void:
	if p.wind_left <= 0.0:
		return
	p.wind_left = 0.0 if owner != p else p.wind_left - delta
	if owner == p and p.wind_left <= 0.0:
		p.ask(MassaPlayer.Want.SHOOT, 0.4, p.charge, p.spin)


func _forget(delta: float) -> void:
	for p: MassaPlayer in players:
		p.want_left -= delta
		if p.want_left <= 0.0:
			p.want = MassaPlayer.Want.NOTHING


## The arrows, for the player with the buttons.
func _obey(lean: Vector2) -> void:
	_steers = lean.length() > 0.15
	if aiming and owner == you:
		you.wish = you.place.direction_to(Vector2(you.attack() * _config.half_length, 0.0)) * _config.aim_pace
	elif lean.length() > 0.15:
		you.wish = lean.limit_length(1.0)
	elif owner == you or not _config.runs_alone:
		you.wish = Vector2.ZERO


# --- The ball ---------------------------------------------------------------------

func ground_at(x: float) -> float:
	return _config.kerb_height if absf(x) > _config.kerb_at else 0.0


## Under a body: as soon as one foot is on the pavement, so that it never sinks into the edge.
func stands_at(x: float) -> float:
	return ground_at(absf(x) + _config.foot_wide)


func _own(p: MassaPlayer) -> void:
	if owner == p:
		return
	owner = p
	holder = null
	kicker = null
	_lifter = null
	fire = false
	if _passer != null and _passer.team != p.team:
		_passer = null
	if combo[1 - p.team] > 0:
		_end_combo()
	p.had_ball = 0.0
	p.tackle_for = 0.0
	_last_team = p.team
	_lost_for = 0.0
	ball_curl = Vector2.ZERO
	_plan_left = 0.0
	_dead = not at_home(p, ball.x)
	if p.team == 0 and p != you and not alone:
		_take(p)


## Small touches: the ball runs a little ahead of the feet and waits for them, and never leaves
## the pavement.
func _carry(delta: float) -> void:
	owner.had_ball += delta
	if _dead:
		ball_speed = Vector3.ZERO
		if owner.had_ball > _config.dead_longest:
			owner.ask(MassaPlayer.Want.PASS, 0.3)
		return
	var fast: float = owner.speed.length()
	var ahead: float = _config.dribble_ahead + _config.dribble_swing * (0.5 + 0.5 * sin(owner.had_ball * _config.dribble_steps * TAU)) * minf(1.0, fast / 3.0)
	var there: Vector2 = owner.place + owner.facing * ahead
	var wall: float = _config.half_length - _config.ball_radius - 0.12
	there.x = -owner.attack() * clampf(-there.x * owner.attack(), _config.kerb_at + _config.ball_radius, wall)
	there.y = clampf(there.y, _config.far_line + 0.12, _config.near_line - 0.12)
	var before: Vector3 = ball
	var flat: Vector2 = Vector2(ball.x, ball.z).lerp(there, 1.0 - exp(-_config.dribble_pull * delta))
	ball = Vector3(flat.x, move_toward(ball.y, ground_at(flat.x) + _config.ball_radius, 4.0 * delta), flat.y)
	ball_speed = (ball - before) / delta
	ball_speed.y = 0.0


func _move_ball(delta: float) -> void:
	var before: float = ball.x
	ball_speed.y -= _config.gravity * delta
	ball_speed -= ball_speed * ball_speed.length() * _config.air * delta
	ball_speed.x += ball_curl.x * delta
	ball_speed.z += ball_curl.y * delta
	ball += ball_speed * delta
	if absf(before) <= _config.kerb_at and absf(ball.x) > _config.kerb_at and _under_kerb(ball.y):
		# The edge of the pavement sends it back.
		ball.x = signf(ball.x) * (_config.kerb_at - 0.01)
		var hard: float = absf(ball_speed.x)
		ball_speed.x *= -_config.kerb_bounce
		ball_speed.y = maxf(ball_speed.y, hard * _config.kerb_hop)
		_wall(hard)
	var floor_y: float = ground_at(ball.x) + _config.ball_radius
	if ball.y <= floor_y:
		ball_curl *= 0.9
		ball.y = floor_y
		if ball_speed.y < -1.2:
			bounced.emit(ball, -ball_speed.y * 0.12)
			ball_speed.y *= -_config.bounce
		else:
			ball_speed.y = 0.0
			var along: Vector2 = Vector2(ball_speed.x, ball_speed.z).move_toward(Vector2.ZERO, _config.roll * delta)
			ball_speed = Vector3(along.x, 0.0, along.y)
	_hit_walls()
	if phase == Phase.PLAYING and (ball.z < _config.far_line - _config.ball_radius or ball.z > _config.near_line + _config.ball_radius):
		_out()


func _under_kerb(height: float) -> bool:
	return height - _config.ball_radius < _config.kerb_height * 0.7


func in_frame(place: Vector3) -> bool:
	return absf(place.z) <= _config.goal_width * 0.5 and place.y <= _config.goal_height + _config.kerb_height


func _hit_walls() -> void:
	var wall: float = _config.half_length - _config.ball_radius
	if absf(ball.x) >= wall and ball.x * ball_speed.x > 0.0:
		var side: float = signf(ball.x)
		var strength: float = absf(ball_speed.x)
		ball.x = side * wall
		ball_speed.x *= -_config.wall_bounce
		if phase == Phase.PLAYING and in_frame(ball):
			_score(0 if side > 0.0 else 1)
			return
		_wall(strength)
	if absf(ball.x) > _config.half_length - _config.canopy_depth and ball.y > _config.canopy_height - _config.ball_radius and ball_speed.y > 0.0:
		ball.y = _config.canopy_height - _config.ball_radius
		ball_speed.y *= -0.5
		_wall(absf(ball_speed.y))


func _wall(strength: float) -> void:
	ball_curl = Vector2.ZERO
	_since_kick = 9.0
	_came_back = true
	fire = false
	if strength > 0.8:
		bounced.emit(ball, strength * 0.12)


## A touch: the other team plays the ball with the foot from the line.
func _out() -> void:
	var team: int = 1 - _last_team
	var line: float = _config.far_line if ball.z < 0.0 else _config.near_line
	var side: float = 1.0 if team == 0 else -1.0
	var road: float = _config.kerb_at - _config.kerb_room
	var at: Vector2 = Vector2(clampf(ball.x, -road, road), line)
	if players.size() == 2:
		at = Vector2(-side * _at_kerb(), clampf(line, -_config.goal_width * 0.5, _config.goal_width * 0.5))
	var left_at: Vector3 = ball
	_free_ball()
	_taker = null
	for p: MassaPlayer in players:
		if p.team == team and p != _keepers[team] or _taker == null and p.team == team:
			_taker = p
	ball = Vector3(at.x, ground_at(at.x) + _config.ball_radius, at.y)
	for p: MassaPlayer in players:
		if p == _taker:
			p.home = at + (Vector2(0.0, signf(line) * 0.30) if players.size() > 2 else Vector2(-side * 0.4, 0.0))
		elif p == _keepers[p.team]:
			p.home = Vector2(-p.attack() * (_config.half_length - _config.guard_depth), 0.0)
		else:
			var back: Vector2 = at + Vector2(-p.attack() * 1.5, -signf(line) * 1.8)
			p.home = Vector2(clampf(back.x, 0.5 - _config.kerb_at, _config.kerb_at - 0.5), back.y)
	if _taker.team == 0 and not alone:
		_take(_taker)
	went_out.emit(team, left_at)
	_go(Phase.TOUCH)


func _score(team: int) -> void:
	goals[team] += 1
	_starts = 1 - team
	if goals[team] >= _config.goals_to_win:
		winner = team
	ball_curl = Vector2.ZERO
	scored.emit(team, ball)
	_go(Phase.GOAL)


# --- The players --------------------------------------------------------------------

func _pace(p: MassaPlayer) -> float:
	return _config.run_speed * _skill(p, _config.rival_speed, 1.0) * (_config.ball_pace if p == owner else 1.0)


## The others get better as you score. Your friend plays like the one in the middle.
func _skill(p: MassaPlayer, values: Array[float], yours: float = -1.0) -> float:
	if p.team == 0:
		return yours if yours >= 0.0 else values[2]
	return values[mini(goals[0], values.size() - 1)]


func _move(p: MassaPlayer, delta: float) -> void:
	p.rest = maxf(0.0, p.rest - delta)
	p.stun = maxf(0.0, p.stun - delta)
	p.trick_left = maxf(0.0, p.trick_left - delta)
	p.trick_rest = maxf(0.0, p.trick_rest - delta)
	if p.diving():
		p.dive_for += delta
		p.speed = Vector2(0.0, p.dive * p.dive_pace) if p.dive_for < _config.dive_opens * 1.6 else Vector2.ZERO
		p.wish = Vector2.ZERO
		if p.dive_for >= _config.dive_seconds:
			p.dive = 0.0
	var goal: Vector2 = p.wish * _pace(p)
	if p.tricking():
		goal = p.trick_way * _config.run_speed * _config.trick_pace
	elif p.stun > 0.0:
		goal *= 0.2
	elif p.rest > 0.12:
		goal *= 0.55
	elif keeps(p) and _shot_at(p).x >= 0.0:
		# Small side steps: only a dive reaches a corner.
		goal *= _config.your_steps if p == you and _steers else _config.keeper_steps
	var home_edge: float = _config.kerb_at + 0.12
	var kept_home: bool = phase == Phase.PLAYING and (p == owner or not may_leave(p))
	if p == owner and (_dead or p.wind_left > 0.0):
		goal = Vector2.ZERO
	elif kept_home and -p.place.x * p.attack() < home_edge - 0.05:
		# Back to the own pavement.
		goal = Vector2(-p.attack(), clampf(goal.y / _config.run_speed, -0.6, 0.6)).normalized() * _pace(p)
	var inside: bool = -p.place.x * p.attack() >= home_edge - 0.05
	p.speed = p.speed.move_toward(goal, _config.acceleration * (2.0 if p.tricking() else 1.0) * delta)
	p.place += p.speed * delta
	var wall: float = _config.half_length - _config.body - 0.12
	var most: float = -home_edge if kept_home and inside and not _dead else _config.kerb_at - 0.12
	p.place.x = p.attack() * clampf(p.place.x * p.attack(), -wall, most)
	p.place.y = clampf(p.place.y, _config.far_line - 0.35, _config.near_line + 0.35)
	var look: Vector2 = Vector2(ball.x, ball.z) - p.place
	if p == owner:
		look = p.facing
		if _dead or aiming and p == you:
			look = Vector2(p.attack() * _config.half_length, 0.0) - p.place
		elif p.want == MassaPlayer.Want.SHOOT or p.wind_left > 0.0:
			look = Vector2(p.attack() * _config.half_length, 0.0) - p.place
		elif p.speed.length() > 0.5:
			look = p.speed
	elif p.speed.length() > 2.2:
		look = p.speed
	if p.rest <= 0.0 and look.length() > 0.05 and not p.diving():
		p.facing = p.facing.rotated(clampf(p.facing.angle_to(look), -_config.turn_speed * delta, _config.turn_speed * delta))


func _keep_apart() -> void:
	for i: int in players.size():
		for j: int in range(i + 1, players.size()):
			var gap: Vector2 = players[j].place - players[i].place
			var near: float = _config.body * 2.0 - gap.length()
			if near > 0.0:
				var push: Vector2 = (gap.normalized() if gap.length() > 0.01 else Vector2.DOWN) * near * 0.5
				players[i].place -= push
				players[j].place += push
				for p: MassaPlayer in [players[i], players[j]]:
					p.place.y = clampf(p.place.y, _config.far_line - 0.35, _config.near_line + 0.35)


func may_kick(p: MassaPlayer) -> bool:
	return p.rest <= 0.0 and p.stun <= 0.0 and not p.diving() and holder == null and (owner == null or owner == p) and (p != kicker or _since_kick > _config.own_kick_waits and at_home(p, ball.x))


func in_reach(p: MassaPlayer) -> bool:
	return owner == p or _reaches(p)


func _reaches(p: MassaPlayer) -> bool:
	return p.place.distance_to(Vector2(ball.x, ball.z)) <= _config.reach and ball.y - ground_at(p.place.x) <= (_config.volley_height if p == _lifter else _config.reach_height)


## A loose ball. On the own pavement it is stopped with the foot. On the road it is kicked at once,
## by a button that waits for it or by the computer, or it goes by.
func _touch(p: MassaPlayer, delta: float) -> void:
	p.near_for = p.near_for + delta if _reaches(p) else 0.0
	if not may_kick(p):
		_block(p)
		return
	# A shot at the garage: the hands do it, see _save.
	if keeps(p) and _shot_at(p).x >= 0.0:
		return
	var home: bool = at_home(p, ball.x)
	if p == _lifter and (p != you or alone) and ball_speed.y < 0.0 and ball.y - ground_at(p.place.x) < _config.volley_height * 0.6 and p.want == MassaPlayer.Want.NOTHING:
		_ask_shot(p)
	if not home and _reaches(p) and (p != you or alone) and p.near_for > _skill(p, _config.rival_first):
		_one_touch(p)
	if p.want != MassaPlayer.Want.NOTHING and _reaches(p):
		_kick(p)
		return
	var gap: float = p.place.distance_to(Vector2(ball.x, ball.z))
	if home and at_home(p, p.place.x) and gap <= _config.control_reach and ball.y - ground_at(p.place.x) < (_config.control_height if p != _lifter else _config.volley_from) and (p != _lifter or ball_speed.y < 0.0):
		var fast: float = (Vector2(ball_speed.x, ball_speed.z) - p.speed).length()
		if fast < (_config.control_speed if _last_team != p.team else _config.control_speed * 1.6):
			_own(p)
			return
	_block(p)


## The computer on the road: a shot from a good place, else a pass.
func _one_touch(p: MassaPlayer) -> void:
	var mate: MassaPlayer = mate_of(p)
	var power: float = shot_power(p)
	var free: bool = mate != null and _lane(Vector2(ball.x, ball.z), mate.place, p.team) > 0.5
	if free and (power < _config.shoots_from or _rng.randf() < _config.pass_share):
		p.ask(MassaPlayer.Want.PASS, 0.1)
	else:
		_ask_shot(p)


## The ball stops on a body: a shot flies back.
func _block(p: MassaPlayer) -> void:
	var gap: Vector2 = Vector2(ball.x, ball.z) - p.place
	var height: float = ball.y - ground_at(p.place.x)
	var fast: Vector2 = Vector2(ball_speed.x, ball_speed.z)
	if p == _lifter or p == kicker and (_since_kick < 0.3 or used_touch(p)):
		return
	# On the road a slow ball goes by between the feet: a body would be a second touch.
	if fast.length() < 5.0 and absf(ball.x) < _config.kerb_at:
		return
	var wide: float = _config.leg if height < _config.leg_height and fast.length() > 5.0 else _config.body
	if gap.length() > wide + _config.ball_radius or height > _config.tall or p.rest > 0.0 or p.diving():
		return
	# The hands do it: see _save.
	if keeps(p) and _shot_at(p).x >= 0.0:
		return
	var out: Vector2 = gap.normalized() if gap.length() > 0.02 else p.facing
	var into: float = -(fast - p.speed).dot(out)
	if gap.length() < _config.body + _config.ball_radius:
		var edge: Vector2 = p.place + out * (_config.body + _config.ball_radius)
		ball.x = clampf(edge.x, _config.ball_radius - _config.half_length, _config.half_length - _config.ball_radius)
		ball.z = edge.y
	if into <= 0.0:
		return
	_last_team = p.team
	_since_kick = 9.0
	_came_back = true
	kicker = null
	ball_curl = Vector2.ZERO
	_lifter = null
	fire = false
	fast += out * into * (1.35 if into > 5.0 else 1.05)
	if into > 5.0:
		fast *= 0.5
		if _block_rest <= 0.0:
			_block_rest = 0.3
			ball_speed.y = maxf(ball_speed.y, _rng.randf_range(0.4, 2.0))
			blocked.emit(p)
	ball_speed.x = fast.x
	ball_speed.z = fast.y


# --- Taking the ball from somebody ----------------------------------------------------

func _nearest_opponent(at: Vector2, team: int) -> MassaPlayer:
	var best: MassaPlayer = null
	for q: MassaPlayer in players:
		if q.team != team and (best == null or q.place.distance_to(at) < best.place.distance_to(at)):
			best = q
	return best


## Whoever stays close to the ball of another tries to take it: a leg from the road reaches a ball
## near the kerb.
func _defend(delta: float) -> void:
	if _room_left > 0.0 or _dead:
		return
	for p: MassaPlayer in players:
		if owner == null or p.team == owner.team:
			continue
		if p.rest > 0.0 or p.stun > 0.0 or p.diving() or p.place.distance_to(Vector2(ball.x, ball.z)) > _config.tackle_reach:
			p.tackle_for = maxf(0.0, p.tackle_for - delta)
			continue
		p.tackle_for += delta
		if p.tackle_for > _skill(p, _config.rival_tackles, _config.you_tackle):
			_tackle(p, _config.tackle_works)


func _tackle(p: MassaPlayer, chance: float) -> void:
	p.tackle_for = 0.0
	var from: MassaPlayer = owner
	# Behind the back of somebody it is harder, and in the middle of a trick it fails.
	if from.facing.dot(from.place.direction_to(p.place)) < -0.3:
		chance *= 0.55
	if from.tricking():
		chance = 0.05
	var taken: bool = _rng.randf() < chance
	if taken:
		from.stun = _config.lost_stun
		from.rest = maxf(from.rest, _config.lost_stun)
		# Poked out to the road, where everybody may kick it once.
		owner = null
		kicker = null
		_came_back = true
		_last_team = p.team
		_combo(p.team, Move.STEAL)
		var way: Vector2 = Vector2(-p.attack(), _rng.randf_range(-0.8, 0.8)).normalized() * _rng.randf_range(3.0, 4.6)
		ball_speed = Vector3(way.x, 0.6, way.y)
	else:
		p.rest = _config.failed_tackle
		p.stun = _config.failed_tackle * 0.5
	tackled.emit(p, from, taken)


# --- Kicks ----------------------------------------------------------------------------

func _kick(p: MassaPlayer) -> void:
	var what: MassaPlayer.Want = p.want
	p.want = MassaPlayer.Want.NOTHING
	p.rest = _config.kick_rest
	_count_kick(p, what)
	p.had_ball = 0.0
	var from: Vector2 = Vector2(ball.x, ball.z)
	ball_curl = Vector2.ZERO
	if what == MassaPlayer.Want.SHOOT:
		_shoot(p, from)
	else:
		_pass(p, from)
	fire = what == MassaPlayer.Want.SHOOT and combo[p.team] >= _config.fire_from
	_passer = p if what == MassaPlayer.Want.PASS and mate_of(p) != null else null
	_lifter = null
	owner = null
	_dead = false
	_came_back = false
	p.near_for = 0.0
	kicker = p
	_since_kick = 0.0
	_last_team = p.team
	_lost_for = 0.0
	p.facing = Vector2(ball_speed.x, ball_speed.z).normalized()
	kicked.emit(p, what)


## Which move this kick is: hit in the air, after a pass of the friend, or a ball that came back.
func _count_kick(p: MassaPlayer, what: MassaPlayer.Want) -> void:
	if combo[1 - p.team] > 0:
		_end_combo()
	var loose: bool = owner == null
	if loose and what == MassaPlayer.Want.SHOOT and ball.y - ground_at(p.place.x) > _config.volley_from:
		_combo(p.team, Move.VOLLEY)
	elif _passer != null and _passer != p and _passer.team == p.team and (loose or p.had_ball < _config.one_two_seconds):
		_combo(p.team, Move.ONE_TWO)
	elif loose and _came_back and _last_team == p.team:
		_combo(p.team, Move.REBOUND)


## Curled into the chosen corner, or else straight to the side the defenders left open.
func _shoot(p: MassaPlayer, from: Vector2) -> void:
	var half: float = _config.goal_width * 0.5 - _config.inside_post
	var goal: Vector2 = Vector2(p.attack() * _config.half_length, 0.0)
	if absf(p.spin) > 0.3:
		goal.y = signf(p.spin) * half
	else:
		goal.y = _open_corner(p, from, half)
	var power: float = power_to(p, goal)
	var moves: int = mini(combo[p.team], _config.combo_most)
	var error: float = _skill(p, _config.rival_error, _config.your_error) * (1.0 + (1.0 - power) * _config.weak_error)
	error *= 1.0 - _config.combo_aims * moves
	goal.y += _rng.randfn(0.0, error) * minf(1.3, from.distance_to(goal) / 5.0)
	# A weak ball hardly leaves the ground.
	var height: float = lerpf(_config.shot_low, _config.shot_high, _rng.randf() * power)
	if power <= 0.45:
		height = _config.ball_radius
	if p.charge > _config.charge_too_much:
		height = _config.goal_height + (p.charge - _config.charge_too_much) * _config.too_much_height
	_send_curled(from, goal, _shot_pace(power, p.charge, p.spin) * (1.0 + _config.combo_speeds * moves) * _rng.randf_range(0.96, 1.03), height, p.spin)


func _shot_pace(power: float, charge: float, spin: float) -> float:
	return _config.shot_speed * power * lerpf(_config.tap_share, 1.0, clampf(charge, 0.0, 1.0)) * (_config.curl_speed if absf(spin) > 0.3 else 1.0)


## The ball leaves beside its goal, and the air brings it back.
func _send_curled(from: Vector2, goal: Vector2, fast: float, height: float, spin: float) -> void:
	if absf(spin) <= 0.3:
		_send(from, goal, fast, height)
		return
	var way: Vector2 = goal - from
	var seconds: float = maxf(0.05, way.length() / fast)
	var bend: float = minf(_config.curl_metres * minf(1.0, absf(spin)), 0.5 * _config.curl_push * seconds * seconds)
	var side: Vector2 = way.normalized().orthogonal()
	side *= signf(side.y) * signf(spin)
	_send(from, goal - side * bend, fast, height)
	ball_curl = side * 2.0 * bend / (seconds * seconds)


## The way the shot would take now, for the dotted line.
func preview(charge: float, spin: float) -> PackedVector3Array:
	var points: PackedVector3Array = []
	var half: float = _config.goal_width * 0.5 - _config.inside_post
	var goal: Vector2 = Vector2(you.attack() * _config.half_length, signf(spin) * half if absf(spin) > 0.3 else clampf(ball.z, -half, half) * 0.6)
	var kept: Array[Variant] = [ball, ball_speed, ball_curl]
	var over: float = maxf(0.0, charge - _config.charge_too_much)
	var height: float = 0.8 if over <= 0.0 else _config.goal_height + over * _config.too_much_height
	_send_curled(Vector2(ball.x, ball.z), goal, _shot_pace(power_to(you, goal), charge, spin), height, spin)
	for i: int in 60:
		ball_speed.y -= _config.gravity * 0.02
		ball_speed += Vector3(ball_curl.x, 0.0, ball_curl.y) * 0.02
		ball += ball_speed * 0.02
		ball.y = maxf(ball.y, ground_at(ball.x) + _config.ball_radius)
		points.append(ball)
		if absf(ball.x) > _config.half_length - _config.ball_radius:
			break
	ball = kept[0]
	ball_speed = kept[1]
	ball_curl = kept[2]
	return points


## How good a shot of this player would be now, from 0 to 1.
func shot_power(p: MassaPlayer) -> float:
	return power_to(p, Vector2(p.attack() * _config.half_length, clampf(ball.z, -1.0, 1.0)))


## Distance to the garage, angle of the strike, angle of the garage, and a ball that crosses.
func power_to(p: MassaPlayer, goal: Vector2) -> float:
	var from: Vector2 = Vector2(ball.x, ball.z)
	var shot: Vector2 = (goal - from).normalized()
	var power: float = lerpf(1.0, _config.far_share, clampf(inverse_lerp(_config.strong_until, _config.weak_from, from.distance_to(goal)), 0.0, 1.0))
	var strike: Vector2 = p.facing
	if p == _lifter:
		# Turned round under the ball while it was in the air.
		strike = shot
	elif p != owner and p.place.distance_to(from) > 0.15:
		strike = (p.place.direction_to(from) * 0.7 + p.facing * 0.3).normalized()
	power *= _worse(rad_to_deg(absf(strike.angle_to(shot))), _config.strike_good, _config.strike_bad, _config.strike_share)
	power *= _worse(rad_to_deg(absf(shot.angle_to(Vector2(p.attack(), 0.0)))), _config.garage_good, _config.garage_bad, _config.garage_share)
	var rolls: Vector2 = Vector2(ball_speed.x, ball_speed.z)
	if p != owner and p != _lifter and rolls.length() > 1.5:
		power *= lerpf(1.0, _config.cross_share, absf(rolls.normalized().cross(shot)))
	return maxf(_config.least_power, power)


func _worse(angle: float, good: float, bad: float, share: float) -> float:
	return lerpf(1.0, share, clampf(inverse_lerp(good, bad, angle), 0.0, 1.0))


func _open_corner(p: MassaPlayer, from: Vector2, half: float) -> float:
	var best: float = 0.0
	var most: float = -1.0
	for z: float in [-half, -half * 0.4, half * 0.4, half]:
		var goal: Vector2 = Vector2(p.attack() * _config.half_length, z)
		var free: float = 3.0
		for other: MassaPlayer in players:
			if other.team != p.team:
				free = minf(free, Geometry2D.get_closest_point_to_segment(other.place, from, goal).distance_to(other.place))
		free += 0.02 * absf(z) + _rng.randf() * 0.05
		if free > most:
			most = free
			best = z
	return best


func mate_of(p: MassaPlayer) -> MassaPlayer:
	for other: MassaPlayer in players:
		if other.team == p.team and other != p:
			return other
	return null


## The friend to whom the pass button would send the ball now, or null.
func pass_goes_to() -> MassaPlayer:
	if phase != Phase.PLAYING or you == null or not (owner == you or holder == you or owner == null and in_reach(you) and may_kick(you)):
		return null
	return mate_of(you)


## To the friend, a little ahead of the run. Alone: pushed far ahead, to run after it.
func _pass(p: MassaPlayer, from: Vector2) -> void:
	var mate: MassaPlayer = mate_of(p)
	if mate == null:
		_send(from, from + p.facing * 3.0, _config.push_speed, _config.ball_radius)
		return
	var goal: Vector2 = mate.place + mate.speed * 0.35
	goal.y = clampf(goal.y, _config.far_line + 0.3, _config.near_line - 0.3)
	var fast: float = clampf(from.distance_to(goal) * 2.0, _config.pass_speed_least, _config.pass_speed_most)
	# Over the edge of the pavement a pass must be lifted.
	var over: bool = absf(from.x) <= _config.kerb_at and absf(goal.x) > _config.kerb_at
	_send(from, goal, fast, _config.pass_lift if over else _config.ball_radius)
	if p == you and not alone:
		_take(mate)


## Gives the ball the speed that brings it to `goal`, at `height`.
func _send(from: Vector2, goal: Vector2, fast: float, height: float) -> void:
	var way: Vector2 = goal - from
	var seconds: float = maxf(0.05, way.length() / fast)
	# The air slows it down on the way: a little more speed at the start.
	var flat: Vector2 = way.normalized() * fast * (1.0 + _config.air * way.length() * 0.5)
	var up: float = 0.0
	if height > _config.ball_radius:
		up = (height + ground_at(goal.x) - ball.y) / seconds + 0.5 * _config.gravity * seconds
	ball_speed = Vector3(flat.x, up, flat.y)


# --- In front of the own garage -------------------------------------------------------

## The one who may use the hands: the keeper of the team, close to the garage.
func keeps(p: MassaPlayer) -> bool:
	return _keepers[p.team] == p and absf(p.place.x + p.attack() * _config.half_length) < _config.keeper_zone and absf(p.place.y) < _config.goal_width * 0.5 + 0.7


func keeper_of(team: int) -> MassaPlayer:
	return _keepers[team]


## The nearest to the garage keeps it, the other one plays. They change places on the way.
func _choose_keepers() -> void:
	for team: int in 2:
		var now: MassaPlayer = _keepers[team] if _keepers[team] in players else null
		for p: MassaPlayer in players:
			if p.team != team:
				continue
			if now == null or _from_garage(p) < _from_garage(now) - _config.change_places:
				now = p
		_keepers[team] = now


func _from_garage(p: MassaPlayer) -> float:
	return p.place.distance_to(Vector2(-p.attack() * _config.half_length, 0.0))


## Seconds until the ball passes this player on its way into the garage, and where. Never: x < 0.
func _shot_at(p: MassaPlayer) -> Vector3:
	var fast: float = -ball_speed.x * p.attack()
	var gap: float = (ball.x - p.place.x) * p.attack()
	if fast < 3.5 or gap < 0.0:
		return Vector3(-1.0, 0.0, 0.0)
	var to_kerb: float = (ball.x * p.attack() + _config.kerb_at) / fast
	if to_kerb > 0.0 and _under_kerb(_height_in(to_kerb)):
		return Vector3(-1.0, 0.0, 0.0)
	var goal: float = (gap + absf(p.place.x + p.attack() * _config.half_length)) / fast
	if absf(ball.z + ball_speed.z * goal) > _config.goal_width * 0.5 + 0.25:
		return Vector3(-1.0, 0.0, 0.0)
	var seconds: float = gap / fast
	return Vector3(seconds, ball.y + ball_speed.y * seconds - _config.gravity * 0.5 * seconds * seconds, ball.z + ball_speed.z * seconds)


## How high the ball will be after so many seconds over the road, with its bounces.
func _height_in(seconds: float) -> float:
	var high: float = ball.y
	var up: float = ball_speed.y
	for i: int in 5:
		var fall: float = (up + sqrt(maxf(0.0, up * up + 2.0 * _config.gravity * maxf(0.0, high - _config.ball_radius)))) / _config.gravity
		if seconds <= fall:
			return high + up * seconds - _config.gravity * 0.5 * seconds * seconds
		seconds -= fall
		high = _config.ball_radius
		up = (_config.gravity * fall - up) * _config.bounce
		if up < 0.7:
			break
	return _config.ball_radius


## A keeper sees the shot, and dives if it passes too far for the arms.
func _watch_garage(p: MassaPlayer, delta: float) -> void:
	var shot: Vector3 = _shot_at(p)
	if shot.x < 0.0 or holder != null or owner != null:
		p.shot_for = 0.0
		return
	p.shot_for += delta
	if p == you and not alone:
		return
	if p.diving() or p.rest > 0.0 or p.stun > 0.0 or not keeps(p) or p.shot_for < _reacts(p) or shot.x > _config.dive_before:
		return
	var side: float = shot.z - p.place.y
	if absf(side) > _config.arms * 0.8 and absf(side) < _config.dive_reach + 0.9:
		p.dive_pace = _config.dive_speed
		_leap(p, signf(side))


func _reacts(p: MassaPlayer) -> float:
	return _skill(p, _config.rival_reacts, _config.you_react)


func _save(p: MassaPlayer) -> bool:
	if not keeps(p) or -ball_speed.x * p.attack() < 3.0 or p.rest > 0.0:
		return false
	var before: float = (ball.x - p.place.x) * p.attack()
	if before > _config.hand + absf(ball_speed.x) / 60.0 or before < -_config.hand:
		return false
	var side: float = ball.z - p.place.y
	var high: float = _config.arms_height
	var long: float = (_config.your_dive_reach if p == you and not alone else _config.dive_reach) * (_config.fire_reach if fire else 1.0)
	if p.diving():
		side *= p.dive
		if side < -0.35 or side > long * minf(1.0, p.dive_for / _config.dive_opens) + _config.hand:
			return false
		if p.dive_for > _config.dive_opens * 2.2:
			high = 0.6
	elif absf(side) > _config.arms * (_config.fire_reach if fire else 1.0):
		return false
	if ball.y - ground_at(p.place.x) > high:
		return false
	var kept: bool = ball_speed.length() < _config.hold_speed
	fire = false
	ball_curl = Vector2.ZERO
	_last_team = p.team
	_since_kick = 9.0
	_came_back = true
	kicker = null
	_passer = null
	if kept:
		holder = p
		_hold_left = maxf(_config.hold_seconds, _config.dive_seconds - p.dive_for if p.diving() else 0.0)
		ball_speed = Vector3.ZERO
	else:
		var out: float = p.dive if p.diving() else (signf(side) if absf(side) > 0.05 else (1.0 if _rng.randf() < 0.5 else -1.0))
		ball_speed = Vector3(-ball_speed.x * _rng.randf_range(0.25, 0.45), _rng.randf_range(0.8, 2.6), out * _rng.randf_range(0.6, 2.4))
	saved.emit(p, kept)
	return true


## The keeper gets up with the ball, then puts it down at the feet.
func _hold(delta: float) -> void:
	_hold_left -= delta
	_lost_for = 0.0
	var reach: float = _config.dive_reach * 0.85 if holder.diving() else 0.0
	var hands: Vector3 = Vector3(holder.place.x + holder.attack() * 0.34, ground_at(holder.place.x) + (0.35 if holder.diving() else 1.0), holder.place.y + holder.dive * reach)
	if _hold_left > 0.0:
		ball = ball.lerp(hands, 1.0 - exp(-18.0 * delta))
		return
	holder.dive = 0.0
	_room_left = _config.room_seconds
	_own(holder)


# --- Thinking -----------------------------------------------------------------------

## Where the ball will be, every tenth of a second.
func _foresee() -> void:
	_path.clear()
	var at: Vector3 = ball
	var go: Vector3 = ball_speed
	var wall: float = _config.half_length - _config.ball_radius
	for i: int in PATH_POINTS:
		_path.append(at)
		go.y -= _config.gravity * PATH_STEP
		go -= go * go.length() * _config.air * PATH_STEP
		var was: float = at.x
		at += go * PATH_STEP
		if absf(was) <= _config.kerb_at and absf(at.x) > _config.kerb_at and _under_kerb(at.y):
			at.x = signf(at.x) * (_config.kerb_at - 0.02)
			go.x *= -_config.kerb_bounce
		var low: float = ground_at(at.x) + _config.ball_radius
		if at.y < low:
			at.y = low
			go.y = -go.y * _config.bounce if go.y < -1.2 else 0.0
			var along: Vector2 = Vector2(go.x, go.z).move_toward(Vector2.ZERO, _config.roll * PATH_STEP)
			go = Vector3(along.x, go.y, along.y)
		if absf(at.x) > wall:
			at.x = signf(at.x) * wall
			go.x *= -_config.wall_bounce


## Seconds until this player can reach the ball, and where. x is the time.
func _meeting(p: MassaPlayer) -> Vector3:
	var pace: float = _pace(p)
	for i: int in PATH_POINTS:
		var at: Vector3 = _path[i]
		var there: Vector2 = Vector2(at.x, at.z)
		if at.y < _config.reach_height and maxf(0.0, p.place.distance_to(there) - _config.reach * 0.6) <= pace * i * PATH_STEP:
			return Vector3(i * PATH_STEP, there.x, there.y)
	var end: Vector3 = _path[PATH_POINTS - 1]
	return Vector3(PATH_POINTS * PATH_STEP + p.place.distance_to(Vector2(end.x, end.z)) / pace, end.x, end.z)


## The buttons move whoever has the ball, else the one who plays and does not keep.
func _choose_you(delta: float, lean: Vector2) -> void:
	_switch_rest -= delta
	var mate: MassaPlayer = mate_of(you)
	if mate == null or alone:
		return
	# The garage is in danger: the keeper has the buttons.
	if you != _keepers[0] and (shot_comes() or danger() and you.place.distance_to(owner.place) > _config.lunge_reach):
		_take(_keepers[0])
		_switch_rest = _config.save_stays
		return
	if owner != null and owner.team == you.team:
		if owner != you:
			_take(owner)
		return
	# The only touch is used: now it is up to the friend.
	if used_touch(you) and _since_kick > 0.4 and _last_team == you.team:
		_take(mate)
		return
	if _switch_rest > 0.0 or lean.length() > 0.15 or you.want != MassaPlayer.Want.NOTHING:
		return
	if owner == null and (_last_team == you.team and _since_kick < 1.2 or used_touch(mate)):
		return
	if _keepers[you.team] == you and not (owner == null and _meeting(you).x + 0.3 < _meeting(mate).x):
		_take(mate)


func _take(p: MassaPlayer) -> void:
	you = p
	_switch_rest = 0.45


## With the ball, one may stay in the garage, or both go forward: by chance, more often when
## the ball is already far up.
func _plan() -> void:
	_plan_left = _config.plan_seconds
	for team: int in 2:
		var far: float = ball.x * (1.0 if team == 0 else -1.0)
		_both_out[team] = _rng.randf() < _config.both_out + (_config.both_out_far if far > 0.5 else 0.0)


func _think(p: MassaPlayer) -> void:
	# Surprised by a shot: a keeper needs a moment before moving.
	if keeps(p) and _shot_at(p).x >= 0.0 and p.shot_for < _reacts(p):
		p.wish = Vector2.ZERO
		return
	var goal: Vector2
	if p == owner:
		goal = _play_ball(p)
	elif owner != null and owner.team == p.team or holder != null and holder.team == p.team and holder != p:
		goal = _support(p)
	elif holder == p:
		goal = p.place
	elif owner == null and holder == null:
		goal = _chase(p)
	else:
		goal = _defend_place(p)
	var way: Vector2 = goal - p.place
	p.wish = way.normalized() * clampf(way.length() / 0.45, 0.0, 1.0) if way.length() > 0.08 else Vector2.ZERO


func _garage(p: MassaPlayer) -> Vector2:
	return Vector2(-p.attack() * (_config.half_length - _config.guard_depth), 0.0)


## A loose ball: only one of the two goes, the other keeps the garage or waits for a pass.
func _chase(p: MassaPlayer) -> Vector2:
	var mate: MassaPlayer = mate_of(p)
	var mine: Vector3 = _meeting(p)
	var there: Vector2 = Vector2(mine.y, mine.z)
	there.y = clampf(there.y, _config.far_line, _config.near_line)
	if keeps(p) and _shot_at(p).x >= 0.0:
		return _guard(p, _garage(p))
	var home: bool = at_home(p, there.x)
	var other: MassaPlayer = _nearest_opponent(there, p.team)
	if mate == null:
		if home:
			return there
		var first: bool = mine.x < _meeting(other).x + _config.duel_slack or used_touch(other) or _lost_for > 1.2
		return there if may_leave(p) and first and not used_touch(p) else _guard(p, _garage(p))
	if used_touch(p):
		return _guard(p, _garage(p)) if _keepers[p.team] == p else _support(p)
	var theirs: float = _meeting(mate).x
	if _keepers[p.team] == p:
		var mine_alone: bool = home and mine.x + 0.15 < _meeting(other).x or _came_back and used_touch(mate)
		return there if mine_alone else _guard(p, _garage(p))
	if home and theirs + 0.15 < mine.x:
		return _support(p)
	return there


## The others have the ball on their pavement: one goes to the kerb, the other stays in the garage.
func _defend_place(p: MassaPlayer) -> Vector2:
	if _keepers[p.team] == p:
		return _guard(p, _garage(p))
	var carrier: MassaPlayer = owner if owner != null else holder
	var at: Vector2 = Vector2(ball.x, ball.z)
	var free: MassaPlayer = mate_of(carrier)
	if absf(at.x) > _config.kerb_at + _config.presses_from and free != null:
		# Out of reach: in the way of a pass.
		return at.lerp(free.place, 0.65)
	var line: Vector2 = Vector2(-p.attack() * _config.half_length, 0.0)
	return at + at.direction_to(line) * (_config.room if _room_left > 0.0 or holder != null else 0.35)


## The friend has the ball: go to a free place on the road, or keep the garage.
func _support(p: MassaPlayer) -> Vector2:
	if _keepers[p.team] == p and not _both_out[p.team]:
		return _guard(p, _garage(p))
	var from: Vector2 = Vector2(ball.x, ball.z)
	var best: Vector2 = p.place
	var most: float = -99.0
	for x: float in [-1.0, 0.2, 1.3, 2.4]:
		for z: float in [_config.far_line + 1.2, -1.2, 0.6, _config.near_line - 0.8]:
			var at: Vector2 = Vector2(p.attack() * x, z)
			var value: float = 0.45 * x - 0.25 * at.distance_to(p.place) - 0.25 * absf(at.distance_to(from) - 3.5)
			value += minf(1.6, _nearest_opponent(at, p.team).place.distance_to(at)) + minf(1.0, _lane(from, at, p.team)) * 1.2
			if value > most:
				most = value
				best = at
	return best


## How far the nearest opponent stands from the line between two places.
func _lane(from: Vector2, to: Vector2, team: int) -> float:
	var free: float = 3.0
	for q: MassaPlayer in players:
		if q.team != team:
			free = minf(free, Geometry2D.get_closest_point_to_segment(q.place, from, to).distance_to(q.place))
	return free


## With the ball on the own pavement, or at a touch: shoot, pass, or trick the keeper first.
func _play_ball(p: MassaPlayer) -> Vector2:
	if p == you and not alone:
		return p.place
	var mate: MassaPlayer = mate_of(p)
	var edge: Vector2 = Vector2(-p.attack() * (_config.kerb_at + 0.4), 1.15 * sin(p.had_ball * _config.wander_speed + p.team * 2.0))
	if p.had_ball > _skill(p, _config.rival_waits) and p.want == MassaPlayer.Want.NOTHING and p.wind_left <= 0.0:
		var other: MassaPlayer = _nearest_opponent(p.place, p.team)
		var fooled: bool = _keepers[1 - p.team].stun > 0.0
		var near: bool = _dead or absf(p.place.x) < _config.kerb_at + 0.9
		if near and (fooled or _rng.randf() < _config.shoots_often and shot_power(p) > _config.shoots_from):
			_ask_shot(p)
		elif mate != null and _lane(p.place, mate.place, p.team) > 0.5 and _rng.randf() < _config.pass_share:
			p.ask(MassaPlayer.Want.PASS, 0.3)
		elif (near or other.place.distance_to(p.place) < 1.2) and _rng.randf() < _skill(p, _config.rival_tricks):
			if p.trick_rest > 0.0 or _rng.randf() < _config.lifts_often:
				_lift(p)
			else:
				_trick(p, Vector2.ZERO)
		elif p.had_ball > _config.patience:
			_ask_shot(p)
	return edge


func _ask_shot(p: MassaPlayer) -> void:
	var curl: float = 0.0
	if _rng.randf() < _skill(p, _config.rival_curls):
		curl = 1.0 if _open_corner(p, Vector2(ball.x, ball.z), 1.2) > 0.0 else -1.0
	var held: float = _rng.randf_range(0.8, 1.1)
	if p == owner and p.team == 1 and not alone:
		p.wind_left = _skill(p, _config.rival_winds)
		p.charge = held
		p.spin = curl
		winds_up.emit(p)
	else:
		p.ask(MassaPlayer.Want.SHOOT, 0.3, held, curl)


## Between the ball and the garage.
func _guard(p: MassaPlayer, own_goal: Vector2) -> Vector2:
	var half: float = _config.goal_width * 0.5
	if ball_speed.x * p.attack() < -5.0:
		# A shot is coming: where will it pass?
		if p.shot_for > _reacts(p):
			for at: Vector3 in _path:
				if (at.x - own_goal.x) * p.attack() <= 0.0:
					return Vector2(own_goal.x, clampf(at.z, -half, half))
	var line: Vector2 = Vector2(-p.attack() * _config.half_length, 0.0)
	var way: Vector2 = Vector2(ball.x, ball.z) - line
	var share: float = clampf(_config.guard_depth / maxf(0.3, absf(way.x)), 0.0, 1.0)
	return Vector2(own_goal.x, clampf(way.y * share, -half, half))
