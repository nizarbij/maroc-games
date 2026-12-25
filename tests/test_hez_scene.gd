extends GutTest
## Boots the card table of hez 2 and plays whole games without a window.

var square: HezController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	square = (load("res://maps/jemaa/hez.tscn") as PackedScene).instantiate()
	square.luck = 4
	square.pace = 0.001
	add_child_autofree(square)


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


## Simo plays like the others, or only until it is his turn.
func _play(frames: int = 30000, only_wait: bool = false) -> void:
	for i: int in frames:
		await get_tree().physics_frame
		if square.state == CardTable.State.CALLING:
			(square._hud as HezHud)._choose_suit(1)
		elif square.state == CardTable.State.YOURS:
			if only_wait:
				return
			var card: int = square.game.choose(0)
			if card >= 0:
				square.choose(square._held[0].find(card))
			else:
				square.take()
		elif square.state == CardTable.State.OVER:
			return


func test_a_whole_game_ends_and_pays_the_winner_once() -> void:
	square.start(50)
	await _play()
	assert_eq(square.state, CardTable.State.OVER)
	assert_gte(maxi(square.game.score[0], square.game.score[1]), 50)
	assert_eq(Wallet.dirhams, _money + (square.config.prize_short if square.game.winner == 0 else 0))


func test_the_hands_on_the_screen_are_those_of_the_rules() -> void:
	square.start(100)
	for turn: int in 30:
		await _play(2000, true)
		assert_eq(square._held[0], square.game.hands[0])
		var theirs: Array = square._held[1].duplicate()
		theirs.sort()
		assert_eq(theirs, square.game.hands[1])
		var cards: Array[int] = square.game.playable(0)
		if square.game.drawn >= 0 or cards.is_empty():
			square.take()
		else:
			square.choose(square._held[0].find(cards[0]))
		await get_tree().physics_frame
		if square.state == CardTable.State.CALLING:
			assert_true((square._hud.get_node("%Chooser") as Control).visible)
			(square._hud as HezHud)._choose_suit(2)


func test_a_card_that_does_not_fit_stays_in_the_hand() -> void:
	square.start(50)
	await _play(2000, true)
	square.game.pile.append(5)
	square.game.hands[0] = [6, 27, 13]
	square._held[0] = [6, 27, 13]
	square.game.hands[0][1] = 27
	square.choose(2)
	assert_eq(square.state, CardTable.State.YOURS, "a 4 of cups on a 6 of coins")
	square._picked = 2
	square._step(-1)
	assert_eq(square._picked, 0, "the arrows jump over the card that does not fit")
	square.choose(0)
	assert_ne(square.state, CardTable.State.YOURS)


func test_who_could_play_may_draw_to_bluff() -> void:
	square.start(50)
	await _play(2000, true)
	square.game.pile.append(5)
	square.game.hands[0] = [6, 27, 13]
	square._held[0] = [6, 27, 13]
	assert_true((square._hud.get_node("%DrawButton") as Button).visible, "the button is always there")
	assert_false(square.game.playable(0).is_empty())
	square.take()
	assert_ne(square.state, CardTable.State.YOURS)
	await get_tree().physics_frame
	assert_eq(square.game.hands[0].size(), 4)


func test_a_big_hand_stays_on_the_screen_and_every_card_can_be_touched() -> void:
	square.start(50)
	await _play(2000, true)
	var many: Array[int] = []
	for card: int in 16:
		many.append(card * 2)
	square._held = [many, []]
	await wait_physics_frames(220)
	var camera: Camera3D = square.get_node("Camera")
	var screen: Rect2 = square.get_viewport().get_visible_rect()
	for i: int in many.size():
		var body: Transform3D = square._cards[many[i]].global_transform
		var corner: Vector2 = camera.unproject_position(body * Vector3(-square.config.card_size.x * 0.45, square.config.card_size.y * 0.42, 0.0))
		assert_true(screen.has_point(corner), "the number of card %d is seen, %s in %s" % [i, corner, screen])
		assert_eq(square.card_under(corner), i)


func test_the_cards_of_the_other_player_stay_secret() -> void:
	square.start(50)
	await _play(2000, true)
	await wait_physics_frames(200)
	for card: int in square._held[1]:
		var body: Transform3D = square._cards[card].global_transform
		assert_lt(body.basis.z.dot((square.get_node("Camera") as Node3D).global_position - body.origin), 0.0, "only the back is seen")
