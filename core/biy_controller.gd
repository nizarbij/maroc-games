class_name BiyController
extends Node3D
## The seventh round: marbles on the earth of a derb, Simo against Hamza. BiyMatch holds the rules
## and lets the marbles roll. This node asks it what happens and shows it: the marbles, the boys
## who kneel behind them, the camera.

signal shot_chosen(shot: BiyMatch.Shot)
## Everything lies still. Only sent while the scene is there: who leaves in the middle hears nothing.
signal stopped

enum State { WAITING, SHOWING, AIMING, CHARGING, THEIRS, ROLLING, OVER }

const YOU: int = BiyMatch.YOU
const RIVAL: int = BiyMatch.RIVAL
const LIGHT: Color = Color(1.0, 0.95, 0.82, 0.75)

@export var config: BiyConfig
@export_file("*.tscn") var home: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## A test makes the waiting times shorter: 1 is normal.
@export var pace: float = 1.0
@export var glass: ShaderMaterial
## How Simo and Hamza hold a marble.
@export var fingers: Array[FingerPose] = []

var game: BiyMatch
var state: State = State.WAITING

var _words: BiyWords
var _kind: BiyMatch.Kind = BiyMatch.Kind.CIRCLE
var _shape: SphereMesh
var _bodies: Dictionary[BiyMatch.Marble, MeshInstance3D] = {}
## The marble in the hand before it is played, or the first of the handful.
var _ready_one: BiyMatch.Marble
var _from: Vector2
## The middle of what Simo sees, how far he aims beside it, and where he stands at the circle.
var _base: float = 0.0
var _target: Vector2
var _far: float = 0.0
var _aim: float = 0.0
var _side: float = 0.0
var _looks_at: int = 0
var _charged: float = 0.0
var _shaken: float = 0.0
## How long an arrow key and the thumb have been held.
var _turning: float = 0.0
var _held_for: float = 0.0
## Two marbles were hit: so many seconds are left to say the word, and it was said.
var _call_left: float = 0.0
var _call_all: float = 0.0
var _called: bool = false
var _rolled: float = 0.0
var _rolls: bool = false
## How high the marble leaves the hand.
var _grip_high: float = 0.0
var _line: MeshInstance3D
var _homes: Array[Transform3D] = []
var _seats: Array[Transform3D] = []
var _crowd_homes: Array[Vector3] = []
var _time: float = 0.0
var _over_since: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
var _goal_from: Vector3
var _goal_at: Vector3
var _own_eyes: bool = false
var _own_view: float = 45.0

## Simo, Hamza, and Yassine who only looks.
@onready var _players: Array[CardPlayer] = [$Simo, $Hamza, $Yassine]
@onready var _camera: Camera3D = $Camera
@onready var _hud: BiyHud = $Hud
@onready var _crowd: TopCrowd = $Crowd
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _street: AudioStreamPlayer = $StreetSound


func _ready() -> void:
	config = Settings.tuned(config) as BiyConfig
	_words = _hud.words as BiyWords
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = BiyMatch.new(config, rng)
	_shape = SphereMesh.new()
	_shape.radius = config.radius
	_shape.height = config.radius * 2.0
	_shape.radial_segments = 28
	_shape.rings = 14
	_shape.material = glass
	glass.set_shader_parameter(&"radius", config.radius)
	_hud.play_pressed.connect(func(which: int) -> void: start(which as BiyMatch.Kind))
	_hud.again_pressed.connect(func() -> void: start(_kind))
	_hud.back_pressed.connect(_go_home)
	_hud.call_pressed.connect(call_out)
	(_street.stream as AudioStreamOggVorbis).loop = true
	_street.volume_db = config.street_db
	_street.play()
	for player: CardPlayer in _players:
		_homes.append(player.transform)
		_seats.append(player.transform)
		player.bend_from_hips(config.twist)
	for body: Node3D in _crowd.get_children():
		_crowd_homes.append(body.position)
	_all_go_home()
	_make_line()
	_show_waiting()
	_view_from = config.title_from
	_view_at = config.title_at
	_place_camera(1.0)


## Before the game some marbles already lie around the hole.
func _show_waiting() -> void:
	_show_ground(BiyMatch.Kind.HOLE)
	game.start(BiyMatch.Kind.HOLE, YOU)
	for i: int in game.handful.size():
		game.handful[i].place = Vector2.from_angle(i * 2.1 + 0.4) * (0.12 + 0.05 * i)
	_take_bodies()
	game.handful[0].place = Vector2(0.2, 0.3)


## The hole and the line to throw from, or level ground with the circle on it.
func _show_ground(kind: BiyMatch.Kind) -> void:
	($Pit as Node3D).visible = kind == BiyMatch.Kind.HOLE
	($Level as Node3D).visible = kind != BiyMatch.Kind.HOLE
	($Ring as Node3D).visible = kind == BiyMatch.Kind.CIRCLE
	($RowLines as Node3D).visible = kind == BiyMatch.Kind.ROW
	var line: Node3D = $Line
	line.visible = kind != BiyMatch.Kind.CHASE
	line.position.z = (config.hole_line if kind == BiyMatch.Kind.HOLE else config.line) - 0.03
	line.scale = Vector3.ONE if kind == BiyMatch.Kind.HOLE else Vector3(1.7, 1.0, 1.8)


# --- The game -------------------------------------------------------------------------------

func start(kind: BiyMatch.Kind) -> void:
	if state != State.WAITING and state != State.OVER:
		return
	_kind = kind
	state = State.SHOWING
	_confetti.emitting = false
	for player: CardPlayer in _players:
		player.calm_down()
	_show_ground(kind)
	game.start(kind, YOU)
	_take_bodies()
	_hud.show_game(0)
	_show_score()
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	_play_match()


func _play_match() -> void:
	while game.winner == BiyMatch.NOBODY:
		var who: int = game.turn
		_side = 0.0
		_looks_at = 0
		if who == YOU:
			await _your_turn()
		else:
			await _their_turn()
	_finish()


## Seconds of the game: they stop with the pause.
func _wait(seconds: float) -> void:
	await get_tree().create_timer(maxf(0.001, seconds * pace), false, true).timeout


func _your_turn() -> void:
	_all_go_home()
	_get_ready(YOU)
	_look_for_target()
	_see_own(true)
	_hud.say(_words.biy_line if game.opening else _words.biy_turn, true)
	state = State.AIMING
	var shot: BiyMatch.Shot = await shot_chosen
	state = State.ROLLING
	_line.visible = false
	_hud.hide_force()
	_hud.say("", true)
	await _show_shot(YOU, shot)


func _their_turn() -> void:
	state = State.THEIRS
	_hud.say(_words.biy_waits, false)
	_all_go_home()
	var shot: BiyMatch.Shot = game.choose()
	_side = shot.side
	_get_ready(RIVAL)
	_kneel(RIVAL, _from, shot.angle)
	_see_him(shot.angle)
	var hand: Transform3D = _hand_at(RIVAL, _from, shot.angle, 0.0)
	_close_fingers(RIVAL)
	_players[RIVAL].move_hand(hand, _bend_for(RIVAL, hand), config.kneel_seconds * pace, 0.03)
	await _wait(lerpf(config.thinks_least, config.thinks_most, randf()))
	state = State.ROLLING
	await _show_shot(RIVAL, shot)


## The marble comes out of the pocket and lies ready where the shot starts.
func _get_ready(who: int) -> void:
	_from = game.start_place(_side)
	if game.kind == BiyMatch.Kind.HOLE:
		_ready_one = null
		($Line as Node3D).position.z = signf(_from.y) * (absf(_from.y) - 0.03)
	elif game.shooters[who] == null:
		_ready_one = BiyMatch.Marble.new()
		_ready_one.look = 2 if who == YOU else 6
		_ready_one.radius = game.shooter_radius()
		_ready_one.place = _from
	else:
		_ready_one = null
	_take_bodies()


## The thumb flicks, everything rolls, and the rules say who wins what.
func _show_shot(who: int, shot: BiyMatch.Shot) -> void:
	var player: CardPlayer = _players[who]
	var ready_look: int = _ready_one.look if _ready_one != null else -1
	var whole_hand: bool = game.kind == BiyMatch.Kind.HOLE
	var flick: Transform3D = _hand_at(who, _from, shot.angle, config.throw_ahead if whole_hand else 0.0)
	player.set_fingers(fingers[who].open if whole_hand else fingers[who].flick, config.flick_speed)
	player.move_hand(flick, player.bent(), config.flick_seconds * pace, 0.0)
	_called = false
	_call_left = 0.0
	_call_all = 0.0
	_grip_high = config.cup_high if whole_hand else config.grip_high
	_ready_one = null
	game.shoot(shot)
	if ready_look >= 0:
		game.shooters[who].look = ready_look
	_take_bodies()
	_rolled = 0.0
	_rolls = true
	await stopped
	await _wait(config.after_shot)
	_hud.offer_call("", 0.0)
	var opening: bool = game.opening
	var out: BiyMatch.Outcome = game.settle(_called if who == YOU else not _called)
	_tell(out)
	for i: int in out.won.size():
		_give(out.won[i], out.winner, 0.05 * i)
	_show_score()
	player.set_fingers(fingers[who].open, config.close_speed)
	await _wait(config.toast_seconds if not out.won.is_empty() or out.again or opening else config.after_shot)
	if (out.round_over or out.begins != BiyMatch.NOBODY) and game.winner == BiyMatch.NOBODY:
		_hud.toast(_words.biy_new_round if out.round_over else _words.biy_you_begin if out.begins == YOU else _words.biy_he_begins, 0, game.turn == YOU)
		_take_bodies()
		await _wait(config.toast_seconds)


func _tell(out: BiyMatch.Outcome) -> void:
	var yours: bool = out.who == YOU
	var line: String = ""
	if out.off_line >= 0.0:
		_hud.toast(_words.biy_line_far % roundi(out.off_line * 100.0), 0, yours)
		return
	match game.kind:
		BiyMatch.Kind.HOLE:
			var called: String = _words.biy_none if out.fell == 0 else (_words.biy_even if out.again else _words.biy_odd) % out.fell
			line = called + "  " + (_words.biy_all_yours if out.winner == YOU else _words.biy_all_his)
		BiyMatch.Kind.CIRCLE, BiyMatch.Kind.ROW:
			if out.stuck:
				line = _words.biy_stuck if yours else _words.biy_he_stuck
			elif out.dead:
				line = _words.biy_mour if yours else _words.biy_mour_you
			elif out.refused:
				line = _words.biy_he_refuses if yours else _words.biy_you_refuse
			elif not out.won.is_empty():
				line = (_words.biy_won_some if yours else _words.biy_lost_some) % out.won.size()
			elif yours:
				line = _words.biy_missed
		BiyMatch.Kind.CHASE:
			if not out.won.is_empty():
				line = _words.biy_touched if yours else _words.biy_was_touched
			elif yours:
				line = _words.biy_missed
	if line != "":
		_hud.toast(line, 0, out.winner == YOU or (out.winner == BiyMatch.NOBODY and out.again and yours))
	_crowd.excite(1.0 if not out.won.is_empty() else 0.2)


func _show_score() -> void:
	_hud.show_score(game.owned, [0, 0])


func _finish() -> void:
	state = State.OVER
	_over_since = _time
	_all_go_home()
	_own_eyes = false
	_players[YOU].show_head(true)
	var won: bool = game.winner == YOU
	var even: bool = game.winner == BiyMatch.DRAW
	for who: int in 2:
		if not even:
			_players[who].feel(&"cheer" if game.winner == who else &"grief")
	var prize: int = config.prizes[_kind] if won else 0
	_hud.show_result(won, even, prize)
	_crowd.excite(3.0)
	if won:
		Wallet.add(prize)
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won or even else RunController.State.GAME_OVER)


# --- The marbles ----------------------------------------------------------------------------

## Every marble of the game has a body, and no other.
func _take_bodies() -> void:
	var all: Array[BiyMatch.Marble] = game.rolling()
	if _ready_one != null:
		all.append(_ready_one)
	for one: BiyMatch.Marble in _bodies.keys():
		if one not in all:
			_bodies[one].queue_free()
			_bodies.erase(one)
	for one: BiyMatch.Marble in all:
		if one not in _bodies:
			var body: MeshInstance3D = MeshInstance3D.new()
			body.mesh = _shape
			body.scale = Vector3.ONE * (one.radius / config.radius)
			$Marbles.add_child(body)
			body.set_instance_shader_parameter(&"look", float(one.look))
			body.basis = Basis.from_euler(Vector3(one.look * 1.3, one.look * 2.1 + _bodies.size(), _bodies.size() * 0.9)).scaled(Vector3.ONE * (one.radius / config.radius))
			body.position = _lying(one)
			body.reset_physics_interpolation()
			_bodies[one] = body


func _lying(one: BiyMatch.Marble) -> Vector3:
	var high: float = one.radius
	if one.in_hole:
		high += -config.hole_deep + 0.010 + one.place.length() * 0.4
	return Vector3(one.place.x, high, one.place.y)


## The bodies follow the rules, and turn as they roll.
func _follow() -> void:
	for one: BiyMatch.Marble in _bodies:
		var body: MeshInstance3D = _bodies[one]
		var to: Vector3 = _lying(one)
		if one.in_hole:
			to = body.position.lerp(to, 0.35)
		elif _rolls and (one in game.handful or one == game.shooters[game.turn]):
			# It leaves the hand a little above the ground, and falls.
			var rises: float = config.throw_rises if one in game.handful else 0.0
			to.y = maxf(to.y, _grip_high + rises * _rolled - 4.9 * _rolled * _rolled)
		elif not _rolls and state != State.WAITING and _in_hand(one):
			to = _grip(one)
		var way: Vector3 = to - body.position
		var far: float = Vector2(way.x, way.z).length()
		if far > 0.00001:
			var size: float = one.radius / config.radius
			body.basis = (Basis(Vector3(way.z, 0.0, -way.x).normalized(), far / one.radius) * body.basis).orthonormalized().scaled(Vector3.ONE * size)
		body.position = to


## The marble between the thumb and the finger, or one of the handful, until it is let go.
func _in_hand(one: BiyMatch.Marble) -> bool:
	if state not in [State.AIMING, State.CHARGING, State.THEIRS]:
		return false
	return one == _ready_one or one in game.handful or (_ready_one == null and one == game.shooters[game.turn])


func _grip(one: BiyMatch.Marble) -> Vector3:
	var who: int = game.turn
	var hand: Transform3D = _players[who].right_hand()
	if one in game.handful:
		var i: int = game.handful.find(one)
		return hand * (config.cup_at + Vector3((i % 2) * 2 - 1, (i / 2) * 2 - 1, 0.0) * config.radius * 0.98)
	return hand * fingers[who].marble


## A won marble goes to the one who won it.
func _give(one: BiyMatch.Marble, who: int, delay: float) -> void:
	var body: MeshInstance3D = _bodies[one]
	_bodies.erase(one)
	var from: Vector3 = body.position
	var to: Vector3 = _seats[who] * Vector3(-0.12, 0.30, 0.22)
	var flight: Tween = body.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	flight.tween_method(func(t: float) -> void: body.position = from.lerp(to, t) + Vector3.UP * sin(t * PI) * 0.15,
		0.0, 1.0, maxf(0.01, config.take_seconds * pace)).set_delay((0.25 + delay) * pace).set_trans(Tween.TRANS_SINE)
	flight.tween_callback(body.queue_free)


# --- Where they kneel -----------------------------------------------------------------------

func _all_go_home() -> void:
	for who: int in _players.size():
		_sit(who, _homes[who])
	for i: int in _crowd_homes.size():
		(_crowd.get_child(i) as Node3D).position = _crowd_homes[i]


func _sit(who: int, seat: Transform3D) -> void:
	_seats[who] = seat
	_players[who].transform = seat
	_players[who].reset_physics_interpolation()
	_players[who].rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))
	_players[who].set_lean(0.0)


## Behind the marble, looking the way it will go. Who is in the way moves aside: the camera is
## somewhere else at that moment.
func _kneel(who: int, at: Vector2, angle: float) -> void:
	var way: Vector2 = Vector2.from_angle(angle)
	# His right hand is before the marble: the body is a little to the left of it.
	var place: Vector2 = at - way * (config.behind_own if who == YOU else config.behind) + way.rotated(-PI * 0.5) * config.beside
	var seat: Transform3D = Transform3D(Basis(Vector3.UP, atan2(way.x, way.y)), Vector3(place.x, 0.0, place.y))
	for other: int in _players.size():
		if other != who:
			var there: Transform3D = _homes[other]
			there.origin = _aside(there.origin, seat.origin)
			_sit(other, there)
	for i: int in _crowd_homes.size():
		(_crowd.get_child(i) as Node3D).position = _aside(_crowd_homes[i], seat.origin)
	_seats[who] = seat
	_players[who].transform = seat
	_players[who].reset_physics_interpolation()
	_players[who].rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))


func _aside(place: Vector3, seat: Vector3) -> Vector3:
	var away: Vector3 = Vector3(place.x - seat.x, 0.0, place.z - seat.z)
	if away.length() >= config.room:
		return place
	if away.length() < 0.05:
		away = Vector3(place.z, 0.0, -place.x)
	return Vector3(seat.x, place.y, seat.z) + away.normalized() * config.room


func _rest_hand(who: int, side: int) -> Transform3D:
	var mirror: float = 1.0 if side == HandReach.LEFT else -1.0
	return _seats[who] * HandReach.lying(config.knee_wrist * Vector3(mirror, 1.0, 1.0), Vector2(-0.25 * mirror, 1.0).normalized(), 0.35)


## The right hand so that the marble in it is above its place on the ground: a fist that stands on
## its edge, or, for the handful, a hollow hand turned up. `ahead`: moved so far along the way.
func _hand_at(who: int, at: Vector2, angle: float, ahead: float) -> Transform3D:
	var way: Vector3 = Vector3(cos(angle), 0.0, sin(angle))
	var whole_hand: bool = game.kind == BiyMatch.Kind.HOLE
	var roll: float = deg_to_rad(config.cup_roll if whole_hand else config.grip_roll)
	var left: Vector3 = Vector3.UP.cross(way)
	var down: float = config.cup_down if whole_hand else config.grip_down
	var hand: Basis = HandReach.frame(way + Vector3.DOWN * down, left * cos(roll) + Vector3.UP * sin(roll))
	var held: Vector3 = config.cup_at if whole_hand else fingers[who].marble
	var place: Vector3 = Vector3(at.x, config.cup_high if whole_hand else config.grip_high, at.y) + way * ahead
	return Transform3D(hand, place - hand * held)


func _close_fingers(who: int) -> void:
	_players[who].set_fingers(fingers[who].cup if game.kind == BiyMatch.Kind.HOLE else fingers[who].ready, config.close_speed)


func _bend_for(who: int, hand: Transform3D) -> float:
	return _players[who].lean_to(hand.origin, 0.0, config.lean_own if who == YOU else config.lean_most)


# --- Aiming ---------------------------------------------------------------------------------

## Simo turns to the best marble, or to the next one.
func _look_for_target() -> void:
	_from = game.start_place(_side)
	var all: Array[Vector2] = game.targets(_from)
	_target = all[_looks_at % all.size()]
	var to: Vector2 = _target - _from
	_base = to.angle()
	_far = to.length()
	# Nobody finds the right way by himself.
	_aim = config.starts_beside * (1.0 if randf() < 0.5 else -1.0) * randf_range(0.6, 1.0)
	if _ready_one != null:
		_ready_one.place = _from
	_kneel(YOU, _from, _base)
	_close_fingers(YOU)
	_players[YOU].put_hand(_hand_at(YOU, _from, way(), 0.0))


func next_target() -> void:
	if state == State.AIMING and game.with_line() and not game.opening:
		_looks_at += 1
		_look_for_target()
		_see_own(false)


## Along the line, before the marble is played from there.
func walk_along(metres: float) -> void:
	if state == State.AIMING and game.with_line() and not game.opening and game.from_line():
		_side = clampf(_side + metres, -config.side_most, config.side_most)
		var before: float = _aim
		_look_for_target()
		_aim = before
		_see_own(false)


## Two marbles were hit: "halal" for Simo, "haram" against Hamza.
func call_out() -> void:
	if _call_left > 0.0:
		_called = true
		_call_left = 0.0
		_hud.offer_call("", 0.0)
		_hud.toast(_words.biy_halal if game.turn == YOU else _words.biy_haram, 0, true)


## `degrees` beside the middle of the picture.
func aim(degrees: float) -> void:
	_aim = clampf(degrees, -config.turn_most, config.turn_most)


## The way the marble would go now, with the trembling of the thumb.
func way() -> float:
	return _base + deg_to_rad(_aim + _shaken)


func begin_charge() -> void:
	if state == State.AIMING:
		state = State.CHARGING
		_charged = 0.0
		_held_for = 0.0


func let_go() -> void:
	if state == State.CHARGING:
		state = State.SHOWING
		var shot: BiyMatch.Shot = BiyMatch.Shot.new()
		shot.side = _side
		shot.angle = way()
		shot.force = maxf(0.05, force())
		shot_chosen.emit(shot)


func force() -> float:
	return pingpong(_charged / config.charge_seconds, 1.0)


## A line of light on the ground, thinner far away.
func _make_line() -> void:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.0045, 0, 0), Vector3(0.0045, 0, 0), Vector3(0.0015, 0, 1), Vector3(-0.0045, 0, 0), Vector3(0.0015, 0, 1), Vector3(-0.0015, 0, 1)])
	arrays[Mesh.ARRAY_COLOR] = PackedColorArray([Color.WHITE, Color.WHITE, Color(1, 1, 1, 0), Color.WHITE, Color(1, 1, 1, 0), Color(1, 1, 1, 0)])
	var shape: ArrayMesh = ArrayMesh.new()
	shape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var paint: StandardMaterial3D = StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.vertex_color_use_as_albedo = true
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	_line = MeshInstance3D.new()
	_line.mesh = shape
	_line.material_override = paint
	_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_line.visible = false
	add_child(_line)


func _show_aim() -> void:
	var angle: float = way()
	_line.visible = true
	_line.transform = Transform3D(Basis(Vector3.UP, atan2(cos(angle), sin(angle))).scaled_local(Vector3(1.0, 1.0, config.aim_long)), Vector3(_from.x, 0.005, _from.y) + Vector3(cos(angle), 0.0, sin(angle)) * config.radius * 1.5)
	_line.reset_physics_interpolation()
	(_line.material_override as StandardMaterial3D).albedo_color = LIGHT
	# The handful swings back; for a flick only the thumb works.
	var back: float = -config.throw_back * force() if state == State.CHARGING and game.kind == BiyMatch.Kind.HOLE else 0.0
	var hand: Transform3D = _hand_at(YOU, _from, angle, back)
	_players[YOU].put_hand(_players[YOU].right_hand().interpolate_with(hand, 0.35))
	_players[YOU].set_lean(lerpf(_players[YOU].bent(), _bend_for(YOU, hand), 0.25))
	if state == State.CHARGING:
		_hud.show_force(_camera.unproject_position(Vector3(_from.x, 0.0, _from.y)), force(), game.good_force(_from, _target), true)


# --- Every step -----------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_time += delta
	if state == State.AIMING:
		var turn: float = Input.get_axis(&"move_left", &"move_right")
		_turning = _turning + delta if turn != 0.0 else 0.0
		if turn != 0.0:
			aim(_aim + turn * lerpf(config.turn_slow, config.turn_fast, minf(1.0, _turning / config.turn_grows)) * delta)
		var walk: float = Input.get_axis(&"move_down", &"move_up")
		if walk != 0.0:
			walk_along(walk * config.side_speed * delta)
	if state == State.CHARGING:
		_charged += delta
		_held_for += delta
	var shake: float = config.sway
	if state == State.CHARGING:
		shake = lerpf(config.sway, config.tremble, force()) + config.tires * minf(_held_for, 4.0)
	_shaken = shake * (0.62 * sin(_time * 3.1) + 0.38 * sin(_time * 7.3 + 1.0))
	if state == State.AIMING or state == State.CHARGING:
		_show_aim()
	if _rolls:
		_rolled += delta
		_watch_for_two(delta)
		_rolls = game.step(delta) and _rolled < config.longest_roll
		if not _rolls:
			stopped.emit()
	_follow()
	_place_camera(minf(1.0, delta / config.view_seconds * 3.0))


## The second marble of the rows was hit: a short time to say the word.
func _watch_for_two(delta: float) -> void:
	if game.kind != BiyMatch.Kind.ROW or game.opening:
		return
	if _call_all == 0.0 and game.hits_now() > 1:
		_call_all = randf_range(config.call_least, config.call_most)
		_call_left = _call_all
	elif _call_left > 0.0:
		_call_left = maxf(0.0, _call_left - delta)
	if _call_left > 0.0:
		_hud.offer_call(_words.biy_halal if game.turn == YOU else _words.biy_haram, _call_left / _call_all)
	elif _call_all > 0.0:
		_hud.offer_call("", 0.0)


## Through the eyes of Simo.
func _see_own(cut: bool) -> void:
	var ahead: Vector3 = Vector3(cos(_base), 0.0, sin(_base))
	var marble: Vector3 = Vector3(_from.x, 0.0, _from.y)
	_goal_from = marble - ahead * config.own_back + Vector3.UP * config.own_high
	# The hand at the lower edge of the picture and the target near the upper one.
	var near: float = atan2(config.own_high, config.own_back)
	var far: float = atan2(config.own_high, config.own_back + _far + (config.rows_apart if game.with_line() else 0.0))
	_goal_at = marble + ahead * (config.own_high / tan((near + far) * 0.5) - config.own_back)
	_own_view = clampf(rad_to_deg(near - far) * config.own_margin, config.own_view_least, config.own_view_most)
	_camera.fov = _own_view
	_own_eyes = true
	if cut:
		_cut()


## Hamza from the side, and the marble he wants, from where nobody kneels.
func _see_him(angle: float) -> void:
	var ahead: Vector3 = Vector3(cos(angle), 0.0, sin(angle))
	var middle: Vector3 = Vector3(_from.x, 0.0, _from.y) + ahead * config.his_ahead
	var side: Vector3 = Vector3(-ahead.z, 0.0, ahead.x)
	var best: float = -1.0
	for sign: float in [1.0, -1.0]:
		var from: Vector3 = middle + (side * sign + ahead * 0.35) * config.his_far + Vector3.UP * config.his_high
		var free: float = 3.0
		for other: CardPlayer in [_players[YOU], _players[2]]:
			free = minf(free, Vector2(other.position.x - from.x, other.position.z - from.z).length())
		for other: Node3D in _crowd.get_children():
			free = minf(free, Vector2(other.position.x - from.x, other.position.z - from.z).length())
		if free > best:
			best = free
			_goal_from = from
	_goal_at = middle + Vector3.UP * 0.10 - ahead * 0.08
	_own_eyes = false
	_cut()


func _cut() -> void:
	_view_from = _goal_from
	_view_at = _goal_at
	_players[YOU].show_head(not _own_eyes)
	_camera.fov = _own_view if _own_eyes else config.title_field_of_view
	_camera.look_at_from_position(_view_from, _view_at)
	_camera.reset_physics_interpolation()


func _place_camera(share: float) -> void:
	if state == State.WAITING:
		_goal_from = config.title_from + Vector3(sin(_time * 0.16) * 0.14, 0.0, cos(_time * 0.16) * 0.12)
		_goal_at = config.title_at
		_camera.fov = config.title_field_of_view
	elif state == State.OVER:
		_goal_from = config.end_from + Vector3(sin(_time * 0.3) * 0.08, 0.0, 0.0)
		_goal_at = config.end_at
		_camera.fov = config.title_field_of_view
	_view_from = _view_from.lerp(_goal_from, share)
	_view_at = _view_at.lerp(_goal_at, share)
	_camera.look_at_from_position(_view_from, _view_at)


## The place of the ground under the mouse or the finger.
func ground_under(at: Vector2) -> Vector2:
	var from: Vector3 = _camera.project_ray_origin(at)
	var ray: Vector3 = _camera.project_ray_normal(at)
	if ray.y > -0.01:
		return Vector2(from.x + ray.x * 9.0, from.z + ray.z * 9.0)
	var hit: Vector3 = from - ray * (from.y / ray.y)
	return Vector2(hit.x, hit.z)


func _aim_at(screen: Vector2) -> void:
	var to: Vector2 = ground_under(screen) - _from
	if to.length() > config.radius * 3.0:
		aim(rad_to_deg(wrapf(to.angle() - _base, -PI, PI)))


func _unhandled_input(event: InputEvent) -> void:
	if state == State.OVER:
		if event.is_action_pressed(&"shoot") and _time - _over_since > 1.0:
			start(_kind)
		return
	if _call_left > 0.0 and (event.is_action_pressed(&"special") or event.is_action_pressed(&"shoot")):
		call_out()
		return
	if state != State.AIMING and state != State.CHARGING:
		return
	if event is InputEventMouseMotion:
		if state == State.AIMING:
			_aim_at((event as InputEventMouseMotion).position)
	elif event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		if click.button_index == MOUSE_BUTTON_LEFT and click.pressed and state == State.AIMING:
			_aim_at(click.position)
			begin_charge()
		elif click.button_index == MOUSE_BUTTON_LEFT and not click.pressed:
			let_go()
		elif click.button_index == MOUSE_BUTTON_RIGHT and click.pressed:
			next_target()
	elif event.is_action_pressed(&"special"):
		next_target()
	elif event.is_action_pressed(&"shoot"):
		begin_charge()
	elif event.is_action_released(&"shoot"):
		let_go()


func _go_home() -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(home))
