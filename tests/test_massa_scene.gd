extends GutTest
## Boots the real street of the third round and plays it without a window.

const STEP: float = 1.0 / 60.0

var street: MassaController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	street = (load("res://maps/massa/massa.tscn") as PackedScene).instantiate()
	street.luck = 3
	add_child_autofree(street)
	street.set_physics_process(false)


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


func _run_for(seconds: float, shoots: bool = false) -> void:
	for i: int in roundi(seconds / STEP):
		var me: MassaPlayer = street.game.you
		var has_ball: bool = street.game.phase == MassaMatch.Phase.PLAYING and street.game.in_reach(me)
		var way: Vector2 = Vector2(1.0, 0.0) if has_ball else me.place.direction_to(Vector2(street.game.ball.x, street.game.ball.z))
		street.step(STEP, way if shoots else Vector2.ZERO, false, shoots and has_ball, 1.0, 1.0 if i % 2 == 0 else 0.0, shoots and i % 50 == 0)


func test_one_or_two_in_each_team_are_seen() -> void:
	for each: int in [1, 2]:
		street.start(each)
		var seen: int = 0
		for body: String in ["Simo", "Hamza", "Mehdi", "Anas"]:
			seen += int((street.get_node(body) as Node3D).visible)
		assert_eq(seen, each * 2)
		_run_for(20.0, true)
		street.game.phase = MassaMatch.Phase.MATCH_OVER


func test_bodies_and_ball_stay_with_the_rules() -> void:
	street.start(2)
	for i: int in 40:
		_run_for(0.5, true)
		for k: int in 4:
			var p: MassaPlayer = street.game.players[k]
			var body: Node3D = street._bodies[k]
			if street.game.phase == MassaMatch.Phase.PLAYING and Vector2(body.position.x, body.position.z).distance_to(p.place) > 1.0:
				fail_test("a body left its player")
				return
		if street.game.phase == MassaMatch.Phase.PLAYING:
			if (street.get_node("Ball") as Node3D).position.distance_to(street.game.ball) > 0.01:
				fail_test("the ball is not where the rules say")
				return
	pass_test("together")


func test_five_goals_win_twenty_dirhams_once() -> void:
	street.start(1)
	_run_for(3.0)
	street.game.goals = PackedInt32Array([4, 2])
	street.game.phase = MassaMatch.Phase.PLAYING
	street.game._score(0)
	_run_for(5.0)
	assert_eq(street.game.phase, MassaMatch.Phase.MATCH_OVER)
	assert_eq(Wallet.dirhams, _money + 20)
	assert_true((street.get_node("MassaHud/EndScreen") as Control).visible)


func test_a_lost_match_gives_nothing() -> void:
	street.start(1)
	_run_for(3.0)
	street.game.goals = PackedInt32Array([1, 4])
	street.game.phase = MassaMatch.Phase.PLAYING
	street.game._score(1)
	_run_for(5.0)
	assert_eq(Wallet.dirhams, _money)


func test_the_held_button_charges_and_shoots_on_release() -> void:
	street.start(1)
	while street.game.phase != MassaMatch.Phase.PLAYING:
		_run_for(STEP)
	street._begin_shot()
	assert_true(street._charging)
	for i: int in 20:
		street._physics_process(STEP)
	assert_gt(street._charge, 0.6)
	street._end_shot()
	watch_signals(street.game)
	street._physics_process(STEP)
	assert_false(street._charging)


func test_the_money_is_kept_and_spent() -> void:
	Wallet.add(12, false)
	assert_eq(Wallet.dirhams, _money + 12)
	assert_false(Wallet.spend(_money + 13), "not enough")
	assert_true(Wallet.spend(12))
	assert_eq(Wallet.dirhams, _money)


## In front of the own garage the shoot button is a dive, and time runs normally again afterwards.
func test_the_shoot_button_dives_when_a_shot_comes() -> void:
	street.start(1)
	_run_for(3.0)
	var game: MassaMatch = street.game
	game.phase = MassaMatch.Phase.PLAYING
	game.owner = null
	game.holder = null
	game.you.dive = 0.0
	game.you.rest = 0.0
	game.you.stun = 0.0
	game.you.place = Vector2(-4.4, 0.0)
	game._choose_keepers()
	game._last_team = 1
	game.ball = Vector3(2.5, 0.5, 0.8)
	game.ball_speed = Vector3(-17.0, 2.0, 1.5)
	street._begin_shot()
	assert_true(game.you.diving())
	assert_false(street._charging, "and not a shot")
	street._exit_tree()
	assert_eq(Engine.time_scale, 1.0)


func test_two_against_two_play_in_the_wide_street() -> void:
	for each: int in [1, 2]:
		street.start(each)
		assert_eq((street.get_node("StreetWide") as Node3D).visible, each == 2)
		assert_eq((street.get_node("Street3D") as Node3D).visible, each == 1)
		assert_eq((street.get_node("MassaHud/%RowPass") as Control).visible, each == 2, "the pass key is only for two")
		assert_true((street.get_node("MassaHud/%Keys") as Control).visible)
		_run_for(1.0)
		street.game.phase = MassaMatch.Phase.MATCH_OVER


func test_the_pass_key_gives_the_ball_to_the_friend() -> void:
	street.start(2)
	var me: MassaPlayer = street.game.you
	for i: int in 1200:
		street.step(STEP, me.place.direction_to(Vector2(street.game.ball.x, street.game.ball.z)), false, false, 0.0, 0.0, false)
		me = street.game.you
		if street.game.owner == me and street.game.pass_goes_to() != null:
			break
	assert_eq(street.game.owner, me, "the ball was never reached")
	var friend: MassaPlayer = street.game.pass_goes_to()
	watch_signals(street.game)
	street.game.kicked.connect(func(p: MassaPlayer, _w: int) -> void: assert_eq(p.team, 0), CONNECT_ONE_SHOT)
	street.step(STEP, Vector2.ZERO, true, false, 0.0, 0.0, false)
	assert_signal_emitted(street.game, "kicked")
	assert_eq(friend.team, 0)
	assert_eq(street.game.you, friend, "you play on with the one who gets the ball")
