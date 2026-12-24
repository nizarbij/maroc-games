extends GutTest
## Obstacles are solid, hits cost points, and zero points lose the run.

const STEP: float = 1.0 / 120.0

var run: RunController
var track: GreyboxTrack
var _thought: int = 0


func _open(scene: String, luck: int = 0) -> void:
	run = (load(scene) as PackedScene).instantiate()
	if run.has_node("StreetLife"):
		(run.get_node("StreetLife") as StreetLife).fixed_seed = luck
	add_child_autofree(run)
	run.set_physics_process(false)
	track = run.get_node("Track")
	EventBus.jump_requested.emit()


func _run_for(seconds: float) -> void:
	for i: int in roundi(seconds / STEP):
		run._physics_process(STEP)


## Removes everything from the street except one new obstacle.
func _only(scene: String, lane: int, ahead: float) -> Obstacle:
	track._obstacles.clear()
	return _add(scene, lane, ahead)


func _add(scene: String, lane: int, ahead: float) -> Obstacle:
	var obstacle: Obstacle = (load(scene) as PackedScene).instantiate()
	track.get_child(0).add_child(obstacle)
	obstacle.chunk_index = 0
	obstacle.metres = ahead + run.map_config.recycle_margin
	obstacle.lane_x = run.map_config.lane_center_x(lane)
	obstacle.position = Vector3(obstacle.lane_x, 0.0, -obstacle.metres)
	track._obstacles.append(obstacle)
	track.set_distance(run.mover.distance)
	return obstacle


func test_the_player_never_goes_through_an_obstacle() -> void:
	_open("res://core/run.tscn")
	var block: Obstacle = _only("res://props/greybox/block.tscn", 1, 12.0)
	var inside: int = 0
	for i: int in 600:
		run._physics_process(STEP)
		if absf(block.ahead) < 0.4 and absf(run.mover.lane_x - block.lane_x) < 0.8:
			inside += 1
	assert_eq(inside, 0)
	assert_lt(run.score.value, 100)


func test_after_a_bump_the_player_does_not_run_into_the_same_thing_again() -> void:
	_open("res://core/run.tscn")
	_only("res://props/greybox/block.tscn", 1, 12.0)
	watch_signals(EventBus)
	_run_for(6.0)
	assert_signal_emit_count(EventBus, "player_bumped", 1)
	assert_gt(run.mover.distance, 20.0, "the player has passed it, in another lane")


func test_a_bump_sends_the_player_to_the_lane_that_is_free() -> void:
	_open("res://core/run.tscn")
	_only("res://props/greybox/block.tscn", 1, 12.0)
	_add("res://props/greybox/block.tscn", 0, 12.0)
	watch_signals(EventBus)
	_run_for(8.0)
	assert_signal_emit_count(EventBus, "player_bumped", 1)
	assert_eq(run.mover.lane, 2)


func test_a_hit_costs_points_once_and_throws_back() -> void:
	_open("res://core/run.tscn")
	_only("res://props/greybox/block.tscn", 1, 8.0)
	watch_signals(EventBus)
	while run.score.value >= 100:
		run._physics_process(STEP)
	assert_eq(run.score.value, 100 - run.score_config.hit_penalty)
	var at_hit: float = run.mover.distance
	_run_for(0.3)
	assert_lt(run.mover.distance, at_hit - 1.5)
	assert_signal_emit_count(EventBus, "player_bumped", 1)


func test_zero_points_lose_the_run_and_space_starts_again() -> void:
	_open("res://core/run.tscn")
	_only("res://props/greybox/block.tscn", 1, 8.0)
	for lane: int in [0, 2]:
		_add("res://props/greybox/block.tscn", lane, 8.0)
	_run_for(12.0)
	assert_eq(run.score.value, 0)
	assert_eq(run.state, RunController.State.GAME_OVER)
	EventBus.jump_requested.emit()
	assert_eq(run.state, RunController.State.RUNNING)
	assert_eq(run.score.value, 100)
	assert_eq(run.mover.distance, 0.0)


func test_a_babouche_opens_the_way() -> void:
	_open("res://core/run.tscn")
	_only("res://props/greybox/block.tscn", 1, 16.0)
	EventBus.special_requested.emit()
	_run_for(0.8)
	await wait_physics_frames(60)
	_run_for(2.0)
	assert_eq(run.state, RunController.State.RUNNING)
	assert_gt(run.score.value, 100)


func test_changing_lane_into_something_sends_the_player_back() -> void:
	_open("res://core/run.tscn")
	var block: Obstacle = _only("res://props/greybox/block.tscn", 2, 8.0)
	while block.ahead > 0.7:
		run._physics_process(STEP)
	EventBus.lane_change_requested.emit(1)
	_run_for(0.4)
	assert_eq(run.mover.lane, 1)
	assert_almost_eq(run.mover.lane_x, 0.0, 0.01)
	assert_lt(run.score.value, 100)


func test_jumping_over_and_sliding_under_cost_nothing() -> void:
	_open("res://core/run.tscn")
	var hurdle: Obstacle = _only("res://props/greybox/hurdle.tscn", 1, 9.0)
	while hurdle.ahead > 2.4:
		run._physics_process(STEP)
	EventBus.jump_requested.emit()
	_run_for(1.0)
	assert_gte(run.score.value, 100)
	assert_lt(hurdle.ahead, 0.0)
	var beam: Obstacle = _only("res://props/greybox/overhead.tscn", 1, run.mover.distance + 8.0)
	run._physics_process(STEP)
	while beam.ahead > 2.0:
		run._physics_process(STEP)
	EventBus.slide_requested.emit()
	_run_for(0.6)
	assert_gte(run.score.value, 100)
	assert_lt(beam.ahead, 0.0)


func test_being_pushed_back_earns_no_points() -> void:
	var score: RunScore = RunScore.new(load("res://data/score_default.tres"))
	score.reached(50.0)
	score.reached(45.0)
	score.reached(50.0)
	assert_eq(score.value, 105)


func test_the_horn_makes_the_traffic_move_over() -> void:
	_open("res://maps/casablanca/look_test.tscn")
	var taxi: Obstacle = _only("res://maps/casablanca/obstacles/double_parked.tscn", run.mover.lane, 35.0)
	watch_signals(EventBus)
	EventBus.special_requested.emit()
	assert_true(taxi.cleared)
	assert_signal_emit_count(EventBus, "habit_corrected", 1)
	EventBus.special_requested.emit()
	assert_signal_emit_count(EventBus, "habit_corrected", 1, "the horn needs a rest")


func test_the_horn_does_not_reach_another_lane() -> void:
	_open("res://maps/casablanca/look_test.tscn")
	var taxi: Obstacle = _only("res://maps/casablanca/obstacles/double_parked.tscn", 0, 30.0)
	EventBus.special_requested.emit()
	assert_false(taxi.cleared)


func test_the_taxi_is_stopped_by_traffic() -> void:
	_open("res://maps/casablanca/look_test.tscn")
	var van: Obstacle = _only("res://maps/casablanca/obstacles/double_parked.tscn", run.mover.lane, 30.0)
	for i: int in 420:
		run._physics_process(STEP)
		if van.ahead < van.half_length + 1.95 - 0.4:
			fail_test("inside the van")
			return
	assert_lt(run.score.value, 100)


## A player who only changes lane, jumps and slides, and looks one second ahead, gets far without
## losing. People move, so a few hits are allowed; that a lane is always free is checked in test_street_turns.
func test_both_maps_can_be_run_without_the_special_button(p: Array = use_parameters([
		["res://maps/medina/look_test.tscn", 0.0], ["res://maps/medina/look_test.tscn", 60.0], ["res://maps/medina/look_test.tscn", 120.0],
		["res://maps/casablanca/look_test.tscn", 0.0], ["res://maps/casablanca/look_test.tscn", 60.0], ["res://maps/casablanca/look_test.tscn", 120.0]])) -> void:
	var scene: String = p[0]
	if not scene.is_empty():
		_open(scene, 7 + int(p[1]))
		# Seconds already run, so that the later speeds are tried too.
		run.mover.elapsed = p[1]
		var map: MapConfig = run.map_config
		var bumps: Array[String] = []
		EventBus.player_bumped.connect(func(o: Obstacle) -> void: bumps.append("%s at %.0f m, lane %d" % [o.name, run.mover.distance, run.mover.lane]))
		var jumped: Dictionary[Obstacle, bool] = {}
		while run.mover.distance < 720.0 and run.state == RunController.State.RUNNING:
			run._physics_process(STEP)
			_play(map)
		assert_lt(bumps.size(), 5, "%s from second %d: %s" % [p[0], p[1], bumps])
		assert_gt(run.mover.distance, 700.0, scene)


## Thinks like a careful player, ten times per second: counts what will be in each lane when they meet.
func _play(map: MapConfig) -> void:
	var mover: LaneMover = run.mover
	if run._errands != null:
		# This player looks for a way, not for the shops.
		run._errands.seconds_left = 99.0
	_thought += 1
	if _thought % 6 == 0:
		var cost: Array[float] = []
		for lane: int in map.lane_count:
			var here: float = absf(lane - mover.lane) * 0.2
			for obstacle: Obstacle in track.obstacles():
				here += _danger(obstacle, map.lane_center_x(lane), map.lane_width)
			cost.append(here)
		var best: int = cost.find(cost.min())
		if best != mover.lane:
			EventBus.lane_change_requested.emit(signi(best - mover.lane))
	for obstacle: Obstacle in track.obstacles():
		if obstacle.cleared or obstacle.ahead < 0.0 or not obstacle.blocks(mover.lane_x, map.lane_width, 0.1):
			continue
		var left: float = (obstacle.ahead - obstacle.half_length) / maxf(mover.speed, 3.0)
		if obstacle.way_past == Obstacle.WayPast.OVER and left < 0.24:
			EventBus.jump_requested.emit()
		elif obstacle.way_past == Obstacle.WayPast.UNDER and left < 0.25 and not mover.sliding:
			EventBus.slide_requested.emit()


func _danger(obstacle: Obstacle, x: float, lane_width: float) -> float:
	var actor: StreetActor = obstacle as StreetActor
	if obstacle.cleared or obstacle.ahead < -obstacle.half_length - 1.0:
		return 0.0
	if actor != null and actor.comes_from_behind() and obstacle.ahead > 1.0:
		return 0.0
	var pace: float = actor.pace if actor != null and actor.habit != StreetActor.Habit.BRAKES else 0.0
	var seconds: float = (obstacle.ahead - obstacle.half_length - 0.5) / maxf(run.mover.speed * (1.0 - pace), 3.0)
	if seconds > 1.5:
		return 0.0
	var meets: float = actor.meets_x if actor != null and actor.habit != StreetActor.Habit.FOLLOWS else obstacle.lane_x
	if absf(meets - x) >= lane_width * (0.5 * obstacle.lanes_wide + 0.1):
		return 0.0
	return 10.0 - seconds if obstacle.way_past == Obstacle.WayPast.AROUND else 1.0
