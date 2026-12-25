extends GutTest
## Boots the draughts of the riad and plays whole games without a window.

var riad: DamaController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	riad = (load("res://maps/riad/riad.tscn") as PackedScene).instantiate()
	riad.luck = 4
	riad.pace = 0.001
	add_child_autofree(riad)
	riad.config.looks_ahead = 2
	riad.config.most_seconds = 0.05


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


## Until it is Simo's turn, or until the end.
func _until_yours() -> void:
	for i: int in 4000:
		await get_tree().physics_frame
		if riad.state == DamaController.State.YOURS or riad.state == DamaController.State.OVER:
			return


## Plays a move of Simo with clicks on the squares, as the player does.
func _click(move: DamaMatch.Move) -> void:
	riad.cancel()
	riad.choose(move.from())
	for step: int in range(1, move.path.size()):
		if riad.state == DamaController.State.YOURS:
			riad.choose(move.path[step])


func _assert_board_is_shown() -> void:
	for square: int in riad.game.board.size():
		assert_eq(riad._men.has(square), riad.game.board[square] != 0, "square %d" % square)
		if riad._men.has(square):
			assert_lt(riad._men[square].position.distance_to(riad._place(square)), 0.001)


func test_a_whole_game_with_clicks_ends_and_pays_once() -> void:
	riad.start(false)
	for turn: int in 160:
		await _until_yours()
		if riad.state == DamaController.State.OVER:
			break
		_assert_board_is_shown()
		_click(riad.game.choose())
	assert_eq(riad.state, DamaController.State.OVER)
	var prize: int = [riad.config.prize_short, 0, riad.config.prize_draw][riad.game.winner]
	assert_eq(Wallet.dirhams, _money + prize)
	riad.start(false)
	assert_eq(riad.game.pieces(DamaMatch.YOU), 15, "and the next one can begin")


func test_only_useful_squares_answer() -> void:
	riad.start(true)
	await _until_yours()
	riad.choose(0)
	assert_eq(riad._picked, DamaController.NO_SQUARE, "a man behind the others cannot move")
	riad.choose(riad.movers()[0])
	assert_gt(riad.targets().size(), 0)
	riad.choose(55)
	assert_eq(riad.state, DamaController.State.YOURS)
	assert_eq(riad._picked, DamaController.NO_SQUARE, "a click elsewhere puts the man back")


func test_the_arrows_find_men_and_squares() -> void:
	riad.start(true)
	await _until_yours()
	assert_has(riad.movers(), riad._cursor)
	var before: int = riad._cursor
	riad._step(Vector2i.LEFT)
	riad._step(Vector2i.RIGHT)
	riad.choose(riad._cursor)
	assert_ne(riad._picked, DamaController.NO_SQUARE)
	riad._step(Vector2i(0, 1))
	assert_has(riad.targets(), riad._cursor)
	assert_ne(riad._cursor, before)
	riad.choose(riad._cursor)
	assert_eq(riad.state, DamaController.State.SHOWING)


func test_the_mouse_finds_every_square() -> void:
	riad.start(true)
	await _until_yours()
	await wait_physics_frames(200)
	for square: int in 100:
		assert_eq(riad.square_under(riad._camera.unproject_position(riad._place(square) + Vector3.UP * riad.config.man_high * 0.5)), square)
	assert_eq(riad.square_under(Vector2.ZERO), DamaController.NO_SQUARE)


func test_the_hands_reach_the_whole_board() -> void:
	await wait_physics_frames(6)
	for who: int in 2:
		for square: int in 100:
			var bend: Vector2 = riad._bend_for(who, riad._hand_over(who, riad._place(square)).origin)
			assert_true(bend.x < riad.config.most_lean, "player %d, square %d" % [who, square])


func test_leaving_while_he_thinks_is_safe() -> void:
	riad.config.most_seconds = 1.0
	riad.config.looks_ahead = 8
	riad.pace = 0.2
	riad.game.turn = DamaMatch.RIVAL
	riad.state = DamaController.State.SHOWING
	riad._their_move()
	await wait_physics_frames(2)
	assert_gte(riad._task, 0)
	remove_child(riad)
	assert_false(riad.is_inside_tree())
	add_child(riad)
