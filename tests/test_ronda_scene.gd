extends GutTest
## Boots the big square and plays whole games of cards without a window.

var square: RondaController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	square = (load("res://maps/jemaa/jemaa.tscn") as PackedScene).instantiate()
	square.luck = 4
	square.pace = 0.001
	add_child_autofree(square)


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


## Simo plays like the others until the game is over, or for so many frames.
func _play(frames: int = 20000) -> void:
	for i: int in frames:
		await get_tree().physics_frame
		if square.state == RondaController.State.YOURS:
			square.choose(square._held[0].find(square.game.choose(0)))
		elif square.state == RondaController.State.OVER:
			return


func test_a_whole_game_ends_and_pays_the_winner_once() -> void:
	square.start(6)
	await _play()
	assert_eq(square.state, RondaController.State.OVER)
	assert_gte(maxi(square.game.score[0], square.game.score[1]), 6)
	var prize: int = square.config.prize_short if square.game.winner == 0 else 0
	assert_eq(Wallet.dirhams, _money + prize)
	assert_true((square.get_node("Simo") as Node3D).visible, "Simo is seen at the end")


func test_the_cards_on_the_table_are_the_cards_of_the_rules() -> void:
	square.start(41)
	for turn: int in 12:
		for i: int in 600:
			await get_tree().physics_frame
			if square.state == RondaController.State.YOURS:
				break
		var lying: Array = square._slots.filter(func(card: int) -> bool: return card >= 0)
		lying.sort()
		var table: Array = Array(square.game.table)
		table.sort()
		assert_eq(lying, table)
		assert_eq(square._held[0], square.game.hands[0])
		square.choose(0)


func test_only_simos_turn_listens_to_the_buttons() -> void:
	square.choose(0)
	assert_eq(square.state, RondaController.State.WAITING, "before the game nothing happens")
	square.start(21)
	for i: int in 900:
		await get_tree().physics_frame
		if square.state == RondaController.State.YOURS:
			break
	var before: int = square.game.hands[0].size()
	square.choose(7)
	assert_eq(square.game.hands[0].size(), before, "there is no eighth card")
	square.choose(0)
	square.choose(0)
	await get_tree().physics_frame
	assert_eq(square.game.hands[0].size(), before - 1, "one card for one turn")


func test_a_finger_finds_the_card_under_it() -> void:
	square.start(21)
	for i: int in 900:
		await get_tree().physics_frame
		if square.state == RondaController.State.YOURS:
			break
	await wait_physics_frames(30)
	for i: int in square._held[0].size():
		var middle: Vector3 = (square._cards[square._held[0][i]] as Node3D).global_position
		assert_eq(square.card_under((square.get_node("Camera") as Camera3D).unproject_position(middle)), i)
	assert_eq(square.card_under(Vector2(5.0, 5.0)), -1)


func _corners(card: int) -> PackedVector2Array:
	var camera: Camera3D = square.get_node("Camera")
	var half: Vector2 = square.config.card_size * 0.5
	var body: Transform3D = square._cards[card].global_transform
	var seen: PackedVector2Array = []
	for corner: Vector2 in [-half, Vector2(half.x, -half.y), half, Vector2(-half.x, half.y)]:
		seen.append(camera.unproject_position(body * Vector3(corner.x, corner.y, 0.0)))
	return seen


func test_every_card_is_read_from_above() -> void:
	square.start(21)
	for i: int in 900:
		await get_tree().physics_frame
		if square.state == RondaController.State.YOURS:
			break
	# The fullest table there can be: ten cards.
	for card: int in RondaMatch.CARDS:
		if square._slots.find(-1) < 0:
			break
		if card not in square._slots and card not in square._held[0] and card not in square._held[1]:
			square._put(card, square._table_place(square._take_slot(card), card))
	await wait_physics_frames(200)
	var screen: Vector2 = square.get_viewport().get_visible_rect().size
	for card: int in square._slots:
		var seen: PackedVector2Array = _corners(card)
		assert_gt(seen[0].distance_to(seen[3]), screen.y * 0.17, "a card on the table must be large enough to read")
		for corner: Vector2 in seen:
			assert_true(Rect2(Vector2.ZERO, screen).has_point(corner), "a card on the table must not leave the screen")
		for other: int in square._held[0]:
			var hidden: float = 0.0
			for piece: PackedVector2Array in Geometry2D.intersect_polygons(seen, _corners(other)):
				for i: int in piece.size():
					hidden += piece[i].cross(piece[(i + 1) % piece.size()]) * 0.5
			assert_lt(absf(hidden), 0.12 * seen[0].distance_to(seen[1]) * seen[0].distance_to(seen[3]), "the hand must not cover the table")


func test_the_cards_of_the_other_player_stay_secret() -> void:
	square.start(21)
	for i: int in 900:
		await get_tree().physics_frame
		if square.state == RondaController.State.YOURS:
			break
	await wait_physics_frames(200)
	for card: int in square._held[1]:
		var body: Transform3D = square._cards[card].global_transform
		assert_lt(body.basis.z.dot((square.get_node("Camera") as Node3D).global_position - body.origin), 0.0, "only the back is seen")


func test_the_other_player_always_holds_his_cards_in_the_picture() -> void:
	square.start(41)
	var screen: Rect2 = square.get_viewport().get_visible_rect()
	var turns: int = 0
	for i: int in 6000:
		await get_tree().physics_frame
		if square.state != RondaController.State.YOURS:
			continue
		if square._above > 0.98 and turns % 3 == 0:
			for card: int in square._held[1]:
				var at: Vector3 = (square._cards[card] as Node3D).global_position
				assert_lt(at.distance_to(square._haj.left_hand().origin), 0.35, "his cards stay under his hand")
				assert_true(screen.has_point((square.get_node("Camera") as Camera3D).unproject_position(at)))
		turns += 1
		await wait_physics_frames(10)
		square.choose(0)
		if turns > 24:
			break
	assert_gt(turns, 20)
