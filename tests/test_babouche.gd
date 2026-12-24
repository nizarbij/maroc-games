extends GutTest
## The thrown slippers, on the real main scene.

const STEP: float = 1.0 / 120.0

var run: RunController
var thrower: BaboucheThrower


func before_each() -> void:
	run = (load("res://core/run.tscn") as PackedScene).instantiate()
	add_child_autofree(run)
	run.set_physics_process(false)
	thrower = run.get_node("Special")
	EventBus.jump_requested.emit()


func _run_for(seconds: float) -> void:
	for i: int in roundi(seconds / STEP):
		run._physics_process(STEP)


## A lone obstacle in the player's lane, far from the ones built into the street.
func _obstacle(scene: String, x: float, z: float) -> Obstacle:
	for node: Node in get_tree().get_nodes_in_group(Obstacle.GROUP):
		(node as Obstacle).cleared = true
	return _add(scene, x, z)


## Not part of the street, so its place is set by hand, as the track would.
func _add(scene: String, x: float, z: float) -> Obstacle:
	var obstacle: Obstacle = (load("res://props/greybox/%s.tscn" % scene) as PackedScene).instantiate()
	obstacle.position = Vector3(x, 0.0, z)
	obstacle.lane_x = x
	obstacle.ahead = -z
	run.add_child(obstacle)
	(run.get_node("Track") as GreyboxTrack)._obstacles.append(obstacle)
	return obstacle


func test_a_babouche_clears_the_obstacle_ahead() -> void:
	var obstacle: Obstacle = _obstacle("block", 0.0, -20.0)
	watch_signals(EventBus)
	EventBus.special_requested.emit()
	_run_for(0.4)
	assert_false(obstacle.cleared, "must not hit before it arrives")
	_run_for(0.5)
	assert_true(obstacle.cleared)
	assert_signal_emit_count(EventBus, "habit_corrected", 1)


func test_it_only_hits_its_own_lane() -> void:
	var obstacle: Obstacle = _obstacle("block", 2.0, -20.0)
	EventBus.special_requested.emit()
	_run_for(1.5)
	assert_false(obstacle.cleared)


func test_it_hits_the_nearest_obstacle_only() -> void:
	var near: Obstacle = _obstacle("block", 0.0, -12.0)
	var far: Obstacle = _add("block", 0.0, -20.0)
	EventBus.special_requested.emit()
	_run_for(1.5)
	assert_true(near.cleared)
	assert_false(far.cleared)


func test_fixed_street_parts_stop_it() -> void:
	var obstacle: Obstacle = _obstacle("overhead", 0.0, -15.0)
	watch_signals(EventBus)
	EventBus.special_requested.emit()
	_run_for(1.0)
	assert_false(obstacle.cleared)
	assert_signal_not_emitted(EventBus, "habit_corrected")


func test_the_stock_is_limited_and_grows_with_each_find() -> void:
	_obstacle("block", 0.0, -500.0)
	assert_eq(thrower.count, 4)
	watch_signals(EventBus)
	for i: int in 4:
		assert_true(thrower.throw())
		_run_for(thrower.config.throw_range / thrower.config.throw_speed + 0.1)
	assert_false(thrower.throw(), "nothing left")
	assert_eq(thrower.count, 0, "thrown slippers do not come back")
	assert_signal_emit_count(EventBus, "babouches_empty", 1)
	for i: int in 6:
		EventBus.babouche_found.emit()
	assert_eq(thrower.count, 9, "Simo cannot carry more")


func test_no_more_than_three_fly_at_once() -> void:
	_obstacle("block", 0.0, -500.0)
	for i: int in 3:
		assert_true(thrower.throw())
	assert_false(thrower.throw())
	assert_eq(thrower.count, 1)


func test_throwing_creates_no_nodes() -> void:
	var before: int = run.find_children("*", "", true, false).size()
	for i: int in 6:
		thrower.throw()
		_run_for(1.0)
	assert_eq(run.find_children("*", "", true, false).size(), before)


func test_cleared_obstacles_return_when_the_street_is_reused() -> void:
	var track: GreyboxTrack = run.get_node("Track")
	var obstacle: Obstacle = track.find_children("*", "Obstacle", true, false)[0]
	obstacle.clear()
	assert_true(obstacle.cleared)
	for metres: int in roundi(track.get_child_count() * run.map_config.chunk_length) + 1:
		track.set_distance(metres)
	assert_false(obstacle.cleared)
	assert_true(obstacle.visible)


func test_the_start_tap_does_not_throw() -> void:
	assert_eq(thrower.count, 4)


func test_an_obstacle_two_lanes_wide_blocks_both() -> void:
	var obstacle: Obstacle = _obstacle("block", 1.0, -20.0)
	obstacle.lanes_wide = 2
	assert_true(obstacle.covers(0.0, 2.0))
	assert_true(obstacle.covers(2.0, 2.0))
	assert_false(obstacle.covers(-2.0, 2.0))


func test_animals_move_away_before_the_babouche_arrives() -> void:
	var animal: Obstacle = _obstacle("block", 0.0, -20.0)
	animal.dodges_at = 5.0
	var behind: Obstacle = _add("block", 0.0, -25.0)
	EventBus.special_requested.emit()
	var flying: BaboucheThrower.Slipper = thrower._slippers[0]
	while not animal.cleared and flying.flying:
		_run_for(STEP)
	assert_true(animal.cleared)
	assert_almost_eq(flying.ahead, 15.0, 0.5, "it must never touch the animal")
	_run_for(0.6)
	assert_true(behind.cleared, "the slipper flies on")
