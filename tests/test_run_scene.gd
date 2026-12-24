extends GutTest
## Boots the real main scene and plays it without a window.

const STEP: float = 1.0 / 120.0
## Inner face of the grey-box walls.
const WALL_X: float = 4.0

var run: RunController


func before_each() -> void:
	run = (load("res://core/run.tscn") as PackedScene).instantiate()
	add_child_autofree(run)
	# Stepped by hand so the test never depends on real time.
	run.set_physics_process(false)


func after_each() -> void:
	get_tree().paused = false


func _run_for(seconds: float) -> void:
	for i: int in roundi(seconds / STEP):
		run._physics_process(STEP)


func _chunks() -> Array[Node]:
	return run.get_node("Track").get_children()


func test_waits_for_the_player_then_runs() -> void:
	_run_for(0.5)
	assert_eq(run.state, RunController.State.READY)
	assert_eq(run.mover.distance, 0.0)
	EventBus.jump_requested.emit()
	assert_eq(run.state, RunController.State.RUNNING)
	assert_true(run.mover.grounded, "the start press must not also jump")
	_run_for(1.0)
	assert_almost_eq(run.mover.distance, 8.0, 0.1)


func test_pause_freezes_and_ignores_moves() -> void:
	EventBus.jump_requested.emit()
	EventBus.pause_requested.emit()
	assert_true(get_tree().paused)
	EventBus.lane_change_requested.emit(1)
	assert_eq(run.mover.lane, 1)
	EventBus.pause_requested.emit()
	assert_false(get_tree().paused)
	EventBus.lane_change_requested.emit(1)
	assert_eq(run.mover.lane, 2)


func test_player_stays_at_the_origin_and_the_street_moves() -> void:
	EventBus.jump_requested.emit()
	var player: Node3D = run.get_node("Player")
	var first_chunk: Node3D = _chunks()[0]
	var z_before: float = first_chunk.global_position.z
	_run_for(1.0)
	assert_eq(player.position.z, 0.0)
	assert_almost_eq(first_chunk.global_position.z - z_before, run.mover.distance, 0.001)


func test_street_always_reaches_the_view_distance() -> void:
	var track: GreyboxTrack = run.get_node("Track")
	var length: float = run.map_config.chunk_length
	for step: int in 400:
		track.set_distance(step * 1.7)
		var starts: Array[float] = []
		for chunk: Node3D in _chunks():
			starts.append(chunk.global_position.z)
		starts.sort()
		var gapless: bool = true
		for i: int in range(1, starts.size()):
			gapless = gapless and absf(starts[i] - starts[i - 1] - length) < 0.001
		if not gapless or track.reach() < run.map_config.view_distance or track.reach_behind() < run.map_config.camera_distance:
			fail_test("hole in the street at %.1f m: %s" % [step * 1.7, starts])
			return
	pass_test("no holes")


func test_no_nodes_are_created_while_running() -> void:
	EventBus.jump_requested.emit()
	var before: int = run.find_children("*", "", true, false).size()
	_run_for(30.0)
	assert_eq(run.find_children("*", "", true, false).size(), before)


func test_camera_follows_and_stays_inside_the_walls() -> void:
	EventBus.jump_requested.emit()
	var camera: Camera3D = run.get_node("ChaseCamera")
	assert_almost_eq(camera.position, Vector3(0.0, 2.75, 4.2), Vector3.ONE * 0.001)
	EventBus.lane_change_requested.emit(1)
	for i: int in 60:
		run._physics_process(STEP)
		assert_almost_eq(camera.position.x, run.mover.lane_x * 0.75, 0.001)
	assert_lt(absf(camera.position.x), WALL_X - 1.0)


func test_camera_view_widens_with_speed() -> void:
	var camera: ChaseCamera = run.get_node("ChaseCamera")
	camera.follow(0.0, 0.0)
	assert_almost_eq(camera.fov, 64.0, 0.001)
	camera.follow(0.0, 1.0)
	assert_almost_eq(camera.fov, 74.0, 0.001)


func test_visible_pose_matches_the_rules() -> void:
	EventBus.jump_requested.emit()
	var player: Player = run.get_node("Player")
	var body: Node3D = player.get_node("Body")
	_run_for(0.1)
	assert_eq(player.move, &"run")
	EventBus.slide_requested.emit()
	_run_for(0.3)
	assert_eq(player.move, &"slide")
	assert_almost_eq(body.scale, Vector3.ONE, Vector3.ONE * 0.001, "Simo slides, he never shrinks")
	_run_for(1.0)
	assert_eq(player.move, &"run")
	EventBus.jump_requested.emit()
	_run_for(0.1)
	assert_eq(player.move, &"jump")
	assert_almost_eq(body.scale, Vector3.ONE, Vector3.ONE * 0.001)


func test_the_pause_button_does_not_leak_a_tap_to_the_game() -> void:
	EventBus.jump_requested.emit()
	await wait_process_frames(2)
	var button: Button = run.get_node("RunHud/RunPanel/PauseButton")
	var viewport: Viewport = run.get_viewport()
	watch_signals(EventBus)
	for pressed: bool in [true, false]:
		var touch: InputEventScreenTouch = InputEventScreenTouch.new()
		touch.pressed = pressed
		touch.position = button.get_global_rect().get_center()
		viewport.push_input(touch, true)
	assert_signal_not_emitted(EventBus, "special_requested")


func test_leaving_before_the_curtain_is_open_still_closes_it() -> void:
	var hud: RunHud = run.find_children("*", "RunHud", true, false)[0] as RunHud
	# Only the curtain is watched: the scene must not really change under the test.
	hud.set_process(false)
	hud._leave_for("res://core/run.tscn")
	await wait_seconds(hud.curtain_seconds + hud.curtain_fade_seconds + hud.leave_seconds + 0.3)
	assert_true(hud._curtain.visible, "the curtain must stay down until the next round is ready")
	assert_eq(hud._curtain.modulate.a, 1.0)
