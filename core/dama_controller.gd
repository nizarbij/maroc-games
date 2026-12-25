class_name DamaController
extends Node3D
## The sixth round: draughts against Ba Driss in the courtyard of a riad. DamaMatch holds the rules.
## This node asks it what happens and shows it: the men on the board, the two players whose hands
## move them, the camera.

signal move_chosen(move: DamaMatch.Move)
## Ba Driss has found his move. Only sent while the scene is there.
signal thought

enum State { WAITING, SHOWING, YOURS, THEIRS, OVER }

const YOU: int = DamaMatch.YOU
const RIVAL: int = DamaMatch.RIVAL
const NO_SQUARE: int = -1
const CAN_MOVE: Color = Color(0.35, 1.0, 0.45, 0.85)
const MUST_TAKE: Color = Color(1.0, 0.45, 0.2, 0.95)
const CHOSEN: Color = Color(1.0, 0.86, 0.3, 1.0)
const LAST_MOVE: Color = Color(1.0, 0.95, 0.8, 0.35)

@export var config: DamaConfig
@export_file("*.tscn") var home: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## A test makes the waiting times shorter: 1 is normal.
@export var pace: float = 1.0
@export var man_mesh: PackedScene
@export_file("*.ogg") var music: String

var game: DamaMatch
var state: State = State.WAITING

var _words: DamaWords
## The man on each square.
var _men: Dictionary[int, Node3D] = {}
var _looks: Array[StandardMaterial3D] = []
var _shape: Mesh
var _moves: Array[DamaMatch.Move] = []
## The man Simo picked, the squares he already chose for it, and where the keys are.
var _picked: int = NO_SQUARE
var _so_far: PackedInt32Array = []
var _cursor: int = NO_SQUARE
var _marks: Array[MeshInstance3D] = []
var _carried: Node3D
var _carrier: int = YOU
var _taken: Array[int] = [0, 0]
var _long: bool = true
## Where each of them sits.
var _seats: Array[Transform3D] = []
var _task: int = -1
var _listens: bool = false
var _time: float = 0.0
var _over_since: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
## 0 beside the table, 1 through the eyes of Simo.
var _inside: float = 0.0

@onready var _players: Array[CardPlayer] = [$Simo, $Driss]
@onready var _camera: Camera3D = $Camera
@onready var _hud: DamaHud = $Hud
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _board: Node3D = $Men
@onready var _music: AudioStreamPlayer = $Music


func _ready() -> void:
	config = Settings.tuned(config) as DamaConfig
	_words = _hud.words as DamaWords
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = DamaMatch.new(config, rng)
	var model: Node = man_mesh.instantiate()
	_shape = (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	model.free()
	for wood: Color in [config.light_wood, config.dark_wood]:
		var look: StandardMaterial3D = StandardMaterial3D.new()
		look.albedo_color = wood
		look.roughness = 0.38
		_looks.append(look)
	_hud.play_pressed.connect(func(which: int) -> void: start(which == 1))
	_hud.again_pressed.connect(func() -> void: start(_long))
	_hud.back_pressed.connect(_go_home)
	for who: int in 2:
		_seats.append(_players[who].transform)
		_players[who].bend_from_hips(config.twist)
		_players[who].rest_hands(_rest_hand(who, HandReach.LEFT), _rest_hand(who, HandReach.RIGHT))
		_players[who].set_lean(config.least_lean)
	var song: AudioStreamOggVorbis = OptionalMusic.find(music) as AudioStreamOggVorbis
	if song != null:
		song.loop = true
		_music.stream = song
		_music.volume_db = config.music_db
		_music.play()
	_view_from = config.title_from
	_view_at = config.title_at
	game.start(config.long_rows)
	_set_board()
	_place_camera(1.0)


func _exit_tree() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_listens = false


# --- The match ------------------------------------------------------------------------------

func start(long: bool) -> void:
	if state != State.WAITING and state != State.OVER:
		return
	_long = long
	state = State.SHOWING
	_confetti.emitting = false
	for player: CardPlayer in _players:
		player.calm_down()
	game.start(config.long_rows if long else config.short_rows)
	_taken = [0, 0]
	_set_board()
	_hud.show_game(0)
	_show_score()
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	_play_match()


func _play_match() -> void:
	await _wait(config.view_seconds)
	while game.winner == DamaMatch.NOBODY:
		var who: int = game.turn
		var move: DamaMatch.Move = (await _your_move()) if who == YOU else (await _their_move())
		state = State.SHOWING
		_show_marks()
		await _show_move(who, move)
	_finish()


## Seconds of the game: they stop with the pause.
func _wait(seconds: float) -> void:
	await get_tree().create_timer(maxf(0.001, seconds * pace), false, true).timeout


func _your_move() -> DamaMatch.Move:
	_moves = game.moves()
	_picked = NO_SQUARE
	_so_far = []
	state = State.YOURS
	var must: bool = not _moves[0].taken.is_empty()
	_hud.say(_words.dama_must if must else _words.ronda_turn, true)
	if _cursor not in _useful():
		_cursor = _nearest_mover()
	_show_marks()
	var move: DamaMatch.Move = await move_chosen
	_hud.say("", true)
	return move


## He thinks in another thread, so that the picture never stops.
func _their_move() -> DamaMatch.Move:
	state = State.THEIRS
	_hud.say(_words.dama_waits, false)
	var twin: DamaMatch = game.copy()
	var answer: Array[DamaMatch.Move] = []
	_task = WorkerThreadPool.add_task(func() -> void: answer.append(twin.choose()))
	await _wait(config.thinks_least)
	if not WorkerThreadPool.is_task_completed(_task):
		_listens = true
		await thought
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = -1
	_hud.say("", false)
	return answer[0]


## The hand takes the man, goes from square to square, and the taken ones leave the board at the end.
func _show_move(who: int, move: DamaMatch.Move) -> void:
	var player: CardPlayer = _players[who]
	var man: Node3D = _men[move.from()]
	var takes: bool = not move.taken.is_empty()
	await _reach(who, _place(move.from()), config.grab_seconds, 0.05)
	_carried = man
	_carrier = who
	for i: int in range(1, move.path.size()):
		await _reach(who, _place(move.path[i]), config.jump_seconds if takes else config.slide_seconds, config.jump_high if takes else 0.012)
	_carried = null
	man.position = _place(move.to())
	_men.erase(move.from())
	_men[move.to()] = man
	var crowned: bool = game.play(move)
	player.move_hand(_rest_hand(who, HandReach.RIGHT), config.least_lean, config.back_seconds * pace, 0.05)
	_come_near(who, 0.0, config.back_seconds)
	for i: int in move.taken.size():
		_put_away(who, move.taken[i], i)
	_show_score()
	if takes:
		_hud.toast((_words.dama_took if who == YOU else _words.dama_lost_men) % move.taken.size(), 0, who == YOU)
		await _wait(config.take_seconds)
	if crowned:
		_crown(man, who)
		_hud.toast(_words.dama_king, 0, who == YOU)
		await _wait(config.toast_seconds)
	await _wait(config.after_move)


## The hand over a place of the board; the body bends as far as it must, and follows for the rest.
func _reach(who: int, place: Vector3, seconds: float, high: float) -> Signal:
	var hand: Transform3D = _hand_over(who, place)
	var bend: Vector2 = _bend_for(who, hand.origin)
	var lean: float = bend.x
	_come_near(who, bend.y, seconds)
	return _players[who].move_hand(hand, lean, seconds * pace, high).finished


## The degrees the body bends, and the metres it comes nearer, for the hand to be there.
func _bend_for(who: int, hand: Vector3) -> Vector2:
	var ahead: Vector3 = _seats[who].basis.z
	var nearer: float = 0.0
	var lean: float = config.most_lean
	while true:
		lean = _players[who].lean_to(hand - ahead * nearer + _players[who].position - _seats[who].origin, config.least_lean, config.most_lean)
		if lean < config.most_lean or nearer >= config.follows_most:
			return Vector2(lean, nearer)
		nearer += 0.01
	return Vector2.ZERO


func _come_near(who: int, metres: float, seconds: float) -> void:
	var body: CardPlayer = _players[who]
	body.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).tween_property(body, "position", _seats[who].origin + _seats[who].basis.z * metres, maxf(0.01, seconds * pace)).set_trans(Tween.TRANS_SINE)


func _put_away(who: int, square: int, order: int) -> void:
	var man: Node3D = _men[square]
	_men.erase(square)
	var side: float = 1.0 if who == YOU else -1.0
	var at: int = _taken[who]
	_taken[who] += 1
	# Little piles of five beside the board.
	@warning_ignore("integer_division")
	var pile: int = at / 5
	var to: Vector3 = Vector3(config.taken_at.x + 0.047 * (pile % 2), config.taken_at.y + config.man_high * (at % 5), (config.taken_at.z - 0.047 * floorf(pile / 2.0)) * side)
	_fly(man, to, config.take_seconds, 0.05 * order, 0.09)


func _fly(man: Node3D, to: Vector3, seconds: float, delay: float, high: float) -> void:
	var from: Vector3 = man.position
	var flight: Tween = man.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	flight.tween_method(func(t: float) -> void: man.position = from.lerp(to, t) + Vector3.UP * sin(t * PI) * high,
		0.0, 1.0, maxf(0.01, seconds * pace)).set_delay(delay * pace).set_trans(Tween.TRANS_SINE)


## A king wears a second man on its head.
func _crown(man: Node3D, who: int) -> void:
	var second: Node3D = _new_man(who)
	man.add_child(second)
	second.position = Vector3(0.0, 0.25, 0.0)
	second.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).tween_property(second, "position", Vector3(0.0, config.man_high, 0.0), config.take_seconds * pace).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)


func _show_score() -> void:
	_hud.show_score([game.pieces(YOU), game.pieces(RIVAL)], [0, 0])


func _finish() -> void:
	state = State.OVER
	_over_since = _time
	var won: bool = game.winner == YOU
	var even: bool = game.winner == DamaMatch.DRAW
	for who: int in 2:
		_players[who].show_head(true)
		if not even:
			_players[who].feel(&"cheer" if game.winner == who else &"grief")
	var prize: int = 0
	if won:
		prize = config.prize_long if _long else config.prize_short
	elif even:
		prize = config.prize_draw
	_hud.show_result(won, even, prize)
	if prize > 0:
		Wallet.add(prize)
	if won:
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won or even else RunController.State.GAME_OVER)


# --- The board ------------------------------------------------------------------------------

func _place(square: int) -> Vector3:
	return config.middle + Vector3((DamaMatch.column(square) - 4.5) * config.square, 0.0, (4.5 - DamaMatch.row(square)) * config.square)


func _new_man(who: int) -> MeshInstance3D:
	var man: MeshInstance3D = MeshInstance3D.new()
	man.mesh = _shape
	man.material_override = _looks[who]
	return man


func _set_board() -> void:
	for old: Node in _board.get_children():
		old.queue_free()
	_men.clear()
	_marks.clear()
	for square: int in game.board.size():
		if game.board[square] != 0:
			var man: MeshInstance3D = _new_man(YOU if game.board[square] > 0 else RIVAL)
			_board.add_child(man)
			man.position = _place(square)
			man.rotation.y = square * 1.7
			man.reset_physics_interpolation()
			_men[square] = man


## Which square is under the mouse or the finger, or NO_SQUARE.
func square_under(at: Vector2) -> int:
	var from: Vector3 = _camera.project_ray_origin(at)
	var way: Vector3 = _camera.project_ray_normal(at)
	if way.y > -0.01:
		return NO_SQUARE
	var hit: Vector3 = from + way * ((config.middle.y + config.man_high * 0.5 - from.y) / way.y) - config.middle
	var x: int = floori(hit.x / config.square + 5.0)
	var y: int = floori(5.0 - hit.z / config.square)
	if x < 0 or x > 9 or y < 0 or y > 9:
		return NO_SQUARE
	return y * 10 + x


# --- Choosing -------------------------------------------------------------------------------

## The moves that still fit to what Simo has chosen.
func _open_moves() -> Array[DamaMatch.Move]:
	return _moves.filter(func(move: DamaMatch.Move) -> bool:
		return _so_far.is_empty() or (move.path.size() > _so_far.size() and move.path.slice(0, _so_far.size()) == _so_far))


## Where the picked man may go next: the next square of a chain, or its end.
func targets() -> Array[int]:
	var found: Array[int] = []
	if _picked == NO_SQUARE:
		return found
	for move: DamaMatch.Move in _open_moves():
		for square: int in [move.path[_so_far.size()], move.to()]:
			if square not in found:
				found.append(square)
	return found


func movers() -> Array[int]:
	var found: Array[int] = []
	for move: DamaMatch.Move in _moves:
		if move.from() not in found:
			found.append(move.from())
	return found


## The squares that a key or a click can use now.
func _useful() -> Array[int]:
	var found: Array[int] = targets()
	found.append_array(movers())
	return found


func _nearest_mover() -> int:
	var best: int = NO_SQUARE
	for square: int in movers():
		if best == NO_SQUARE or DamaMatch.row(square) * 10 + absi(DamaMatch.column(square) - 5) > DamaMatch.row(best) * 10 + absi(DamaMatch.column(best) - 5):
			best = square
	return best


## A click or the key on a square: picks a man, or goes there with it.
func choose(square: int) -> void:
	if state != State.YOURS:
		return
	if square in targets():
		_go_on(square)
	elif square in movers():
		_picked = square if square != _picked else NO_SQUARE
		_so_far = PackedInt32Array([square]) if _picked != NO_SQUARE else PackedInt32Array()
		_cursor = square
	elif not _so_far.is_empty() and _so_far.size() == 1:
		cancel()
	_show_marks()


func _go_on(square: int) -> void:
	var fits: Array[DamaMatch.Move] = _open_moves()
	var ends: Array[DamaMatch.Move] = fits.filter(func(move: DamaMatch.Move) -> bool: return move.to() == square)
	var passes: Array[DamaMatch.Move] = fits.filter(func(move: DamaMatch.Move) -> bool: return move.path[_so_far.size()] == square)
	if passes.size() > 1 and passes.any(func(move: DamaMatch.Move) -> bool: return move.path.size() > _so_far.size() + 1):
		# The way divides later: one step, then he chooses again.
		_so_far.append(square)
		_cursor = square
	else:
		state = State.SHOWING
		_cursor = square
		move_chosen.emit(passes[0] if passes.size() == 1 else ends[0] if not ends.is_empty() else passes[0])


func cancel() -> void:
	if state == State.YOURS:
		_picked = NO_SQUARE
		_so_far = []
		_show_marks()


## The arrows jump to the next useful square on that side.
func _step(way: Vector2i) -> void:
	var here: Vector2i = Vector2i(DamaMatch.column(_cursor), DamaMatch.row(_cursor))
	var best: int = NO_SQUARE
	var least: float = INF
	for square: int in _useful():
		var away: Vector2i = Vector2i(DamaMatch.column(square), DamaMatch.row(square)) - here
		var ahead: float = away.x * way.x + away.y * way.y
		var aside: float = absf(away.x * way.y) + absf(away.y * way.x)
		if ahead > 0.0 and ahead + aside * 2.0 < least:
			least = ahead + aside * 2.0
			best = square
	if best != NO_SQUARE:
		_cursor = best
		_show_marks()


func _unhandled_input(event: InputEvent) -> void:
	if state == State.OVER:
		if event.is_action_pressed(&"shoot") and _time - _over_since > 1.0:
			start(_long)
	elif state != State.YOURS:
		return
	elif event is InputEventMouseMotion:
		var under: int = square_under((event as InputEventMouseMotion).position)
		if under != _cursor and under in _useful():
			_cursor = under
			_show_marks()
	elif event is InputEventMouseButton:
		var click: InputEventMouseButton = event
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
			choose(square_under(click.position))
		elif click.pressed and click.button_index == MOUSE_BUTTON_RIGHT:
			cancel()
	elif event.is_action_pressed(&"move_left"):
		_step(Vector2i.LEFT)
	elif event.is_action_pressed(&"move_right"):
		_step(Vector2i.RIGHT)
	elif event.is_action_pressed(&"move_up"):
		_step(Vector2i(0, 1))
	elif event.is_action_pressed(&"move_down"):
		_step(Vector2i(0, -1))
	elif event.is_action_pressed(&"shoot"):
		choose(_cursor)
	elif event.is_action_pressed(&"special"):
		cancel()


# --- Rings on the board ---------------------------------------------------------------------

func _show_marks() -> void:
	var count: int = 0
	if state == State.YOURS:
		var must: bool = not _moves[0].taken.is_empty()
		for square: int in movers():
			if _picked == NO_SQUARE or square == _picked:
				_mark(count, square, CHOSEN if square == _picked or square == _cursor else MUST_TAKE if must else CAN_MOVE, 1.0 if square != _cursor else 1.12)
				count += 1
		for square: int in _so_far.slice(1):
			_mark(count, square, CHOSEN, 0.6)
			count += 1
		for square: int in targets():
			_mark(count, square, CHOSEN if square == _cursor else CAN_MOVE, 0.62 if square != _cursor else 0.8)
			count += 1
	for i: int in range(count, _marks.size()):
		_marks[i].visible = false


func _mark(index: int, square: int, colour: Color, size: float) -> void:
	while _marks.size() <= index:
		var ring: MeshInstance3D = MeshInstance3D.new()
		var shape: TorusMesh = TorusMesh.new()
		shape.inner_radius = config.man_radius * 1.02
		shape.outer_radius = config.man_radius * 1.22
		shape.rings = 32
		shape.ring_segments = 6
		ring.mesh = shape
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var paint: StandardMaterial3D = StandardMaterial3D.new()
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		ring.material_override = paint
		_board.add_child(ring)
		_marks.append(ring)
	var mark: MeshInstance3D = _marks[index]
	mark.visible = true
	mark.position = _place(square) + Vector3.UP * 0.002
	mark.scale = Vector3(size, 0.6, size)
	mark.reset_physics_interpolation()
	(mark.material_override as StandardMaterial3D).albedo_color = colour


# --- The hands ------------------------------------------------------------------------------

## The places of the config are those of the far side; Simo sits opposite.
static func _seat(who: int) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI if who == YOU else 0.0), Vector3.ZERO)


func _rest_hand(who: int, side: int) -> Transform3D:
	var left: bool = side == HandReach.LEFT
	return _seat(who) * HandReach.lying(config.left_wrist if left else config.right_wrist, config.left_fingers if left else config.right_fingers, config.fingers_down)


## The right hand with its finger tips on a man that stands at `place`.
func _hand_over(who: int, place: Vector3) -> Transform3D:
	var shoulder: Vector3 = _seats[who] * Vector3(-0.17, 0.0, 0.10)
	var fingers: Vector2 = Vector2(place.x - shoulder.x, place.z - shoulder.z).normalized()
	var wrist: Vector2 = Vector2(place.x, place.z) - fingers * config.hand_long
	return HandReach.lying(Vector3(wrist.x, place.y + config.hand_high, wrist.y), fingers, 0.32)


# --- Every step -----------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_time += delta
	if _listens and WorkerThreadPool.is_task_completed(_task):
		_listens = false
		thought.emit()
	_place_camera(minf(1.0, delta / config.view_seconds * 2.2))
	if _carried != null:
		var hand: Transform3D = _players[_carrier].right_hand()
		var ahead: Vector3 = Vector3(hand.basis.y.x, 0.0, hand.basis.y.z).normalized() * config.hand_long
		_carried.position = hand.origin + ahead - Vector3.UP * config.hand_high


func _place_camera(share: float) -> void:
	var from: Vector3 = config.view_from
	var at: Vector3 = config.view_at
	var inside: float = 0.0 if state == State.WAITING or state == State.OVER else 1.0
	if state == State.WAITING:
		from = config.title_from + Vector3(sin(_time * 0.16) * 0.12, 0.0, cos(_time * 0.16) * 0.16)
		at = config.title_at
	elif state == State.OVER:
		from = config.end_from + Vector3(sin(_time * 0.3) * 0.06, 0.0, 0.0)
		at = config.end_at
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_inside = lerpf(_inside, inside, share)
	_players[YOU].show_head(_inside < 0.5)
	_camera.fov = lerpf(config.title_field_of_view, config.field_of_view, _inside)
	_camera.look_at_from_position(_view_from, _view_at)


func _go_home() -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(home))
