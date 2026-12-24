extends GutTest
## Boots the derb and plays whole games of Ta9 Rba9 without a window.

var derb: SlapController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	derb = (load("res://maps/derb/derb.tscn") as PackedScene).instantiate()
	derb.luck = 4
	derb.pace = 0.001
	add_child_autofree(derb)


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


func _until(state: SlapController.State, frames: int = 900) -> void:
	for i: int in frames:
		if derb.state == state:
			return
		await get_tree().physics_frame
	fail_test("never came to state %d" % state)


func _choose(each: int = 2) -> void:
	await _until(SlapController.State.CHOOSING)
	derb.stake(each)
	derb.lay()


## Simo strikes as well as it can be done.
func _strike() -> void:
	var gesture: SlapMatch.Gesture = derb.game.best_gesture()
	if derb._gesture != gesture:
		derb.change_gesture()
	derb.aim(derb.game.best_spot(gesture))
	derb.begin_charge()
	derb._effect = derb.game.best_effect()
	derb._charged = derb.game.best_force() * derb.config.charge_seconds
	derb.let_go()


func test_a_whole_game_ends_and_pays_the_best_once() -> void:
	derb.start()
	for i: int in 9000:
		await get_tree().physics_frame
		if derb.state == SlapController.State.CHOOSING:
			derb.stake(5)
			derb.lay()
		elif derb.state == SlapController.State.AIMING:
			_strike()
		elif derb.state == SlapController.State.OVER:
			break
	assert_eq(derb.state, SlapController.State.OVER)
	assert_true(derb.game.is_over())
	assert_true(0 in derb.game.best_players(), "a perfect hand wins")
	assert_eq(Wallet.dirhams, _money + (derb.game.count(0) - derb.config.cards) * derb.config.prize_each)
	# And once more, from the button of the end.
	derb.start()
	await _until(SlapController.State.CHOOSING)
	assert_eq(derb.game.count(0), derb.config.cards, "a second game begins")


func test_the_stake_is_the_same_for_all() -> void:
	derb.start()
	await _until(SlapController.State.CHOOSING)
	derb.stake(0)
	assert_eq(derb._stake, 1)
	derb.stake(9)
	assert_eq(derb._stake, derb.config.most_stake)
	derb.stake(2)
	derb.lay()
	await _until(SlapController.State.SHOWING)
	assert_eq(derb.game.pile.size(), 6)


func test_the_picture_is_hidden_until_it_is_won() -> void:
	derb.start()
	await _choose()
	await _until(SlapController.State.AIMING)
	await wait_physics_frames(5)
	for one: SlapMatch.Sticker in derb.game.pile:
		var body: MeshInstance3D = derb._bodies[one]
		assert_lt(body.global_basis.z.y, -0.5)
		assert_almost_eq(Vector2(body.position.x, body.position.z).distance_to(one.place), 0.0, 0.01, "it lies where the rules say")
	for who: int in 3:
		for one: SlapMatch.Sticker in derb.game.hands[who]:
			assert_gt((derb._bodies[one] as Node3D).global_basis.z.y, 0.5)


func test_the_raised_edge_is_where_the_rules_say() -> void:
	derb.start()
	await _choose()
	await _until(SlapController.State.AIMING)
	await wait_physics_frames(5)
	for one: SlapMatch.Sticker in derb.game.pile:
		var body: MeshInstance3D = derb._bodies[one]
		var bow: Vector3 = body.get_instance_shader_parameter(&"bow")
		var way: Vector3 = body.global_basis * Vector3(bow.x, bow.y, 0.0)
		assert_gt(Vector2(way.x, way.z).dot(derb.game.bow_dir()), 0.99)


func test_the_mouse_puts_the_hand_on_the_ground() -> void:
	derb.start()
	await _choose()
	await _until(SlapController.State.AIMING)
	derb._inside = 1.0
	derb._place_camera(1.0)
	for place: Vector2 in [Vector2.ZERO, Vector2(0.15, -0.1), Vector2(-0.2, 0.12)]:
		var seen: Vector2 = derb._camera.unproject_position(Vector3(place.x, 0.0, place.y))
		assert_lt(derb.ground_under(seen).distance_to(place), 0.004)


func test_simo_can_stop_at_any_moment() -> void:
	for when: SlapController.State in [SlapController.State.CHOOSING, SlapController.State.AIMING, SlapController.State.THEIRS]:
		derb.start()
		if when != SlapController.State.CHOOSING:
			await _choose()
		for i: int in 900:
			if derb.state == when:
				break
			if derb.state == SlapController.State.AIMING:
				_strike()
			await get_tree().physics_frame
		assert_eq(derb.state, when)
		derb.stop()
		await _until(SlapController.State.OVER)
		assert_eq(derb.game.count(0) + derb.game.count(1) + derb.game.count(2), 30, "nothing is lost")


func test_the_button_to_stop_is_always_there() -> void:
	derb.start()
	await _until(SlapController.State.CHOOSING)
	var button: Button = derb.get_node("SlapHud").get_node("%StopButton")
	assert_true(button.is_visible_in_tree())
	await _choose()
	await _until(SlapController.State.AIMING)
	assert_true(button.is_visible_in_tree())


func test_everything_stays_on_the_screen() -> void:
	derb.start()
	await _choose()
	await _until(SlapController.State.AIMING)
	derb._inside = 1.0
	derb._place_camera(1.0)
	var screen: Rect2 = get_viewport().get_visible_rect()
	for one: SlapMatch.Sticker in derb._bodies:
		var seen: Vector2 = derb._camera.unproject_position((derb._bodies[one] as Node3D).global_position)
		# Without a window the screen is square. The real one is 16 to 9 and equally high.
		var from_middle: Vector2 = (seen - screen.get_center()).abs() / screen.size.y
		assert_lt(from_middle.x, 0.5 * 16.0 / 9.0 - 0.03)
		assert_lt(from_middle.y, 0.47)


## The arms are long enough, and the hand comes down on the pile or just beside it.
func test_every_hand_reaches_the_pile() -> void:
	derb.start()
	await _choose(1)
	await _until(SlapController.State.AIMING)
	derb._inside = 1.0
	await wait_physics_frames(3)
	var close: float = derb.config.card_size * 0.5 + derb.config.beside
	for who: int in 3:
		var player: CardPlayer = derb._players[who]
		for at: Vector2 in [Vector2.ZERO, Vector2(close, 0.0), Vector2(-close, 0.0), Vector2(0.0, close), Vector2(0.0, -close), derb.config.area]:
			derb._come_near(who, at, 0.0)
			var hand: Transform3D = derb._hand_at(who, at, derb.config.wrist_high, 0.08)
			await player.move_hand(hand, derb._bend_for(who, hand, at), 0.05, 0.0).finished
			await wait_physics_frames(4)
			await wait_process_frames(2)
			assert_lt(player._hands.missing[HandReach.RIGHT], 0.01, "player %d at %s" % [who, at])


func test_the_others_strike_the_pile_or_just_beside_it() -> void:
	derb.game.deal()
	var far: float = 0.0
	for i: int in 300:
		if derb.game.pile.is_empty():
			derb.game.deal()
			derb.game.lay(2)
		var way: SlapMatch.Blow = derb.game.choose(1 + i % 2)
		far = maxf(far, way.at.distance_to(derb.game.pile_place))
	assert_lt(far, derb.config.card_size * 0.5 + derb.config.beside + derb.config.misses_most + 0.001)


## Holding the button and moving the mouse makes the sweep.
func test_the_mouse_makes_the_sweep() -> void:
	derb.start()
	await _choose()
	await _until(SlapController.State.AIMING)
	derb._inside = 1.0
	derb._place_camera(1.0)
	var click: InputEventMouseButton = InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = derb._camera.unproject_position(Vector3.ZERO)
	derb._aiming_input(click)
	assert_eq(derb.state, SlapController.State.CHARGING)
	var move: InputEventMouseMotion = InputEventMouseMotion.new()
	move.position = derb._camera.unproject_position(Vector3(-0.2, 0.0, 0.0))
	derb._aiming_input(move)
	assert_almost_eq(derb._effect, Vector2.LEFT, Vector2.ONE * 0.05)
	derb._show_aim()
	assert_true(derb._arrow.visible)
