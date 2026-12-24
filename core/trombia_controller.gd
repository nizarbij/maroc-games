class_name TrombiaController
extends Node3D
## The second round: two tops on a roof of the old medina. TopMatch holds the rules; this node
## gives it the button, then moves the players, the tops, the strings and the camera.

const COILS: int = 11
const YOU: int = TopMatch.Who.PLAYER
const RIVAL: int = TopMatch.Who.RIVAL

@export var config: TopConfig
@export_file("*.tscn") var home: String
@export_file("*.tscn") var next_round: String
## Each game has its own luck. A test sets the seed.
@export var luck: int = 0
@export var kids_every: float = 7.0

var game: TopMatch

var _words: TopWords
var _held: bool = false
## The button must be let go once before it counts, so that "play" does not wind the string.
var _armed: bool = false
var _finger: bool = false
var _finger_new: bool = false
var _finger_from: Vector2 = Vector2.ZERO
var _finger_lean: Vector2 = Vector2.ZERO
var _coil_heard: int = 0
var _kids_left: float = 0.0
var _warned: bool = false
var _shake: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
var _string_ends: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _time: float = 0.0
var _fallen: Array[bool] = [true, true]

@onready var _players: Array[TopPlayer] = [$Simo, $Hamza]
@onready var _tops: Array[Node3D] = [$TopSimo, $TopHamza]
@onready var _strings: Array[TopString] = [$StringSimo, $StringHamza]
@onready var _coils: Array[Node3D] = [$TopSimo.find_child("String", true, false), $TopHamza.find_child("String", true, false)]
@onready var _hand_top: Node3D = $Camera/HandTop
@onready var _hand_coils: Node3D = $Camera/HandTop.find_child("String", true, false)
@onready var _camera: Camera3D = $Camera
@onready var _hud: TrombiaHud = $TrombiaHud
@onready var _sounds: TopSounds = $Sounds
@onready var _crowd: TopCrowd = $Crowd
@onready var _broken: Array[BrokenTop] = [$BrokenSimo, $BrokenHamza]
@onready var _chips: GPUParticles3D = $Chips
@onready var _confetti: GPUParticles3D = $Confetti


func _ready() -> void:
	_words = _hud.words
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = TopMatch.new(config, rng)
	game.phase_changed.connect(_on_phase)
	game.slipped.connect(_on_slipped)
	game.thrown.connect(_on_thrown)
	game.knocked.connect(_on_knocked)
	game.game_won.connect(_on_game_won)
	game.smashed.connect(_on_smashed)
	_hud.play_pressed.connect(start)
	_hud.back_pressed.connect(_go_to.bind(home))
	_hud.next_pressed.connect(_go_to.bind(next_round))
	_hud.pause_pressed.connect(_toggle_pause)
	_hand_top.position = config.hand_top_at
	_hand_top.scale = Vector3.ONE * config.hand_top_scale
	_camera.fov = config.field_of_view
	_view_from = config.title_from
	_view_at = config.title_at
	_show_waiting()


func _show_waiting() -> void:
	_hand_top.visible = false
	_players[YOU].act(&"act", 0.0)
	for i: int in 2:
		_show_coils(_coils[i], 1.0)
	_place_camera(1.0)


func start() -> void:
	if game.phase != TopMatch.Phase.WAITING and game.phase != TopMatch.Phase.MATCH_OVER:
		return
	_armed = false
	_confetti.emitting = false
	_hud.show_game()
	_sounds.play(_sounds.start, -5.0)
	_sounds.set_music(true)
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	game.start()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause"):
		_toggle_pause()
	elif event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event
		if touch.index == 0:
			_finger = touch.pressed
			_finger_new = _finger_new or touch.pressed
			_finger_from = touch.position
			_finger_lean = Vector2.ZERO
	elif event is InputEventScreenDrag and (event as InputEventScreenDrag).index == 0:
		_finger_lean = (((event as InputEventScreenDrag).position - _finger_from) / config.finger_pixels).limit_length(1.0)
	elif event.is_action_pressed(&"jump") and (game.phase == TopMatch.Phase.WAITING or game.phase == TopMatch.Phase.MATCH_OVER):
		start()


func _physics_process(delta: float) -> void:
	var held: bool = _finger or Input.is_action_pressed(&"jump") or Input.is_action_pressed(&"special")
	var pressed: bool = _finger_new or Input.is_action_just_pressed(&"jump") or Input.is_action_just_pressed(&"special")
	_finger_new = false
	if not held:
		_armed = true
	step(delta, held and _armed, pressed and _armed, _lean())


## One step of the round, with the wishes of the player. Tests call this directly.
func step(delta: float, held: bool, pressed: bool, lean: Vector2) -> void:
	_time += delta
	_held = held
	game.tick(delta, held, pressed, lean)
	match game.phase:
		TopMatch.Phase.WINDING:
			_show_winding()
		TopMatch.Phase.PULLING:
			_hud.show_needle(game.needle, config.needle_gold)
		TopMatch.Phase.AIMING:
			if game.last_winner == TopMatch.Who.PLAYER:
				_hud.show_needle(game.needle, config.needle_gold)
		TopMatch.Phase.SMASHED:
			_sounds.turn(game.last_winner, game.tops[game.last_winner].spin)
		TopMatch.Phase.SPINNING:
			_watch(delta)
	for i: int in 2:
		_show_top(i, delta)
	_place_camera(1.0 - exp(-delta / config.view_seconds * 2.5))


func _lean() -> Vector2:
	var lean: Vector2 = Input.get_vector(&"move_left", &"move_right", &"jump", &"slide")
	var stick: Vector2 = Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if stick.length() > 0.25:
		lean += stick
	return (lean + _finger_lean).limit_length(1.0)


func _on_phase(phase: TopMatch.Phase) -> void:
	match phase:
		TopMatch.Phase.WINDING:
			_coil_heard = 0
			_hand_top.visible = true
			_hud.show_points(game.points, config.games_to_win)
			for i: int in 2:
				_players[i].act(&"wind")
				_players[i].turn_to(Vector3.ZERO)
				_strings[i].vanish()
				_hud.show_spin(i, 0.0)
				_fallen[i] = true
				_tops[i].visible = true
				_broken[i].visible = false
			_hud.prompt(_words.top_wind)
			if game.game == 0:
				_sounds.speak(_words.rival_boast)
		TopMatch.Phase.PULLING:
			_players[YOU].set_pace(1.0)
			_hud.prompt(_words.top_pull, TrombiaHud.GOLD_COLOR)
		TopMatch.Phase.THROWING:
			_hand_top.visible = false
			_hud.hide_gauge()
			_hud.prompt("")
		TopMatch.Phase.SPINNING:
			_kids_left = kids_every * 0.5
			_warned = false
			_hud.prompt(_words.top_push)
			for i: int in 2:
				_players[i].act(&"watch", 0.35)
				_fallen[i] = false
			_sounds.knock(0.7)
		TopMatch.Phase.AIMING:
			_begin_smash()
		TopMatch.Phase.SMASHING:
			_hud.hide_gauge()
			_hud.prompt("")
		TopMatch.Phase.MATCH_OVER:
			_finish()


func _show_winding() -> void:
	var share: float = game.wound
	_hud.show_string(share, config.wind_good_from, config.wind_good_to)
	_players[YOU].set_pace(1.4 if _held else 0.0)
	_show_coils(_hand_coils, share)
	_hand_top.rotation.y = -share * COILS * TAU
	var turn: int = floori(share * COILS)
	if turn > _coil_heard:
		_sounds.play(_sounds.wind_turn, -8.0, 0.85 + 0.05 * turn)
		if share >= config.wind_good_from and (turn - 1.0) / COILS < config.wind_good_from:
			_sounds.speak(_words.top_release)
	_coil_heard = turn
	var ready_to_go: bool = share >= config.wind_good_from
	_hud.prompt(_words.top_release if ready_to_go else _words.top_wind, TrombiaHud.GOLD_COLOR if ready_to_go else TrombiaHud.CREAM)


func _show_coils(string: Node3D, share: float) -> void:
	for i: int in string.get_child_count():
		(string.get_child(i) as Node3D).visible = i < roundi(share * COILS)


func _on_slipped() -> void:
	_coil_heard = 0
	_hud.toast(_words.top_slipped, TrombiaHud.LOSS_COLOR)
	_sounds.speak(_words.top_slipped)
	_sounds.play(_sounds.string_pulled, -8.0, 0.7)


## The winner takes his top back, winds it, and aims at the fallen one.
func _begin_smash() -> void:
	var winner: int = game.last_winner
	var target: Vector2 = game.tops[game.loser()].place
	_sounds.turn(winner, 0.0)
	_strings[winner].vanish()
	_players[winner].act(&"wind", 0.3)
	_players[winner].turn_to(Vector3(target.x, 0.0, target.y))
	if winner == YOU:
		_hud.prompt(_words.smash_now, TrombiaHud.GOLD_COLOR)
		_sounds.speak(_words.smash_cry)
	else:
		_hud.toast(_words.rival_smash, TrombiaHud.LOSS_COLOR)
		_sounds.speak(_words.rival_smash)
	_crowd.excite(3.0)


func _on_smashed(broke: bool) -> void:
	var loser: int = game.loser()
	var winner: int = game.last_winner
	var place: Vector2 = game.tops[loser].place
	_shake = 1.0
	_chips.global_position = Vector3(place.x, 0.12, place.y)
	_chips.restart()
	_fallen[winner] = false
	_players[winner].act(&"cheer" if broke else &"watch", 0.35)
	_players[loser].act(&"grief", 0.3)
	_crowd.excite(3.2 if broke else 1.0)
	if not broke:
		_sounds.knock(1.6)
		_hud.toast(_words.smash_missed, TrombiaHud.CREAM)
		_sounds.speak(_words.smash_missed)
		return
	_shake = 2.2
	_sounds.play(_sounds.smash, 0.0)
	_tops[loser].visible = false
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = luck if luck != 0 else randi()
	_broken[loser].burst(_tops[loser].global_transform, rng)
	var mine: bool = winner == YOU
	_hud.toast(_words.smash_broke if mine else _words.rival_broke, TrombiaHud.GOLD_COLOR if mine else TrombiaHud.LOSS_COLOR)
	get_tree().create_timer(0.45, false, true).timeout.connect(_sounds.speak.bind(_words.smash_broke if mine else _words.rival_broke))


func _on_thrown() -> void:
	if game.phase == TopMatch.Phase.SMASHING:
		_players[game.last_winner].set_pace(1.0)
		_players[game.last_winner].act(&"cast", 0.08)
		get_tree().create_timer(config.release_seconds - 0.2, false, true).timeout.connect(_sounds.play.bind(_sounds.string_pulled, -3.0, 0.9))
		return
	for i: int in 2:
		_players[i].set_pace(1.0)
		_players[i].act(&"cast", 0.08)
	var good: bool = game.pulled >= 0.99
	_hud.toast(_words.top_perfect if good else _words.top_weak if game.pulled < 0.5 else "", TrombiaHud.GOLD_COLOR if good else TrombiaHud.LOSS_COLOR)
	get_tree().create_timer(config.release_seconds - 0.2, false, true).timeout.connect(_sounds.play.bind(_sounds.string_pulled, -3.0, 1.0))


func _on_knocked(place: Vector2, strength: float) -> void:
	_sounds.knock(strength)
	_shake = clampf(strength, 0.0, 1.0)
	_crowd.excite(0.5 + strength)
	_chips.global_position = Vector3(place.x, 0.12, place.y)
	_chips.restart()
	if game.tops[YOU].speed.length() > 0.1 and strength > 0.7:
		_hud.toast(_words.top_knock)
		_sounds.speak(_words.top_knock, false)


## Warnings, and the children who cheer the tops on.
func _watch(delta: float) -> void:
	var mine: SpinningTop = game.tops[YOU]
	for i: int in 2:
		_hud.show_spin(i, game.tops[i].spin)
		_sounds.turn(i, game.tops[i].spin)
	if mine.outside():
		_hud.prompt(_words.top_outside, TrombiaHud.LOSS_COLOR)
	elif mine.spin < TrombiaHud.WEAK:
		_hud.prompt(_words.top_tired, TrombiaHud.LOSS_COLOR)
		if not _warned:
			_warned = true
			_sounds.speak(_words.top_tired, false)
	else:
		_hud.prompt(_words.top_push)
	_kids_left -= delta
	if _kids_left <= 0.0:
		_kids_left = kids_every
		_crowd.excite(0.7)
		_sounds.speak(_words.top_kids, false)


func _on_game_won(side: TopMatch.Who) -> void:
	var won: bool = side == YOU
	_hud.prompt("")
	_hud.show_points(game.points, config.games_to_win)
	_hud.toast(_words.top_game_won if won else _words.top_game_lost, TrombiaHud.GAIN_COLOR if won else TrombiaHud.LOSS_COLOR)
	_sounds.speak(_words.top_game_won if won else _words.rival_win)
	_sounds.play(_sounds.game_won if won else _sounds.lost, -7.0)
	if won:
		Wallet.add(config.game_dirhams)
	_crowd.excite(2.2)
	_players[YOU].act(&"cheer" if won else &"grief", 0.3)
	_players[RIVAL].act(&"grief" if won else &"cheer", 0.3)


func _finish() -> void:
	var won: bool = game.last_winner == YOU
	for i: int in 2:
		_sounds.turn(i, 0.0)
	_hud.show_end(_words.top_won_title if won else _words.top_lost_title, _words.top_won if won else _words.top_lost, won)
	_sounds.set_music(false)
	_sounds.play(_sounds.won if won else _sounds.lost, -3.0)
	_sounds.speak(_words.top_won if won else _words.top_lost)
	_crowd.excite(3.0)
	if won:
		Wallet.add(config.match_dirhams)
		_confetti.global_position = _players[YOU].global_position + Vector3(0.4, 3.0, 0.2)
		_confetti.restart()
	_players[YOU].turn_to(_players[YOU].position + Vector3(0.35, 0.0, 1.0))
	EventBus.run_state_changed.emit(RunController.State.WIN if won else RunController.State.GAME_OVER)


## A top is in a hand, in the air, or on the tiles.
func _show_top(which: int, delta: float) -> void:
	var top: SpinningTop = game.tops[which]
	var shown: Node3D = _tops[which]
	var player: TopPlayer = _players[which]
	match game.phase:
		TopMatch.Phase.WAITING, TopMatch.Phase.WINDING, TopMatch.Phase.PULLING:
			_carry(shown, player.hand("Left"), which)
			_show_coils(_coils[which], game.wound if which == YOU else 1.0)
		TopMatch.Phase.THROWING:
			var landing: Vector2 = game.landing(which as TopMatch.Who)
			_fly(shown, which, Vector3(landing.x, 0.0, landing.y), config.flight_height)
		TopMatch.Phase.AIMING when which == game.last_winner:
			_carry(shown, player.hand("Left"), which)
			_show_coils(_coils[which], minf(1.0, game.phase_seconds() * 1.6))
		TopMatch.Phase.SMASHING when which == game.last_winner:
			var under: Vector2 = game.tops[game.loser()].place
			_fly(shown, which, Vector3(under.x, 0.12, under.y), config.smash_height)
		_:
			shown.position = Vector3(top.place.x, 0.0, top.place.y)
			var axis: Vector3 = Vector3(cos(top.cone), 0.0, sin(top.cone))
			shown.basis = Basis(axis, top.tilt) * Basis(Vector3.UP, top.turned)
			_show_coils(_coils[which], 0.0)
			# Nobody holds the string any more once the hands go up, for joy or on the head.
			if game.phase == TopMatch.Phase.SPINNING:
				_let_string_hang(which, delta)
			else:
				_strings[which].vanish()
			if not top.standing and not _fallen[which]:
				_fallen[which] = true
				_hud.show_spin(which, 0.0)
				_sounds.turn(which, 0.0)
				_sounds.play(_sounds.fall, -3.0)


func _carry(shown: Node3D, hand: Vector3, which: int) -> void:
	var forward: Vector3 = _players[which].global_basis.z
	shown.position = hand + forward * 0.10 + Vector3(0.0, -0.06, 0.0)
	shown.basis = Basis(forward.cross(Vector3.UP).normalized(), -0.35)


func _fly(shown: Node3D, which: int, landing: Vector3, height: float) -> void:
	var since: float = game.phase_seconds()
	var hand: Vector3 = _players[which].hand("Right")
	if since < config.release_seconds:
		_carry(shown, hand, which)
		_string_ends[which] = shown.position
		return
	var t: float = clampf((since - config.release_seconds) / (config.throw_seconds - config.release_seconds), 0.0, 1.0)
	var from: Vector3 = _string_ends[which]
	shown.position = from.lerp(landing, t) + Vector3.UP * sin(t * PI) * height
	shown.basis = Basis(Vector3.UP, t * 9.0) * Basis(Vector3.RIGHT, 0.3 * (1.0 - t))
	_show_coils(_coils[which], 1.0 - t * 1.3)
	_strings[which].stretch(hand, hand.lerp(shown.position, 0.5) + Vector3.UP * 0.06, shown.position + Vector3.UP * 0.14)
	if t > 0.9:
		_string_ends[which] = shown.position


## The empty string falls back and hangs from the hand.
func _let_string_hang(which: int, delta: float) -> void:
	var hand: Vector3 = _players[which].hand("Right")
	var rest: Vector3 = hand + Vector3(0.03 * sin(_time * 1.7 + which), -0.62, 0.04 * cos(_time * 1.3))
	_string_ends[which] = _string_ends[which].lerp(rest, 1.0 - exp(-7.0 * delta))
	_strings[which].stretch(hand, hand.lerp(_string_ends[which], 0.5) + Vector3(0.05, -0.05, 0.03), _string_ends[which])


func _place_camera(share: float) -> void:
	var from: Vector3 = config.title_from + Vector3(sin(_time * 0.13) * 0.5, 0.0, 0.0)
	var at: Vector3 = config.title_at + Vector3(sin(_time * 0.13 + 0.8) * 1.4, 0.0, 0.0)
	match game.phase:
		TopMatch.Phase.WINDING, TopMatch.Phase.PULLING:
			from = config.wind_from
			at = config.wind_at
		TopMatch.Phase.THROWING, TopMatch.Phase.SPINNING, TopMatch.Phase.GAME_OVER:
			var middle: Vector2 = (game.tops[YOU].place + game.tops[RIVAL].place) * 0.5 * config.follow
			var ahead: Vector3 = Vector3(middle.x, 0.0, middle.y) if game.phase != TopMatch.Phase.THROWING else Vector3.ZERO
			from = config.spin_from + ahead * 0.6
			at = config.spin_at + ahead
		TopMatch.Phase.AIMING, TopMatch.Phase.SMASHING, TopMatch.Phase.SMASHED:
			var under: Vector2 = game.tops[game.loser()].place
			from = Vector3(under.x, 0.0, under.y) + config.smash_from
			at = Vector3(under.x, 0.0, under.y) + config.smash_at
		TopMatch.Phase.MATCH_OVER:
			from = _players[YOU].position + config.end_from
			at = _players[YOU].position + config.end_at
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_shake = move_toward(_shake, 0.0, 0.07)
	var jolt: Vector3 = Vector3(sin(_time * 71.0), cos(_time * 83.0), 0.0) * _shake * config.shake
	_camera.look_at_from_position(_view_from + jolt, _view_at + jolt)


func _toggle_pause() -> void:
	if game.phase == TopMatch.Phase.WAITING or game.phase == TopMatch.Phase.MATCH_OVER:
		return
	get_tree().paused = not get_tree().paused
	_hud.show_pause(get_tree().paused)


func _go_to(place: String) -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(place))
