class_name RondaController
extends Node3D
## The fourth round: ronda, the card game, on the big square of Marrakech at dusk. RondaMatch
## holds the rules. This node asks it what happens and shows it: the forty cards that fly over
## the table, the two players, the camera.
##
## `await` waits for a signal, here a timer, without stopping the game: the whole match reads
## like a recipe in `_play_match`.

signal card_chosen(card: int)

enum State { WAITING, SHOWING, YOURS, THEIRS, OVER }

const YOU: int = 0
const RIVAL: int = 1
const BACK_ROW: int = 40

@export var config: RondaConfig
@export_file("*.tscn") var home: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## A test makes the waiting times shorter: 1 is normal.
@export var pace: float = 1.0
@export var card_shader: ShaderMaterial

var game: RondaMatch
var state: State = State.WAITING

var _words: RondaWords
var _cards: Array[MeshInstance3D] = []
var _flights: Array[Tween] = []
## Where each card lies on the table: a card, or -1.
var _slots: Array[int] = []
## The three cards of each player, as they are held.
var _held: Array[Array] = [[], []]
## Cards that are flying: the hands do not hold them yet, or any more.
var _flying: Dictionary[int, bool] = {}
var _piles: Array[int] = [0, 0]
var _picked: int = 1
var _length: int = 21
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
@onready var _hud: RondaHud = $RondaHud
@onready var _crowd: TopCrowd = $Crowd
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _square: AudioStreamPlayer = $SquareSound
@onready var _pack: Node3D = $Cards
@onready var _lamp: SpotLight3D = $LampTable


func _ready() -> void:
	_words = _hud.words
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = RondaMatch.new(config, rng)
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
	_hud.pause_pressed.connect(_toggle_pause)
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
	_show_waiting()
	_place_camera(1.0)


## Before the game: both already hold cards, a few lie on the table.
func _show_waiting() -> void:
	_empty_table()
	for card: int in RondaMatch.CARDS:
		_put(card, _deck_place(card))
	_held = [[2, 15, 28], [6, 19, 32]]
	for card: int in [37, 11, 4, 23]:
		_put(card, _table_place(_take_slot(card), card))


# --- The match ----------------------------------------------------------------------------

func start(points: int) -> void:
	if state != State.WAITING and state != State.OVER:
		return
	_length = points
	state = State.SHOWING
	_confetti.emitting = false
	_simo.calm_down()
	_haj.calm_down()
	game.start(points)
	_hud.show_game(points)
	_hud.show_score(game.score, [0, 0])
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	_play_match()


func _play_match() -> void:
	while game.winner == RondaMatch.NOBODY:
		await _show_new_deal()
		while not game.deal_is_over():
			if game.hands_are_empty():
				game.deal_hands()
				await _show_hands()
				await _show_calls(game.announce())
			var who: int = game.turn
			var card: int = -1
			if who == YOU:
				card = await _your_card()
			else:
				card = await _their_card()
			state = State.SHOWING
			await _show_play(game.play(who, card))
		await _show_count()
		if game.winner == RondaMatch.NOBODY:
			game.new_deal()
	_finish()


## Seconds of the game: they stop with the pause.
func _wait(seconds: float) -> void:
	await get_tree().create_timer(maxf(0.001, seconds * pace), false, true).timeout


func _your_card() -> int:
	_picked = clampi(_picked, 0, _held[YOU].size() - 1)
	state = State.YOURS
	_hud.say(_words.ronda_turn, true)
	_show_choice()
	var card: int = await card_chosen
	_hud.say("", true)
	_shine([])
	return card


func _their_card() -> int:
	state = State.THEIRS
	_hud.say(_words.ronda_waits, false)
	await _wait(lerpf(config.thinks_least, config.thinks_most, randf()))
	_hud.say("", false)
	return game.choose(RIVAL)


## Plays a card of Simo's hand, if it is his turn.
func choose(place: int) -> void:
	if state == State.YOURS and place >= 0 and place < _held[YOU].size():
		state = State.SHOWING
		card_chosen.emit(_held[YOU][place])


func _show_new_deal() -> void:
	_empty_table()
	_held = [[], []]
	_piles = [0, 0]
	_hud.show_score(game.score, _piles)
	_shine([])
	for card: int in RondaMatch.CARDS:
		_fly(card, _deck_place(card), config.take_seconds, 0.004 * card, 0.10)
	await _wait(config.take_seconds + 0.3)
	for card: int in game.table:
		_fly(card, _table_place(_take_slot(card), card), config.deal_seconds, 0.0, 0.10)
		await _wait(config.deal_gap * 2.0)
	await _wait(config.deal_seconds)


func _show_hands() -> void:
	_held = [[], []]
	for i: int in 3:
		for who: int in [1 - game.dealer, game.dealer]:
			var card: int = game.hands[who][i]
			_held[who].append(card)
			_flying[card] = true
			_fly(card, _hand_place(who, i, 3), config.deal_seconds, 0.0, 0.12)
			await _wait(config.deal_gap)
	await _wait(config.deal_seconds)
	_flying.clear()


func _show_calls(calls: Array[Vector3i]) -> void:
	for call: Vector3i in calls:
		var line: String = _words.ronda_tringla if call.y == RondaMatch.Call.TRINGLA else _words.ronda_call
		_hud.toast("%s  %s" % [_name_of(call.x), line], call.z, call.x == YOU)
		_hud.show_score(game.score, _piles)
		_crowd.excite(0.6)
		await _wait(config.call_seconds)


func _show_play(done: RondaMatch.Play) -> void:
	var held: Array = _held[done.who]
	if done.who == RIVAL:
		_bring_near(done.card)
	held.erase(done.card)
	_flying[done.card] = true
	var all: Array[int] = [done.card]
	all.append_array(done.taken)
	all.append_array(done.stolen)
	var lands: Transform3D
	if not done.taken.is_empty():
		lands = _beside(_cards[done.taken[0]].transform, 0.045)
	elif not done.stolen.is_empty():
		lands = _table_place(2, done.card).translated(Vector3(0.0, 0.02, 0.0))
	else:
		lands = _table_place(_take_slot(done.card), done.card)
	if done.who == RIVAL:
		await _their_hand(done.card, lands.origin)
	_fly(done.card, lands, config.throw_seconds, 0.0, 0.07)
	await _wait(config.throw_seconds)
	_flying.erase(done.card)
	if done.takes():
		_shine(all)
		_tell(done)
		for i: int in done.stolen.size():
			_fly(done.stolen[i], _beside(lands, -0.05 * (i + 1)), config.throw_seconds, 0.0, 0.14)
		await _wait(config.shown_seconds + (config.call_seconds if done.points > 0 else 0.0))
		_shine([])
		for i: int in all.size():
			_free_slot(all[i])
			_fly(all[i], _pile_place(done.who, _piles[done.who] + i), config.take_seconds, 0.03 * i, 0.10)
		_piles[done.who] += all.size()
		_piles[1 - done.who] -= done.stolen.size()
		_hud.show_score(game.score, _piles)
		await _wait(config.take_seconds)
	await _wait(config.after_play)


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


func _tell(done: RondaMatch.Play) -> void:
	var line: String = ""
	if done.equals >= 2:
		line = [_words.ronda_hit, _words.ronda_five, _words.ronda_ten][mini(done.equals, 4) - 2]
	if done.missa:
		line = (line + "  " + _words.ronda_missa).strip_edges()
	if line == "":
		return
	_hud.toast(line, done.points, done.who == YOU)
	_hud.show_score(game.score, _piles)
	_crowd.excite(0.5 + 0.3 * done.points)


## The last one who took something gets the rest of the table, then everybody counts.
func _show_count() -> void:
	var rest: Array[int] = game.table.duplicate()
	var last: int = game.last_taker()
	var points: Array[int] = game.finish_deal()
	if last != RondaMatch.NOBODY:
		for i: int in rest.size():
			_fly(rest[i], _pile_place(last, _piles[last] + i), config.take_seconds, 0.05 * i, 0.10)
		_piles[last] += rest.size()
	await _wait(config.take_seconds + 0.4)
	_hud.show_score(game.score, _piles)
	_hud.show_count(_piles, points)
	await _wait(config.count_seconds)
	_hud.hide_count()


func _finish() -> void:
	var won: bool = game.winner == YOU
	state = State.OVER
	_over_since = _time
	_simo.visible = true
	_simo.feel(&"cheer" if won else &"grief")
	_haj.feel(&"grief" if won else &"cheer")
	_view_from = config.end_from
	_view_at = config.end_at
	_camera.reset_physics_interpolation()
	var prize: int = config.prize_long if _length >= config.long_game else config.prize_short
	_hud.show_end(_words.ronda_won_title if won else _words.ronda_lost_title, _words.ronda_won if won else _words.ronda_lost, prize if won else 0)
	_crowd.excite(3.0)
	if won:
		Wallet.add(prize)
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won else RunController.State.GAME_OVER)


func _name_of(who: int) -> String:
	return _words.ronda_you if who == YOU else _words.ronda_rival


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
	return _flat(config.deck_at + Vector3(0.0, config.card_thick * (order % RondaMatch.CARDS), 0.0), _untidy(order, 0.03), false)


func _table_place(slot: int, card: int) -> Transform3D:
	var column: int = slot % 5
	var place: Vector3 = config.table_at + Vector3((column - 2) * config.table_gap.x, config.card_thick * 2.0, (0.5 - floorf(slot / 5.0)) * -config.table_gap.y)
	return _flat(place + Vector3(_untidy(card, 0.006), 0.0, _untidy(card + 7, 0.006)), _untidy(card + 3, 0.07), true).scaled_local(Vector3(config.table_scale, config.table_scale, 1.0))


func _pile_place(who: int, order: int) -> Transform3D:
	var place: Vector3 = config.pile_at if who == YOU else config.his_pile_at
	return _flat(place + Vector3(0.0, config.card_thick * (order + 1), 0.0), _untidy(order + 11, 0.16), false)


## On top of a card that lies there, a little aside.
static func _beside(other: Transform3D, aside: float) -> Transform3D:
	return other.translated(Vector3(aside, 0.006 + absf(aside) * 0.05, aside * 0.5))


## The three cards of a hand: Simo's in front of the camera, the others on the table.
func _hand_place(who: int, i: int, count: int) -> Transform3D:
	var side: float = i - (count - 1) * 0.5
	if who == YOU and state != State.WAITING and state != State.OVER:
		var up: float = config.lift if state == State.YOURS and i == _picked else 0.0
		var shift: Vector3 = Vector3(side * config.card_gap, config.hand_at.y + up - absf(side) * 0.008, config.hand_at.z + 0.004 * i)
		return _camera.global_transform * Transform3D(Basis(Vector3.BACK, -side * 0.07), shift)
	# The others lie face down before their owner.
	var place: Vector3 = config.his_cards_at + Vector3(-side * config.his_cards_gap, config.card_thick * i, absf(side) * 0.008)
	return _seat(who) * _flat(place, side * config.his_cards_open, false).scaled_local(Vector3(config.his_cards_scale, config.his_cards_scale, 1.0))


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


func _empty_table() -> void:
	_slots.resize(10)
	_slots.fill(-1)


## The free place nearest to the middle.
func _take_slot(card: int) -> int:
	for slot: int in [2, 7, 1, 8, 3, 6, 0, 9, 4, 5]:
		if _slots[slot] < 0:
			_slots[slot] = card
			return slot
	return 2


func _free_slot(card: int) -> void:
	var slot: int = _slots.find(card)
	if slot >= 0:
		_slots[slot] = -1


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


## The chosen card, and what it would take, shine.
func _show_choice() -> void:
	var card: int = _held[YOU][_picked]
	var lit: Array[int] = [card]
	lit.append_array(game.takes(card))
	_shine(lit)


func _shine(lit: Array[int]) -> void:
	for card: int in RondaMatch.CARDS:
		_cards[card].set_instance_shader_parameter(&"shine", 1.0 if card in lit else 0.0)


func _pick(place: int) -> void:
	if state == State.YOURS and place != _picked and place >= 0 and place < _held[YOU].size():
		_picked = place
		_show_choice()


## Which card of the hand is under the mouse or the finger: -1 for none.
func card_under(at: Vector2) -> int:
	var half: Vector2 = config.card_size * 0.5
	for i: int in range(_held[YOU].size() - 1, -1, -1):
		var body: Transform3D = _cards[_held[YOU][i]].global_transform
		var outline: PackedVector2Array = []
		for corner: Vector2 in [Vector2(-half.x, -half.y * 1.6), Vector2(half.x, -half.y * 1.6), half, Vector2(-half.x, half.y)]:
			outline.append(_camera.unproject_position(body * Vector3(corner.x, corner.y, 0.0)))
		if Geometry2D.is_point_in_polygon(at, outline):
			return i
	return -1


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause"):
		_toggle_pause()
	elif state == State.OVER:
		if event.is_action_pressed(&"shoot") and _time - _over_since > 1.0:
			start(_length)
	elif state != State.YOURS:
		return
	elif event is InputEventMouseMotion:
		_pick(card_under((event as InputEventMouseMotion).position))
	elif event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
			var place: int = card_under(click.position)
			_pick(place)
			choose(place)
	elif event.is_action_pressed(&"move_left"):
		_pick(maxi(0, _picked - 1))
	elif event.is_action_pressed(&"move_right"):
		_pick(mini(_held[YOU].size() - 1, _picked + 1))
	elif event.is_action_pressed(&"shoot"):
		choose(_picked)
	elif event is InputEventKey and event.is_pressed() and not event.is_echo():
		var number: int = (event as InputEventKey).physical_keycode - KEY_1
		if number >= 0 and number < 3:
			_pick(number)
			choose(number)


func _toggle_pause() -> void:
	if state == State.WAITING or state == State.OVER:
		return
	get_tree().paused = not get_tree().paused
	_hud.show_pause(get_tree().paused)


func _go_home() -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(home))
