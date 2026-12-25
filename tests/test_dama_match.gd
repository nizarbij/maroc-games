extends GutTest
## The rules of draughts: steps, captures, the most men first, kings, the end.

var _config: DamaConfig


func before_each() -> void:
	_config = DamaConfig.new()


func _match(rows: int = 4) -> DamaMatch:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 5
	var game: DamaMatch = DamaMatch.new(_config, rng)
	game.start(rows)
	return game


func _board(pieces: Dictionary[int, int], turn: int = DamaMatch.YOU) -> DamaMatch:
	var game: DamaMatch = _match()
	game.board.fill(0)
	for square: int in pieces:
		game.board[square] = pieces[square]
	game.turn = turn
	return game


func _ends(game: DamaMatch) -> Array[int]:
	var found: Array[int] = []
	for move: DamaMatch.Move in game.moves():
		if move.to() not in found:
			found.append(move.to())
	found.sort()
	return found


func test_twenty_men_each_on_the_dark_squares() -> void:
	var game: DamaMatch = _match()
	assert_eq([game.pieces(0), game.pieces(1)], [20, 20])
	assert_true(DamaMatch.is_dark(0), "dark at the left hand")
	for square: int in 100:
		if game.board[square] != 0:
			assert_true(DamaMatch.is_dark(square))
	assert_eq(game.turn, DamaMatch.YOU, "the light ones begin")
	assert_eq(game.moves().size(), 9, "the well-known nine first moves")


## The number of games after so many moves is known for the board of ten by ten.
func test_the_moves_are_counted_right() -> void:
	var game: DamaMatch = _match()
	assert_eq([_count(game.board, 0, 1), _count(game.board, 0, 2), _count(game.board, 0, 3), _count(game.board, 0, 4), _count(game.board, 0, 5)], [9, 81, 658, 4265, 27117])


## Moves that take the same men and end on the same square are one move there.
func _count(on: PackedInt32Array, who: int, depth: int) -> int:
	if depth == 0:
		return 1
	var sum: int = 0
	var known: Dictionary[String, bool] = {}
	for move: DamaMatch.Move in DamaMatch._moves(on, who):
		var taken: PackedInt32Array = move.taken.duplicate()
		taken.sort()
		var key: String = "%d %d %s" % [move.from(), move.to(), taken]
		if known.has(key):
			continue
		known[key] = true
		var next: PackedInt32Array = on.duplicate()
		DamaMatch._do(next, move)
		sum += _count(next, 1 - who, depth - 1)
	return sum


func test_a_man_goes_one_step_forward() -> void:
	assert_eq(_ends(_board({44: 1, 99: -1})), [53, 55] as Array[int])
	assert_eq(_ends(_board({44: -1, 0: 1}, DamaMatch.RIVAL)), [33, 35] as Array[int])


func test_taking_is_a_must_and_goes_backwards_too() -> void:
	var game: DamaMatch = _board({44: 1, 33: -1, 88: 1, 99: -1})
	assert_eq(_ends(game), [22] as Array[int])
	game.play(game.moves()[0])
	assert_eq(game.board[33], 0)
	assert_eq(game.board[22], 1)


func test_the_most_men_must_be_taken() -> void:
	# The man on 11 can take one, the one on 44 can take three.
	var game: DamaMatch = _board({11: 1, 22: -1, 44: 1, 55: -1, 75: -1, 73: -1, 99: -1})
	for move: DamaMatch.Move in game.moves():
		assert_eq(move.from(), 44)
		assert_eq(move.taken.size(), 3)


func test_a_man_that_only_passes_the_last_row_stays_a_man() -> void:
	var game: DamaMatch = _board({75: 1, 86: -1, 88: -1, 11: -1})
	var move: DamaMatch.Move = game.moves()[0]
	assert_eq(Array(move.path), [75, 97, 79])
	assert_false(game.play(move))
	assert_eq(game.board[79], 1)
	var other: DamaMatch = _board({86: 1, 11: -1})
	assert_true(other.play(other.moves()[0]))
	assert_eq(other.board.count(2), 1, "it stops there: a king")


func test_a_king_flies() -> void:
	assert_eq(_board({44: 2, 90: -1}).moves().size(), 17)
	var game: DamaMatch = _board({0: 2, 44: -1})
	assert_eq(_ends(game), [55, 66, 77, 88, 99] as Array[int], "it lands on any free square behind")
	assert_eq(_ends(_board({0: 2, 44: -1, 55: -1})), [11, 22, 33] as Array[int], "but never jumps over two")


func test_a_man_is_only_jumped_once() -> void:
	var game: DamaMatch = _board({0: 2, 22: -1, 26: -1, 62: -1, 66: -1})
	for move: DamaMatch.Move in game.moves():
		var once: Dictionary[int, bool] = {}
		for square: int in move.taken:
			assert_false(once.has(square))
			once[square] = true


func test_who_cannot_move_loses() -> void:
	var game: DamaMatch = _board({0: -1, 22: 1, 11: 1, 33: 1, 40: 1})
	game.play(game.moves().filter(func(m: DamaMatch.Move) -> bool: return m.from() == 40)[0])
	assert_eq(game.winner, DamaMatch.YOU, "a man that is locked in is no help")


func test_kings_that_only_walk_make_a_draw() -> void:
	var game: DamaMatch = _board({0: 2, 9: 0, 91: -2, 11: 0})
	for i: int in 200:
		if game.winner != DamaMatch.NOBODY:
			break
		var all: Array[DamaMatch.Move] = game.moves()
		game.play(all[0])
	assert_ne(game.winner, DamaMatch.NOBODY)


func test_he_sees_a_gift_and_a_trap() -> void:
	_config.mistakes = 0.0
	_config.most_seconds = 20.0
	# 55 is free to go to 44, where it would be taken; every other way is safe.
	var game: DamaMatch = _board({33: 1, 22: 1, 35: 1, 55: -1, 91: -1}, DamaMatch.RIVAL)
	for i: int in 4:
		assert_ne(game.choose().to(), 44)
		assert_ne(game.choose().to(), 46)


func test_whole_games_end() -> void:
	_config.looks_ahead = 1
	for rows: int in [3, 4]:
		var game: DamaMatch = _match(rows)
		var count: int = 0
		while game.winner == DamaMatch.NOBODY and count < 400:
			game.play(game.copy().choose())
			count += 1
		assert_ne(game.winner, DamaMatch.NOBODY)
