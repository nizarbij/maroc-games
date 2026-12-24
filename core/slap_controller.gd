class_name SlapController
extends Node3D
## The fifth round: Ta9 Rba9, stickers slapped over with the bare hand at the end of a derb.
## SlapMatch holds the rules. This node asks it what happens and shows it: the stickers, the
## three players around them, the camera. Simo is seen through his own eyes.

signal slapped(blow: SlapMatch.Blow)
signal laid

enum State { WAITING, CHOOSING, SHOWING, AIMING, CHARGING, THEIRS, OVER }

const YOU: int = 0
const NOT_YET: Color = Color(1.0, 0.55, 0.15, 0.9)
const WELL: Color = Color(0.35, 1.0, 0.45, 0.95)

@export var config: SlapConfig
@export_file("*.tscn") var home: String
@export_file("*.tscn") var shop: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## A test makes the waiting times shorter: 1 is normal.
@export var pace: float = 1.0
@export var sticker_shader: ShaderMaterial

var game: SlapMatch
var state: State = State.WAITING

var _words: SlapWords
## The stickers Simo may stake now, and how many of them he takes.
var _album: Array[SlapMatch.Sticker] = []
var _stake: int = 1
var _bodies: Dictionary[SlapMatch.Sticker, MeshInstance3D] = {}
var _flights: Dictionary[SlapMatch.Sticker, Tween] = {}
var _spare: Array[MeshInstance3D] = []
var _aim: Vector2 = Vector2.ZERO
var _gesture: SlapMatch.Gesture = SlapMatch.Gesture.FLAT
var _charged: float = 0.0
## The sweep of the hand while the force grows.
var _effect: Vector2 = Vector2.ZERO
var _pressed_at: Vector2 = Vector2.ZERO
var _arrow: MeshInstance3D
var _stopped: bool = false
var _time: float = 0.0
var _over_since: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
## 0 beside the players, 1 through the eyes of Simo.
var _inside: float = 0.0
var _shake: float = 0.0
## Where each of them kneels.
var _seats: Array[Transform3D] = []

@onready var _players: Array[CardPlayer] = [$Simo, $Hamza, $Yassine]
@onready var _camera: Camera3D = $Camera
@onready var _hud: SlapHud = $SlapHud
@onready var _crowd: TopCrowd = $Crowd
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _dust: GPUParticles3D = $Dust
@onready var _mark: MeshInstance3D = $Mark
@onready var _street: AudioStreamPlayer = $StreetSound
@onready var _slap_sound: AudioStreamPlayer = $SlapSound


func _ready() -> void:
	config = Settings.tuned(config) as SlapConfig
	_words = _hud.words
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = SlapMatch.new(config, rng)
	var shape: QuadMesh = QuadMesh.new()
	shape.size = Vector2.ONE * config.card_size
	shape.subdivide_width = 7
	shape.subdivide_depth = 7
	shape.material = sticker_shader
	for i: int in config.cards * SlapMatch.PLAYERS:
		var body: MeshInstance3D = MeshInstance3D.new()
		body.mesh = shape
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		$Stickers.add_child(body)
		_spare.append(body)
	_hud.play_pressed.connect(start)
	_hud.again_pressed.connect(start)
	_hud.lay_pressed.connect(lay)
	_hud.more_pressed.connect(func(step: int) -> void: stake(_stake + step))
	_hud.gesture_pressed.connect(change_gesture)
	_hud.stop_pressed.connect(stop)
	_hud.back_pressed.connect(_go_to.bind(home))
	_hud.shop_pressed.connect(_go_to.bind(shop))
	(_street.stream as AudioStreamOggVorbis).loop = true
	_street.volume_db = config.street_db
	_street.play()
	for player: CardPlayer in _players:
		_seats.append(player.transform)
		player.bend_from_hips(config.twist)
	for who: int in SlapMatch.PLAYERS:
		_players[who].rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))
	_view_from = config.title_from
	_view_at = config.title_at
	_mark.visible = false
	_make_arrow()
	_show_waiting()
	_place_camera(1.0)


## Before the game a pile already lies there.
func _show_waiting() -> void:
	game.deal()
	game.lay(3)
	_take_bodies()
	_put_all()


# --- The game -----------------------------------------------------------------------------

func start() -> void:
	if state != State.WAITING and state != State.OVER:
		return
	_confetti.emitting = false
	_stopped = false
	for who: int in SlapMatch.PLAYERS:
		_players[who].calm_down()
		_players[who].rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))
		_players[who].set_lean(config.lean_rest)
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	_play_match()


func _play_match() -> void:
	game.deal()
	_take_bodies()
	_put_all()
	_stake = 1
	_hud.show_game()
	_show_counts()
	_hud.show_turn(-1)
	state = State.SHOWING
	while not game.is_over() and not _stopped:
		if game.pile.is_empty():
			await _choose_stake()
			continue
		var who: int = game.who_plays()
		_hud.show_turn(who)
		if who == YOU:
			await _your_turn()
		else:
			await _their_turn(who)
	if not game.pile.is_empty():
		await _give_back()
	_finish()


## Seconds of the game: they stop with the pause.
func _wait(seconds: float) -> void:
	await get_tree().create_timer(maxf(0.001, seconds * pace), false, true).timeout


## Simo's upper stickers lie before him, the pictures up. He says how many everybody lays down.
func _choose_stake() -> void:
	_album.clear()
	var hand: Array = game.hands[YOU]
	for i: int in game.most_stake():
		_album.append(hand[hand.size() - 1 - i])
	for i: int in _album.size():
		_bend(_album[i], 0.0)
	_hud.show_turn(-1)
	_hud.show_pads(false)
	state = State.CHOOSING
	stake(_stake)
	await laid
	state = State.SHOWING
	_hud.hide_choice()
	for one: SlapMatch.Sticker in _album:
		_shine(one, 0.0)
	if _stopped:
		_put_away()
		await _wait(config.take_seconds)
		return
	var first: bool = game.piles_laid == 0
	game.lay(_stake)
	_put_away()
	var many: int = game.pile.size()
	for i: int in many:
		# The lowest one first.
		var one: SlapMatch.Sticker = game.pile[many - 1 - i]
		_fly(one, _lying(one), config.lay_seconds, config.lay_apart * i, 0.14)
		_bend(one, game.bow)
	_show_counts()
	await _wait(config.lay_seconds + config.lay_apart * many + 0.1)
	_hud.show_pads(true)
	_hud.show_gesture(_gesture == SlapMatch.Gesture.HOLLOW)
	if first:
		_hud.toast("%s %s" % [_words.slap_order, _hud.name_of(game.order[0])], game.order[0] == YOU)
		await _wait(config.order_seconds * 0.6)


## Simo's stickers that are not staked go back to the others.
func _put_away() -> void:
	var hand: Array = game.hands[YOU]
	for i: int in hand.size():
		if hand[i] in _album:
			_fly(hand[i], _own_place(YOU, i), config.take_seconds, 0.0, 0.05)


## How many stickers everybody lays on the next pile.
func stake(each: int) -> void:
	if state != State.CHOOSING:
		return
	_stake = clampi(each, 1, _album.size())
	for i: int in _album.size():
		_shine(_album[i], 1.0 if i < _stake else 0.0)
		_fly(_album[i], _album_place(i), 0.18, 0.0, 0.0)
	_hud.show_choice(_stake, _album.size())


func lay() -> void:
	if state == State.CHOOSING:
		laid.emit()


## The game stops before the pile is gone: everybody takes his own stickers back.
func _give_back() -> void:
	state = State.SHOWING
	game.give_back()
	for who: int in SlapMatch.PLAYERS:
		for i: int in game.count(who):
			var one: SlapMatch.Sticker = game.hands[who][i]
			_bend(one, 0.0)
			_fly(one, _own_place(who, i), config.take_seconds, 0.0, 0.05)
	_show_counts()
	await _wait(config.take_seconds + 0.2)


func _show_counts() -> void:
	_hud.show_score([game.count(0), game.count(1), game.count(2)])


func _your_turn() -> void:
	state = State.AIMING
	aim(_aim)
	_hud.show_gesture(_gesture == SlapMatch.Gesture.HOLLOW)
	_mark.visible = true
	var hit: SlapMatch.Blow = await slapped
	state = State.SHOWING
	_hud.hide_force()
	_mark.visible = false
	_arrow.visible = false
	_light_up(false)
	if _stopped:
		return
	await _show_slap(YOU, hit)


func _their_turn(who: int) -> void:
	state = State.THEIRS
	await _wait(lerpf(config.thinks_least, config.thinks_most, randf()))
	if _stopped:
		return
	await _show_slap(who, game.choose(who))


func change_gesture() -> void:
	if state == State.AIMING:
		_gesture = SlapMatch.Gesture.FLAT if _gesture == SlapMatch.Gesture.HOLLOW else SlapMatch.Gesture.HOLLOW
		_hud.show_gesture(_gesture == SlapMatch.Gesture.HOLLOW)


## Simo may stop at any moment. A slap that already comes down still counts.
func stop() -> void:
	if state == State.WAITING or state == State.OVER or _stopped:
		return
	_stopped = true
	if state == State.CHOOSING:
		laid.emit()
	elif state == State.AIMING or state == State.CHARGING:
		slapped.emit(null)


## The button goes down: the force grows, falls and grows again until it is let go.
func begin_charge() -> void:
	if state == State.AIMING:
		state = State.CHARGING
		_charged = 0.0
		_effect = Vector2.ZERO


func let_go() -> void:
	if state == State.CHARGING:
		state = State.SHOWING
		slapped.emit(SlapMatch.blow(_aim, _gesture, maxf(0.08, force()), _effect))


func force() -> float:
	return pingpong(_charged / config.charge_seconds, 1.0)


## The hand goes up, comes down, and the stickers fly.
func _show_slap(who: int, blow: SlapMatch.Blow) -> void:
	var at: Vector2 = blow.at
	var power: float = blow.force
	var player: CardPlayer = _players[who]
	player.set_hollow(_fingers(blow.gesture))
	var up: float = 0.4 if who == YOU else 1.0
	_come_near(who, at, config.raise_seconds * up)
	var high: Transform3D = _hand_at(who, at, lerpf(config.hover, config.raised, power), -0.35)
	await player.move_hand(high, _bend_for(who, high, at), config.raise_seconds * up * pace, 0.0).finished
	# On the pile, or on the ground beside it.
	var on_pile: float = config.thick * game.pile.size() if at.distance_to(game.pile_place) < config.card_size * 0.6 else 0.0
	var low: Transform3D = _hand_at(who, at, config.wrist_high + on_pile, 0.08)
	await player.move_hand(low, _bend_for(who, low, at), config.fall_seconds * pace, 0.0).finished
	_dust.position = Vector3(at.x, 0.01, at.y)
	_dust.restart()
	_slap_sound.play()
	_shake = power
	var done: Array[SlapMatch.Effect] = game.slap(blow)
	var won: Array[SlapMatch.Sticker] = []
	for effect: SlapMatch.Effect in done:
		if effect.turns == 1:
			won.append(effect.sticker)
	for i: int in done.size():
		_tumble(done[i], blow, i, won.size())
	# The hand sweeps on.
	var over: Transform3D = low.translated(Vector3(blow.effect.x, 0.0, blow.effect.y) * config.sweep)
	player.move_hand(over, _bend_for(who, over, at), config.after_slap * 0.5 * pace, 0.0)
	await _wait(config.after_slap * 0.5)
	player.move_hand(_rest_hand(who, HandReach.RIGHT), config.lean_rest, config.raise_seconds * 1.5 * pace, 0.05)
	_come_near(who, Vector2.INF, config.raise_seconds * 1.5)
	await _wait(config.flip_seconds)
	player.set_hollow(0.0)
	_tell(who, done, won)
	if not won.is_empty():
		await _wait(config.shown_seconds)
		var before: int = game.count(who) - won.size()
		for i: int in won.size():
			_shine(won[i], 0.0)
			_fly(won[i], _own_place(who, before + i), config.take_seconds, 0.05 * i, 0.12)
		_show_counts()
		await _wait(config.take_seconds + 0.05 * won.size())
	await _wait(config.after_slap)


func _tell(who: int, done: Array[SlapMatch.Effect], won: Array[SlapMatch.Sticker]) -> void:
	if won.size() >= 2:
		_hud.toast(_words.slap_many % won.size(), who == YOU)
	elif game.streak[who] >= 3:
		_hud.toast(_words.slap_gold, who == YOU)
	elif won.size() == 1:
		_hud.toast(_words.slap_mine, who == YOU)
	elif who == YOU:
		_hud.toast(_words.slap_too_much if not done.is_empty() and done[0].turns == 2 else _words.slap_stays, false)
	for one: SlapMatch.Sticker in won:
		_shine(one, 1.0)
	_crowd.excite(0.35 + 0.45 * mini(won.size(), 4) if not won.is_empty() else 0.15)


## Only the best earn: for each sticker more than they came with.
func prize() -> int:
	return maxi(0, game.count(YOU) - config.cards) * config.prize_each if YOU in game.best_players() else 0


func _finish() -> void:
	state = State.OVER
	_over_since = _time
	var best: Array[int] = game.best_players()
	var won: bool = YOU in best
	var alone: bool = best.size() == 1
	for who: int in SlapMatch.PLAYERS:
		_players[who].show_head(true)
		_players[who].feel(&"cheer" if who in best else &"grief")
	_hud.hide_force()
	var title: String = _words.slap_lost_title
	var reason: String = _words.slap_lost
	if won:
		title = _words.slap_won_title if alone else _words.slap_even_title
		reason = _words.slap_won if alone else _words.slap_even
	for who: int in SlapMatch.PLAYERS:
		reason += "%s%s %d" % ["\n" if who == 0 else "   ", _hud.name_of(who), game.count(who)]
	var earned: int = prize()
	_hud.show_end(title, reason, earned, won)
	_crowd.excite(3.0)
	if earned > 0:
		Wallet.add(earned)
	if won and alone:
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won else RunController.State.GAME_OVER)


# --- Where the stickers are ---------------------------------------------------------------

## Every sticker of the game has its body.
func _take_bodies() -> void:
	for flight: Tween in _flights.values():
		flight.kill()
	_flights.clear()
	_bodies.clear()
	var all: Array = game.hands[0] + game.hands[1] + game.hands[2] + game.pile
	for i: int in all.size():
		var one: SlapMatch.Sticker = all[i]
		var body: MeshInstance3D = _spare[i]
		_bodies[one] = body
		body.set_instance_shader_parameter(&"cell", float(one.picture))
		body.set_instance_shader_parameter(&"cover", 12.0 + one.kind)
		body.set_instance_shader_parameter(&"shine", 0.0)


## Everything lies where it belongs, at once.
func _put_all() -> void:
	for who: int in SlapMatch.PLAYERS:
		for i: int in game.count(who):
			_put(game.hands[who][i], _own_place(who, i))
			_bend(game.hands[who][i], 0.0)
	for one: SlapMatch.Sticker in game.pile:
		_put(one, _lying(one))
		_bend(one, game.bow)


func _body(one: SlapMatch.Sticker) -> MeshInstance3D:
	return _bodies[one]


func _shine(one: SlapMatch.Sticker, much: float) -> void:
	_body(one).set_instance_shader_parameter(&"shine", much)


## The raised edge, seen from the sticker itself. It keeps lying face down.
func _bend(one: SlapMatch.Sticker, much: float) -> void:
	var way: Vector2 = Vector2.from_angle(game.bow_way - one.turn)
	_body(one).set_instance_shader_parameter(&"bow", Vector3(way.x, way.y, much * config.bow_high))


static func _flat(place: Vector3, turn: float, face_up: bool) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, -turn) * Basis(Vector3.RIGHT, -PI * 0.5 if face_up else PI * 0.5), place)


## Its place in the pile, face down.
func _lying(one: SlapMatch.Sticker) -> Transform3D:
	var above: int = game.pile.size() - game.pile.find(one)
	return _flat(Vector3(one.place.x, config.thick * above, one.place.y), one.turn, false)


func _album_place(index: int) -> Transform3D:
	var place: Vector3 = Vector3((index - (_album.size() - 1) * 0.5) * config.album_gap, 0.003, config.album_z)
	if index < _stake:
		place += Vector3(0.0, 0.05, -0.03)
	return _flat(place, sin(index * 7.3) * 0.05, true)


## What everybody owns lies beside them, the pictures up.
func _own_place(who: int, at: int) -> Transform3D:
	var place: Vector3 = config.piles[who] + Vector3(sin(at * 5.1) * 0.010, config.thick * at, cos(at * 3.7) * 0.010)
	return _flat(place, sin(at * 2.9 + who) * 0.3, true)


func _put(one: SlapMatch.Sticker, to: Transform3D) -> void:
	_body(one).transform = to
	_body(one).reset_physics_interpolation()


func _new_flight(one: SlapMatch.Sticker) -> Tween:
	if one in _flights:
		_flights[one].kill()
	_flights[one] = _body(one).create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	return _flights[one]


func _fly(one: SlapMatch.Sticker, to: Transform3D, seconds: float, delay: float, high: float) -> void:
	var body: MeshInstance3D = _body(one)
	var from: Transform3D = body.transform
	_new_flight(one).tween_method(func(t: float) -> void:
		body.transform = Transform3D(Basis(from.basis.get_rotation_quaternion().slerp(to.basis.get_rotation_quaternion(), t)), from.origin.lerp(to.origin, t) + Vector3.UP * sin(t * PI) * high),
		0.0, 1.0, maxf(0.01, seconds * pace)).set_delay(delay * pace).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)


## The wind of the hand lifts a sticker: it turns over, goes round, or only jumps. `place` counts from the top of the pile, `many` fall beside it with their picture up.
func _tumble(effect: SlapMatch.Effect, blow: SlapMatch.Blow, place: int, many: int) -> void:
	var one: SlapMatch.Sticker = effect.sticker
	var body: MeshInstance3D = _body(one)
	var from: Transform3D = body.transform
	var away: Vector2 = Vector2(from.origin.x, from.origin.z) - blow.at
	away = Vector2.UP if away.length() < 0.02 else away.normalized()
	# They fly the way of the sweep.
	if blow.effect.length() > 0.3:
		away = (away * 0.4 + blow.effect).normalized()
	var to: Transform3D
	if effect.turns == 1:
		away = away.rotated((place - (many - 1) * 0.5) * minf(config.falls_apart, TAU * 0.8 / many))
		var falls: Vector2 = Vector2(from.origin.x, from.origin.z) + away * config.falls_far
		to = Transform3D(Basis.IDENTITY, Vector3(falls.x, 0.004 + config.thick * place, falls.y))
	else:
		to = _lying(one)
	# It turns like a wheel that rolls away from the hand.
	var axis: Vector3 = Vector3(away.y, 0.0, -away.x)
	var angle: float = effect.turns * PI
	if effect.turns == 1:
		to.basis = Basis(axis, angle) * from.basis
	var high: float = effect.felt * config.jump_high * (1.0 if effect.turns > 0 else 0.3)
	var rocks: float = effect.felt * 0.5 if effect.turns == 0 else 0.0
	_bend(one, 0.0 if effect.turns == 1 else game.bow)
	var seconds: float = config.flip_seconds * (0.6 + 0.5 * effect.felt) * pace
	_new_flight(one).tween_method(func(t: float) -> void:
		var turned: Basis = to.basis if effect.turns == 1 else Basis(from.basis.get_rotation_quaternion().slerp(to.basis.get_rotation_quaternion(), t))
		var roll: float = angle * (t - 1.0) + sin(t * PI) * rocks
		body.transform = Transform3D(Basis(axis, roll) * turned, from.origin.lerp(to.origin, t) + Vector3.UP * sin(t * PI) * high),
		0.0, 1.0, maxf(0.01, seconds))


# --- The hands ----------------------------------------------------------------------------

func _rest_hand(who: int, side: int) -> Transform3D:
	var mirror: float = 1.0 if side == HandReach.LEFT else -1.0
	var wrist: Vector3 = config.knee_wrist * Vector3(mirror, 1.0, 1.0) * config.sizes[who]
	return _seats[who] * HandReach.lying(wrist, Vector2(-0.25 * mirror, 1.0).normalized(), 0.35)


## The right hand with the middle of its palm over a place of the ground.
func _hand_at(who: int, at: Vector2, high: float, down: float) -> Transform3D:
	var shoulder: Vector3 = _seats[who] * Vector3(-0.17, 0.0, 0.05)
	var fingers: Vector2 = (at - Vector2(shoulder.x, shoulder.z)).normalized()
	var wrist: Vector2 = at - fingers * config.palm * config.sizes[who]
	return HandReach.lying(Vector3(wrist.x, high, wrist.y), fingers, down)


## A hollow hand closes the fingers, a flat one opens them.
func _fingers(gesture: SlapMatch.Gesture) -> float:
	return config.hollow if gesture == SlapMatch.Gesture.HOLLOW else config.open_hand


func _step(who: int, at: Vector2) -> Vector3:
	if at == Vector2.INF:
		return Vector3.ZERO
	var way: Vector3 = Vector3(at.x, 0.0, at.y) - _seats[who].origin
	return way.normalized() * clampf(way.length() - config.easy_reach * config.sizes[who], 0.0, config.follows_most)


## The body bends just as far as the hand needs to come there.
func _bend_for(who: int, hand: Transform3D, at: Vector2) -> float:
	var still: Vector3 = _seats[who].origin + _step(who, at) - _players[who].position
	return _players[who].lean_to(hand.origin - still, config.lean_rest, config.lean_own if who == YOU else config.lean_most)


## An arm is not that long: the body follows a little.
func _come_near(who: int, at: Vector2, seconds: float) -> void:
	var goal: Vector3 = _seats[who].origin + _step(who, at)
	var move: Tween = _players[who].create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	move.tween_property(_players[who], "position", goal, maxf(0.01, seconds * pace)).set_trans(Tween.TRANS_SINE)


# --- Every step ---------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_time += delta
	_place_camera(minf(1.0, delta / config.view_seconds * 2.2))
	if state == State.CHOOSING:
		return
	if state == State.AIMING:
		var way: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
		if way != Vector2.ZERO:
			aim(_aim + way * config.hand_speed * delta)
	if state == State.CHARGING:
		_charged += delta
		var sweep: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
		if sweep != Vector2.ZERO:
			_effect = _effect.move_toward(sweep, config.sweep_speed * delta)
	if state == State.AIMING or state == State.CHARGING:
		_show_aim()


## The palm will land there: on the pile or beside it, never far away.
func aim(at: Vector2) -> void:
	_aim = game.pile_place + (at - game.pile_place).limit_length(config.aim_far)


## An arrow on the ground shows the sweep.
func _make_arrow() -> void:
	var points: PackedVector3Array = []
	for p: Vector2 in [Vector2(-0.12, 0.0), Vector2(0.12, 0.0), Vector2(0.12, 0.62), Vector2(-0.12, 0.0), Vector2(0.12, 0.62), Vector2(-0.12, 0.62), Vector2(-0.30, 0.60), Vector2(0.30, 0.60), Vector2(0.0, 1.0)]:
		points.append(Vector3(p.x, 0.0, p.y))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	var shape: ArrayMesh = ArrayMesh.new()
	shape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_arrow = MeshInstance3D.new()
	_arrow.mesh = shape
	var paint: StandardMaterial3D = (_mark.material_override as StandardMaterial3D).duplicate()
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	paint.no_depth_test = true
	_arrow.material_override = paint
	_arrow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_arrow.visible = false
	add_child(_arrow)


func _show_arrow(works: bool) -> void:
	var long: float = _effect.length()
	_arrow.visible = state == State.CHARGING and long > 0.12
	if _arrow.visible:
		_arrow.transform = Transform3D(Basis(Vector3.UP, atan2(_effect.x, _effect.y)).scaled_local(Vector3(0.11, 1.0, 0.13 * long)), Vector3(_aim.x, 0.05, _aim.y))
		(_arrow.material_override as StandardMaterial3D).albedo_color = WELL if works else NOT_YET


func _show_aim() -> void:
	var good: Vector2 = game.good_force(_aim, _gesture, _effect)
	var works: bool = good.y > good.x
	_light_up(works)
	_show_arrow(works)
	_mark.position = Vector3(_aim.x, 0.006, _aim.y)
	var sure: float = clampf((good.y - good.x) * 2.6, 0.0, 1.0)
	(_mark.material_override as StandardMaterial3D).albedo_color = NOT_YET.lerp(WELL, sure)
	_mark.scale = Vector3.ONE * (1.0 if _gesture == SlapMatch.Gesture.FLAT else 0.72)
	# The hand waits a little behind, so that it does not hide the sticker.
	var up: float = force() if state == State.CHARGING else 0.0
	var behind: Vector2 = _aim + config.hand_waits * (1.0 - up * 0.35) - _effect * config.sweep * 0.5
	_come_near(YOU, _aim, 0.12)
	_players[YOU].set_hollow(_fingers(_gesture))
	var hand: Transform3D = _hand_at(YOU, behind, config.hover + up * (config.raised - config.hover), -0.1 - 0.3 * up)
	_players[YOU].put_hand(_players[YOU].right_hand().interpolate_with(hand, 0.35))
	_players[YOU].set_lean(lerpf(_players[YOU].bent(), _bend_for(YOU, hand, _aim), 0.25))
	if state == State.CHARGING:
		_hud.show_force(_camera.unproject_position(Vector3(_aim.x, 0.0, _aim.y)), force(), good if works else Vector2.ONE * game.best_force() + Vector2(-0.05, 0.05), works)


## The pile shines when a slap from here can turn it.
func _light_up(can: bool) -> void:
	for one: SlapMatch.Sticker in game.pile:
		_shine(one, 0.75 if can and one == game.pile[0] else 0.0)


func _place_camera(share: float) -> void:
	var from: Vector3 = config.view_from
	var at: Vector3 = config.view_at
	var inside: float = 0.0 if state == State.WAITING or state == State.OVER else 1.0
	if state == State.WAITING:
		from = config.title_from + Vector3(sin(_time * 0.16) * 0.18, 0.0, cos(_time * 0.16) * 0.12)
		at = config.title_at
	elif state == State.OVER:
		from = config.end_from + Vector3(sin(_time * 0.3) * 0.08, 0.0, 0.0)
		at = config.end_at
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_inside = lerpf(_inside, inside, share)
	_players[YOU].show_head(_inside < 0.6)
	_shake = move_toward(_shake, 0.0, 0.06)
	var jolt: Vector3 = Vector3(sin(_time * 71.0), cos(_time * 83.0), 0.0) * _shake * config.shake
	_camera.fov = lerpf(config.title_field_of_view, config.field_of_view, _inside)
	_camera.look_at_from_position(_view_from + jolt, _view_at + jolt)


## The place of the ground under the mouse or the finger.
func ground_under(at: Vector2) -> Vector2:
	var from: Vector3 = _camera.project_ray_origin(at)
	var way: Vector3 = _camera.project_ray_normal(at)
	if way.y > -0.01:
		return _aim
	var hit: Vector3 = from - way * (from.y / way.y)
	return Vector2(hit.x, hit.z)


func _album_under(at: Vector2) -> int:
	var ground: Vector2 = ground_under(at)
	for i: int in _album.size():
		var place: Vector3 = _album_place(i).origin
		if absf(ground.x - place.x) < config.album_gap * 0.5 and absf(ground.y - place.z) < config.album_gap * 0.5:
			return i
	return -1


func _unhandled_input(event: InputEvent) -> void:
	if state == State.OVER:
		if event.is_action_pressed(&"shoot") and _time - _over_since > 1.0:
			start()
	elif state == State.CHOOSING:
		_choosing_input(event)
	elif state == State.AIMING or state == State.CHARGING:
		_aiming_input(event)


func _choosing_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		var under: int = _album_under(click.position)
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT and under >= 0:
			stake(under + 1)
	elif event.is_action_pressed(&"move_left") or event.is_action_pressed(&"move_down"):
		stake(_stake - 1)
	elif event.is_action_pressed(&"move_right") or event.is_action_pressed(&"move_up"):
		stake(_stake + 1)
	elif event.is_action_pressed(&"shoot") or event.is_action_pressed(&"pass_ball") or event.is_action_pressed(&"ui_accept"):
		lay()


func _aiming_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var under: Vector2 = ground_under((event as InputEventMouseMotion).position)
		if state == State.AIMING:
			aim(under)
		else:
			_effect = ((under - _pressed_at) / config.sweep).limit_length(1.0)
	elif event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		if click.button_index == MOUSE_BUTTON_LEFT and click.pressed and state == State.AIMING:
			_pressed_at = ground_under(click.position)
			aim(_pressed_at)
			begin_charge()
		elif click.button_index == MOUSE_BUTTON_LEFT and not click.pressed:
			let_go()
		elif click.button_index == MOUSE_BUTTON_RIGHT and click.pressed:
			change_gesture()
	elif event.is_action_pressed(&"pass_ball") or event.is_action_pressed(&"trick"):
		change_gesture()
	elif event.is_action_pressed(&"shoot"):
		begin_charge()
	elif event.is_action_released(&"shoot"):
		let_go()


func _go_to(place: String) -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(place))
