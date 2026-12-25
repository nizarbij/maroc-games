class_name DamaMatch
extends RefCounted
## The rules of the sixth round: draughts on a board of ten by ten. Pure logic, without any scene.
##
## A square is a number from 0 to 99: the row times ten and the column. Row 0 is Simo's side, and
## only the dark squares are used, the one at his left hand first. A man is worth 1, a king 2; those
## of the other player are negative.
##
## Men go one step forward and take in all directions. A king goes as far as it likes. Who can take
## must take, and as many as possible. Taken men leave the board when the move is over.

## One move: the squares from the first to the last, and the men it takes.
class Move:
	var path: PackedInt32Array = []
	var taken: PackedInt32Array = []

	func from() -> int:
		return path[0]

	func to() -> int:
		return path[path.size() - 1]

const SIZE: int = 10
const YOU: int = 0
const RIVAL: int = 1
const NOBODY: int = -1
const DRAW: int = 2
const WAYS: Array[Vector2i] = [Vector2i(-1, 1), Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1)]
const LOST: int = -100000

var board: PackedInt32Array = []
var turn: int = YOU
## NOBODY, YOU, RIVAL or DRAW.
var winner: int = NOBODY

var _config: DamaConfig
var _rng: RandomNumberGenerator
## Moves with kings since the last man was moved or taken.
var _quiet: int = 0
var _seen: Dictionary[int, int] = {}
var _ends_at: int = 0


func _init(config: DamaConfig, rng: RandomNumberGenerator) -> void:
	_config = config
	_rng = rng


static func is_dark(square: int) -> bool:
	return (floori(square / 10.0) + square) % 2 == 0


static func row(square: int) -> int:
	return floori(square / 10.0)


static func column(square: int) -> int:
	return square % 10


## The light men begin: they are Simo's.
func start(rows: int) -> void:
	board.resize(SIZE * SIZE)
	board.fill(0)
	for square: int in SIZE * SIZE:
		if is_dark(square):
			if row(square) < rows:
				board[square] = 1
			elif row(square) >= SIZE - rows:
				board[square] = -1
	turn = YOU
	winner = NOBODY
	_quiet = 0
	_seen.clear()


## So many pieces somebody still has.
func pieces(who: int) -> int:
	var count: int = 0
	for piece: int in board:
		count += int(piece > 0 if who == YOU else piece < 0)
	return count


## Every move that the rules allow now.
func moves() -> Array[Move]:
	return _moves(board, turn)


func play(move: Move) -> bool:
	var piece: int = board[move.from()]
	var crowned: bool = _do(board, move)
	turn = 1 - turn
	if absi(piece) == 2 and move.taken.is_empty():
		_quiet += 1
	else:
		_quiet = 0
		_seen.clear()
	var key: int = hash(board) * 2 + turn
	_seen[key] = _seen.get(key, 0) + 1
	if moves().is_empty():
		winner = 1 - turn
	elif _quiet >= (_config.lonely_moves if _is_hunt() else _config.quiet_moves) or _seen[key] >= 3:
		winner = DRAW
	return crowned


## One king alone against three pieces or less, with a king among them.
func _is_hunt() -> bool:
	for sign_of: int in [1, -1]:
		var mine: int = 0
		var men: int = 0
		var theirs: int = 0
		for piece: int in board:
			mine += int(piece * sign_of > 0)
			men += int(piece * sign_of == 1)
			theirs += int(piece * sign_of < 0)
		if mine == 1 and men == 0 and theirs <= 3:
			return true
	return false


# --- Moves on any board: the other player looks ahead with them ------------------------------

## Returns whether a man became a king.
static func _do(on: PackedInt32Array, move: Move) -> bool:
	var piece: int = on[move.from()]
	on[move.from()] = 0
	for square: int in move.taken:
		on[square] = 0
	var last: int = 9 if piece > 0 else 0
	var crowned: bool = absi(piece) == 1 and row(move.to()) == last
	on[move.to()] = piece * 2 if crowned else piece
	return crowned


static func _moves(on: PackedInt32Array, who: int) -> Array[Move]:
	var side: int = 1 if who == YOU else -1
	var found: Array[Move] = []
	var most: Array[int] = [0]
	for square: int in 100:
		if on[square] * side > 0:
			var piece: int = on[square]
			on[square] = 0
			_captures(on, side, absi(piece) == 2, square, PackedInt32Array([square]), PackedInt32Array(), found, most)
			on[square] = piece
	if most[0] > 0:
		return found
	for square: int in 100:
		if on[square] * side <= 0:
			continue
		var king: bool = absi(on[square]) == 2
		for way: Vector2i in WAYS:
			if not king and way.y != side:
				continue
			var x: int = square % 10 + way.x
			@warning_ignore("integer_division")
			var y: int = square / 10 + way.y
			while x >= 0 and x < 10 and y >= 0 and y < 10 and on[y * 10 + x] == 0:
				var move: Move = Move.new()
				move.path = PackedInt32Array([square, y * 10 + x])
				found.append(move)
				if not king:
					break
				x += way.x
				y += way.y
	return found


## Follows every chain of captures from `at`; keeps only the longest ones.
static func _captures(on: PackedInt32Array, side: int, king: bool, at: int, path: PackedInt32Array, taken: PackedInt32Array, found: Array[Move], most: Array[int]) -> void:
	for way: Vector2i in WAYS:
		var x: int = at % 10 + way.x
		@warning_ignore("integer_division")
		var y: int = at / 10 + way.y
		if king:
			while x >= 0 and x < 10 and y >= 0 and y < 10 and on[y * 10 + x] == 0:
				x += way.x
				y += way.y
		if x < 1 or x > 8 or y < 1 or y > 8:
			continue
		var victim: int = y * 10 + x
		if on[victim] * side >= 0 or taken.has(victim):
			continue
		x += way.x
		y += way.y
		while x >= 0 and x < 10 and y >= 0 and y < 10 and on[y * 10 + x] == 0:
			var next_path: PackedInt32Array = path.duplicate()
			next_path.append(y * 10 + x)
			var next_taken: PackedInt32Array = taken.duplicate()
			next_taken.append(victim)
			if next_taken.size() > most[0]:
				most[0] = next_taken.size()
				found.clear()
			if next_taken.size() == most[0]:
				var move: Move = Move.new()
				move.path = next_path
				move.taken = next_taken
				found.append(move)
			_captures(on, side, king, y * 10 + x, next_path, next_taken, found, most)
			if not king:
				break
			x += way.x
			y += way.y


# --- The other player ---------------------------------------------------------------------

## His move. It takes a while: call it in a thread, on a copy that nobody else touches.
func choose() -> Move:
	var all: Array[Move] = moves()
	if all.size() == 1:
		return all[0]
	if _rng.randf() < _config.mistakes:
		return all[_rng.randi_range(0, all.size() - 1)]
	# Among equal moves, not always the same one.
	for i: int in range(all.size() - 1, 0, -1):
		var j: int = _rng.randi_range(0, i)
		var kept: Move = all[i]
		all[i] = all[j]
		all[j] = kept
	_ends_at = Time.get_ticks_msec() + roundi(_config.most_seconds * 1000.0)
	var best: Move = all[0]
	for depth: int in range(1, _config.looks_ahead + 1):
		var top: int = LOST * 2
		var good: Move = null
		for move: Move in all:
			var next: PackedInt32Array = board.duplicate()
			_do(next, move)
			var value: int = -_search(next, 1 - turn, depth - 1, LOST * 2, -top, 1)
			if Time.get_ticks_msec() > _ends_at:
				# Not finished: the answer of the shorter look counts.
				return best
			if value > top:
				top = value
				good = move
		best = good
		all.erase(best)
		all.push_front(best)
	return best


func copy() -> DamaMatch:
	var twin: DamaMatch = DamaMatch.new(_config, _rng)
	twin.board = board.duplicate()
	twin.turn = turn
	return twin


## The worth of a board for `who`, who moves next.
func _search(on: PackedInt32Array, who: int, depth: int, low: int, high: int, far: int) -> int:
	var all: Array[Move] = _moves(on, who)
	if all.is_empty():
		return LOST + far
	# Never stop in the middle of an exchange.
	if depth <= 0 and (all[0].taken.is_empty() or far > _config.looks_ahead + 4):
		return _worth(on) * (1 if who == YOU else -1)
	if Time.get_ticks_msec() > _ends_at:
		return 0
	for move: Move in all:
		var next: PackedInt32Array = on.duplicate()
		_do(next, move)
		var value: int = -_search(next, 1 - who, depth - 1, -high, -low, far + 1)
		if value >= high:
			return value
		low = maxi(low, value)
	return low


## Good for Simo when positive.
func _worth(on: PackedInt32Array) -> int:
	var sum: int = 0
	for square: int in 100:
		var piece: int = on[square]
		if piece == 0:
			continue
		if piece == 1:
			@warning_ignore("integer_division")
			var gone: int = square / 10
			sum += _config.worth_man + gone * _config.worth_row + (_config.worth_guard if gone == 0 else 0)
			sum += _config.worth_middle if square % 10 > 1 and square % 10 < 8 else 0
		elif piece == -1:
			@warning_ignore("integer_division")
			var gone: int = 9 - square / 10
			sum -= _config.worth_man + gone * _config.worth_row + (_config.worth_guard if gone == 0 else 0)
			sum -= _config.worth_middle if square % 10 > 1 and square % 10 < 8 else 0
		else:
			sum += _config.worth_king if piece > 0 else -_config.worth_king
	return sum
