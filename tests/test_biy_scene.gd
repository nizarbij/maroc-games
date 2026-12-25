extends GutTest
## Boots the marbles of the derb and plays whole games without a window.

var derb: BiyController
var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	derb = (load("res://maps/biy/biy.tscn") as PackedScene).instantiate()
	derb.luck = 5
	derb.pace = 0.001
	add_child_autofree(derb)


func after_each() -> void:
	get_tree().paused = false
	Wallet.dirhams = _money


func _until(state: BiyController.State, frames: int = 4000) -> void:
	for i: int in frames:
		if derb.state == state or derb.state == BiyController.State.OVER:
			return
		await get_tree().physics_frame


## Simo shoots like Hamza would.
func _shoot() -> void:
	var shot: BiyMatch.Shot = derb.game.choose()
	shot.angle += derb._from.angle_to_point(derb._target) - derb.game.start_place(shot.side).angle_to_point(derb._target) if derb.game.from_line() else 0.0
	shot.side = derb._side
	derb.state = BiyController.State.SHOWING
	derb.shot_chosen.emit(shot)


func test_whole_games_end_and_pay_once() -> void:
	Engine.time_scale = 4.0
	for kind: int in 4:
		var before: int = Wallet.dirhams
		derb.start(kind as BiyMatch.Kind)
		for turn: int in 80:
			await _until(BiyController.State.AIMING)
			if derb.state == BiyController.State.OVER:
				break
			_shoot()
			await get_tree().physics_frame
		assert_eq(derb.state, BiyController.State.OVER)
		assert_eq(Wallet.dirhams, before + (derb.config.prizes[kind] if derb.game.winner == BiyMatch.YOU else 0))
	Engine.time_scale = 1.0


func test_every_marble_of_the_rules_is_seen() -> void:
	for kind: int in 4:
		derb.state = BiyController.State.OVER
		derb.start(kind as BiyMatch.Kind)
		await _until(BiyController.State.AIMING)
		for one: BiyMatch.Marble in derb.game.rolling():
			assert_true(derb._bodies.has(one))
			assert_lt(Vector2(derb._bodies[one].position.x, derb._bodies[one].position.z).distance_to(one.place), 0.001)
		assert_eq((derb.get_node("Pit") as Node3D).visible, kind == BiyMatch.Kind.HOLE)
		assert_ne((derb.get_node("Pit") as Node3D).visible, (derb.get_node("Level") as Node3D).visible, "the ground has no gap")


## The throws at the line are over: Simo shoots at the stake.
func _in_round(kind: BiyMatch.Kind) -> void:
	derb.start(kind)
	await _until(BiyController.State.AIMING)
	derb.game.begin_round(BiyMatch.YOU)
	derb._get_ready(BiyMatch.YOU)
	derb._look_for_target()


func test_the_force_grows_and_the_marble_goes_where_simo_aims() -> void:
	derb.config = derb.config.duplicate()
	derb.game._config = derb.config
	for number: String in ["sway", "tremble", "tires", "slip", "slip_strong"]:
		derb.config.set(number, 0.0)
	await _in_round(BiyMatch.Kind.CIRCLE)
	var way: float = derb._base
	assert_ne(derb._aim, 0.0, "nobody finds the way by himself")
	derb.aim(10.0)
	assert_almost_eq(derb.way(), way + deg_to_rad(10.0), 0.0001)
	derb.aim(500.0)
	assert_almost_eq(derb.way(), way + deg_to_rad(derb.config.turn_most), 0.0001)
	derb.aim(0.0)
	derb.begin_charge()
	await wait_physics_frames(20)
	assert_gt(derb.force(), 0.2)
	derb.let_go()
	await wait_physics_frames(3)
	var own: BiyMatch.Marble = derb.game.shooters[BiyMatch.YOU]
	assert_not_null(own)
	assert_almost_eq(own.speed.angle(), way, 0.01)


func test_the_hand_is_never_still() -> void:
	derb.start(BiyMatch.Kind.CHASE)
	await _until(BiyController.State.AIMING)
	var least: float = INF
	var most: float = -INF
	for i: int in 120:
		await get_tree().physics_frame
		least = minf(least, derb._shaken)
		most = maxf(most, derb._shaken)
	assert_gt(most - least, derb.config.sway)


func test_simo_walks_along_the_line_and_looks_at_another_marble() -> void:
	await _in_round(BiyMatch.Kind.ROW)
	derb.walk_along(0.3)
	assert_eq(derb._from, Vector2(0.3, derb.config.line))
	derb.walk_along(9.0)
	assert_almost_eq(derb._side, derb.config.side_most, 0.001)
	var way: float = derb._base
	derb.next_target()
	assert_ne(derb._base, way)


func test_the_marble_is_held_between_the_thumb_and_the_finger() -> void:
	await wait_physics_frames(6)
	for kind: BiyMatch.Kind in [BiyMatch.Kind.CHASE, BiyMatch.Kind.HOLE]:
		derb.state = BiyController.State.OVER
		derb.start(kind)
		await _until(BiyController.State.AIMING)
		await wait_physics_frames(90)
		for i: int in 3:
			await get_tree().process_frame
		var body: Vector3 = derb._bodies[derb.game.handful[0] if kind == BiyMatch.Kind.HOLE else derb.game.shooters[0]].position
		var skeleton: Skeleton3D = derb._players[0].find_children("*", "Skeleton3D", true, false)[0]
		var tips: Array[Vector3] = []
		skeleton.skeleton_updated.connect(func() -> void:
			tips.assign(["RightThumb3", "RightIndex2", "RightIndex3"].map(func(bone: String) -> Vector3:
				return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin)), CONNECT_ONE_SHOT)
		await get_tree().process_frame
		await get_tree().process_frame
		assert_eq(tips.size(), 3)
		for tip: Vector3 in tips:
			assert_lt(tip.distance_to(body), 0.075, "%s holds it" % BiyMatch.Kind.keys()[kind])


func test_halal_must_come_before_haram() -> void:
	for fast: bool in [true, false]:
		await _in_round(BiyMatch.Kind.ROW)
		derb.config = derb.config.duplicate()
		derb.config.call_least = 0.3
		derb.config.call_most = 0.3
		var one: Vector2 = derb.game.marbles[1].place
		var shot: BiyMatch.Shot = BiyMatch.Shot.new()
		derb.game._config.slip = 0.0
		derb.game._config.slip_strong = 0.0
		shot.angle = (one - derb._from).angle()
		shot.force = 0.95
		derb.state = BiyController.State.SHOWING
		derb.shot_chosen.emit(shot)
		var before: int = derb.game.owned[0]
		for i: int in 200:
			await get_tree().physics_frame
			if derb._call_left > 0.0:
				break
		assert_gt(derb._call_left, 0.0, "two were hit")
		assert_true((derb.get_node("Hud").get_node("%CallButton") as Button).visible)
		if fast:
			derb.call_out()
		else:
			await wait_physics_frames(25)
			assert_eq(derb._call_left, 0.0, "too late")
			derb.call_out()
		await _until(BiyController.State.AIMING, 900)
		assert_eq(derb.game.owned[0] - before, 2 if fast else 1)
		after_each()
		derb.queue_free()
		before_each()


## Wherever a marble may lie: the hand comes to it, and nobody kneels in somebody else.
func test_hands_reach_and_nobody_is_inside_another() -> void:
	await wait_physics_frames(6)
	for i: int in 24:
		var at: Vector2 = Vector2.from_angle(i * TAU / 24.0) * (derb.config.ground if i % 2 == 0 else 0.4)
		for who: int in 2:
			var angle: float = (-at).angle() + 0.4 * sin(i)
			derb._all_go_home()
			derb._kneel(who, at, angle)
			await get_tree().process_frame
			var hand: Transform3D = derb._hand_at(who, at, angle, 0.0)
			assert_lt(derb._players[who].lean_to(hand.origin, 0.0, derb.config.lean_most), derb.config.lean_most, "%d reaches from %s" % [who, at])
			for other: int in 3:
				if other != who:
					assert_gte(derb._players[other].position.distance_to(derb._players[who].position), derb.config.room - 0.01)


func test_the_mouse_aims() -> void:
	derb.start(BiyMatch.Kind.HOLE)
	await _until(BiyController.State.AIMING)
	var there: Vector3 = Vector3(0.05, 0.0, 0.3)
	derb._aim_at(derb._camera.unproject_position(there))
	assert_almost_eq(derb._base + deg_to_rad(derb._aim), (Vector2(there.x, there.z) - derb._from).angle(), 0.01)


func test_leaving_while_a_marble_rolls_is_safe() -> void:
	derb.start(BiyMatch.Kind.CIRCLE)
	await _until(BiyController.State.AIMING)
	_shoot()
	await wait_physics_frames(3)
	assert_eq(derb.state, BiyController.State.ROLLING)
	remove_child(derb)
	await wait_physics_frames(3)
	add_child(derb)
