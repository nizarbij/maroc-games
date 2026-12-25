class_name CardTable
extends Node3D
## A table on the big square of Marrakech at dusk, where Simo plays cards against the Haj. It knows
## the forty cards that fly over the table, the two players and the camera, but no rules: a game
## (RondaController, HezController) extends it and says what happens.
##
## `await` waits for a signal, here a timer, without stopping the game: a whole match reads like a
## recipe in `_play_match`.

signal card_chosen(card: int)

## CALLING: Simo names a suit, only in hez 2.
enum State { WAITING, SHOWING, YOURS, THEIRS, OVER, CALLING }

const YOU: int = 0
const RIVAL: int = 1

@export var config: CardTableConfig
@export_file("*.tscn") var home: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## A test makes the waiting times shorter: 1 is normal.
@export var pace: float = 1.0
@export var card_shader: ShaderMaterial

var state: State = State.WAITING

var _cards: Array[MeshInstance3D] = []
var _flights: Array[Tween] = []
## The cards of each player, as they are held.
var _held: Array[Array] = [[], []]
## Cards that are flying: the hands do not hold them yet, or any more.
var _flying: Dictionary[int, bool] = {}
var _picked: int = 1
var _length: int = 0
var _time: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
## 0 beside the table, 1 above it.
var _above: float = 0.0
## The card between the fingers of the other player, or -1.
var _carried: int = -1
var _over_since: float = 0.0

@onready var _simo: CardPlayer = $Simo
@onready var _haj: CardPlayer = $Haj
@onready var _camera: Camera3D = $Camera
@onready var _hud: CardHud = $Hud
@onready var _crowd: TopCrowd = $Crowd
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _square: AudioStreamPlayer = $SquareSound
@onready var _pack: Node3D = $Cards
@onready var _lamp: SpotLight3D = $LampTable


func _ready() -> void:
	config = Settings.tuned(config) as CardTableConfig
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	var shape: QuadMesh = QuadMesh.new()
	shape.size = config.card_size
	shape.material = card_shader
	for card: int in RondaMatch.CARDS:
		var body: MeshInstance3D = MeshInstance3D.new()
		body.mesh = shape
		body.set_instance_shader_parameter(&"cell", float(card))
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		_pack.add_child(body)
		_cards.append(body)
		_flights.append(null)
	_hud.play_pressed.connect(start)
	_hud.again_pressed.connect(func() -> void: start(_length))
	_hud.back_pressed.connect(_go_home)
	(_square.stream as AudioStreamOggVorbis).loop = true
	_square.volume_db = config.street_db
	_square.play()
	# Only the table and the people around it throw shadows: the rest of the square is far away.
	for place: String in ["Ground", "StallsNear", "StallsFar", "StallsBack", "Houses", "HousesBack", "Distance", "Walkers"]:
		for mesh: MeshInstance3D in get_node(place).find_children("*", "MeshInstance3D", true, false):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_view_from = config.title_from
	_view_at = config.title_at
	for who: int in 2:
		_player(who).rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))
	_set_rules(rng)
	_show_waiting()
	_place_camera(1.0)


# --- What a game of cards must say ----------------------------------------------------------

## Makes the object with the rules.
func _set_rules(_rng: RandomNumberGenerator) -> void:
	pass


## Before the game: both already hold cards, a few lie on the table.
func _show_waiting() -> void:
	pass


## A new match with so many points.
func _begin(_points: int) -> void:
	pass


## The whole match, up to `_finish`.
func _play_match() -> void:
	pass


## Another card of the hand is picked.
func _show_choice() -> void:
	pass


# --- The match ------------------------------------------------------------------------------

func start(points: int) -> void:
	if state != State.WAITING and state != State.OVER:
		return
	_length = points
	state = State.SHOWING
	_confetti.emitting = false
	_simo.calm_down()
	_haj.calm_down()
	_hud.show_game(points)
	_begin(points)
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	_play_match()


## Seconds of the game: they stop with the pause.
func _wait(seconds: float) -> void:
	await get_tree().create_timer(maxf(0.001, seconds * pace), false, true).timeout


## Plays a card of Simo's hand, if it is his turn.
func choose(place: int) -> void:
	if state == State.YOURS and place >= 0 and place < _held[YOU].size():
		state = State.SHOWING
		card_chosen.emit(_held[YOU][place])


## The backs are all the same: the card he plays changes places with the one next to his right
## hand, so that his arms never cross.
func _bring_near(card: int) -> void:
	var held: Array = _held[RIVAL]
	var other: int = held.back()
	var there: Transform3D = _cards[other].transform
	held[held.find(card)] = other
	held[-1] = card
	_put(other, _cards[card].transform)
	_put(card, there)


## The hand of the Haj takes the card, brings it as far as the arm goes, and lets it slide.
func _their_hand(card: int, to: Vector3) -> void:
	var from: Vector3 = _cards[card].position
	await _haj.move_hand(_hand_over(from), config.bends * 0.35, config.grab_seconds * pace, 0.05).finished
	_carried = card
	var until: Vector3 = Vector3(clampf(to.x, -0.24, 0.16), to.y, minf(to.z, config.lays_until))
	await _haj.move_hand(_hand_over(until), config.bends, config.carry_seconds * pace, 0.05).finished
	_carried = -1
	_haj.move_hand(_rest_hand(RIVAL, HandReach.RIGHT), 0.0, config.back_seconds * pace, 0.04)


## The right hand of the Haj with the finger tips on a place of the table.
func _hand_over(place: Vector3) -> Transform3D:
	var fingers: Vector2 = Vector2(place.x + 0.22, place.z + 1.05).normalized()
	var tips: Vector2 = Vector2(place.x, place.z) - fingers * config.hand_long
	return HandReach.lying(Vector3(tips.x, place.y + config.hand_high, tips.y), fingers, 0.2)


## Where a hand lies while its owner thinks.
func _rest_hand(who: int, side: int) -> Transform3D:
	var fingers: Vector2 = config.left_fingers if side == HandReach.LEFT else config.right_fingers
	return _seat(who) * HandReach.lying(config.left_wrist if side == HandReach.LEFT else config.right_wrist, fingers, config.fingers_down)


## The places of the config are those of the far side; Simo sits opposite.
static func _seat(who: int) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI if who == YOU else 0.0), Vector3.ZERO)


func _finish(won: bool) -> void:
	state = State.OVER
	_over_since = _time
	_simo.visible = true
	_simo.feel(&"cheer" if won else &"grief")
	_haj.feel(&"grief" if won else &"cheer")
	_view_from = config.end_from
	_view_at = config.end_at
	_camera.reset_physics_interpolation()
	var prize: int = config.prize_long if _length >= config.long_game else config.prize_short
	_hud.show_end(won, prize if won else 0)
	_crowd.excite(3.0)
	if won:
		Wallet.add(prize)
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won else RunController.State.GAME_OVER)


func _player(who: int) -> CardPlayer:
	return _simo if who == YOU else _haj


# --- Where the cards are ------------------------------------------------------------------

## A little disorder that is always the same for a card.
static func _untidy(card: int, most: float) -> float:
	return sin(card * 12.9898) * most


static func _flat(place: Vector3, turn: float, face_up: bool) -> Transform3D:
	var lying: Basis = Basis(Vector3.RIGHT, -PI * 0.5 if face_up else PI * 0.5)
	return Transform3D(Basis(Vector3.UP, turn) * lying, place)


func _deck_place(order: int) -> Transform3D:
	return _flat(config.deck_at + Vector3(0.0, config.card_thick * (order % RondaMatch.CARDS), 0.0), _untidy(order, 0.03), false).scaled_local(Vector3(config.deck_scale, config.deck_scale, 1.0))


## How wide Simo's hand may open: a narrow screen shows less.
func _widest() -> float:
	var screen: Vector2 = get_viewport().get_visible_rect().size
	var seen: float = 2.0 * absf(config.hand_at.z) * tan(deg_to_rad(_camera.fov * 0.5)) * screen.x / screen.y
	return minf(config.hand_width, seen - config.card_size.x * 2.0)


## The cards of a hand: Simo's in front of the camera, the others on the table. Many cards lie closer.
func _hand_place(who: int, i: int, count: int) -> Transform3D:
	var side: float = i - (count - 1) * 0.5
	# So that a full hand does not open further than one of three cards.
	var open: float = side * minf(1.0, 2.0 / maxf(1.0, count - 1.0))
	if who == YOU and state != State.WAITING and state != State.OVER:
		var up: float = config.lift if state == State.YOURS and i == _picked else 0.0
		var gap: float = minf(config.card_gap, _widest() / maxf(1.0, count - 1.0))
		var shift: Vector3 = Vector3(side * gap, config.hand_at.y + up - absf(open) * 0.008, config.hand_at.z + minf(0.004, 0.03 / count) * i)
		return _camera.global_transform * Transform3D(Basis(Vector3.BACK, -open * 0.07), shift)
	# The others lie face down before their owner.
	var near: float = minf(config.his_cards_gap, config.his_hand_width / maxf(1.0, count - 1.0))
	var place: Vector3 = config.his_cards_at + Vector3(-side * near, config.card_thick * i, absf(open) * 0.008)
	return _seat(who) * _flat(place, open * config.his_cards_open, false).scaled_local(Vector3(config.his_cards_scale, config.his_cards_scale, 1.0))


func _put(card: int, to: Transform3D) -> void:
	_cards[card].transform = to
	_cards[card].reset_physics_interpolation()


## Flies in a small curve. A card that already flies starts from where it is.
func _fly(card: int, to: Transform3D, seconds: float, delay: float, high: float) -> void:
	if _flights[card] != null:
		_flights[card].kill()
	var body: MeshInstance3D = _cards[card]
	var from: Transform3D = body.transform
	var turn_from: Quaternion = from.basis.get_rotation_quaternion()
	var turn_to: Quaternion = to.basis.get_rotation_quaternion()
	var size_from: Vector3 = from.basis.get_scale()
	var size_to: Vector3 = to.basis.get_scale()
	var flight: Tween = body.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	flight.tween_method(func(t: float) -> void:
		var place: Vector3 = from.origin.lerp(to.origin, t) + Vector3.UP * sin(t * PI) * high
		body.transform = Transform3D(Basis(turn_from.slerp(turn_to, t)).scaled_local(size_from.lerp(size_to, t)), place),
		0.0, 1.0, maxf(0.01, seconds * pace)).set_delay(delay * pace).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_flights[card] = flight


# --- Every step ---------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_time += delta
	_place_camera(minf(1.0, delta / config.view_seconds * 2.2))
	if _carried >= 0:
		var hand: Transform3D = _haj.right_hand()
		var tips: Vector3 = hand.origin + hand.basis.y * config.hand_long
		_cards[_carried].position = Vector3(tips.x, hand.origin.y - config.hand_high + 0.004, tips.z)
	for who: int in 2:
		var hand: Array = _held[who]
		for i: int in hand.size():
			var card: int = hand[i]
			if not _flying.has(card):
				var body: MeshInstance3D = _cards[card]
				body.transform = body.transform.interpolate_with(_hand_place(who, i, hand.size()), 0.35)


func _place_camera(share: float) -> void:
	var from: Vector3 = config.view_from
	var at: Vector3 = config.view_at
	var above: float = 0.0 if state == State.WAITING or state == State.OVER else 1.0
	if state == State.WAITING:
		from = config.title_from + Vector3(sin(_time * 0.16) * 0.22, 0.0, cos(_time * 0.16) * 0.15)
		at = config.title_at
	elif state == State.OVER:
		from = config.end_from + Vector3(sin(_time * 0.3) * 0.08, 0.0, 0.0)
		at = config.end_at
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_above = lerpf(_above, above, share)
	# From above Simo would hide his own cards.
	_simo.visible = state == State.OVER or _above < 0.5
	_camera.fov = lerpf(config.title_field_of_view, config.field_of_view, _above)
	_lamp.spot_angle = lerpf(config.lamp_wide, config.lamp_narrow, _above)
	_camera.look_at_from_position(_view_from, _view_at)


# --- Choosing -----------------------------------------------------------------------------

## Gold light around some cards, and a weaker one around others.
func _shine(lit: Array[int], half: Array[int] = []) -> void:
	for card: int in RondaMatch.CARDS:
		_cards[card].set_instance_shader_parameter(&"shine", 1.0 if card in lit else 0.3 if card in half else 0.0)


func _pick(place: int) -> void:
	if state == State.YOURS and place != _picked and place >= 0 and place < _held[YOU].size():
		_picked = place
		_show_choice()


## Which card of the hand is under the mouse or the finger: -1 for none.
func card_under(at: Vector2) -> int:
	for i: int in range(_held[YOU].size() - 1, -1, -1):
		if _is_under(_held[YOU][i], at, 1.6):
			return i
	return -1


## `longer`: the lower part of a card in the hand is outside the screen.
func _is_under(card: int, at: Vector2, longer: float = 1.0) -> bool:
	var half: Vector2 = config.card_size * 0.5
	var body: Transform3D = _cards[card].global_transform
	var outline: PackedVector2Array = []
	for corner: Vector2 in [Vector2(-half.x, -half.y * longer), Vector2(half.x, -half.y * longer), half, Vector2(-half.x, half.y)]:
		outline.append(_camera.unproject_position(body * Vector3(corner.x, corner.y, 0.0)))
	return Geometry2D.is_point_in_polygon(at, outline)


func _unhandled_input(event: InputEvent) -> void:
	if state == State.OVER:
		if event.is_action_pressed(&"shoot") and _time - _over_since > 1.0:
			start(_length)
	elif state == State.YOURS:
		_on_your_input(event)


## The mouse, the finger and the keys while it is Simo's turn.
func _on_your_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_pick(card_under((event as InputEventMouseMotion).position))
	elif event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
			var place: int = card_under(click.position)
			_pick(place)
			choose(place)
	elif event.is_action_pressed(&"move_left"):
		_step(-1)
	elif event.is_action_pressed(&"move_right"):
		_step(1)
	elif event.is_action_pressed(&"shoot"):
		choose(_picked)


func _step(way: int) -> void:
	_pick(clampi(_picked + way, 0, _held[YOU].size() - 1))


func _go_home() -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(home))
