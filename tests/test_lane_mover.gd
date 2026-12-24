extends GutTest
## Movement rules, checked against the shipped Medina, Simo and input settings.

const STEP: float = 1.0 / 120.0

var map: MapConfig = load("res://maps/medina/medina_config.tres")
var simo: CharacterConfig = load("res://characters/simo_config.tres")
var input: InputConfig = load("res://data/input_default.tres")
var mover: LaneMover


func before_each() -> void:
	mover = LaneMover.new(map, simo, input)


func _run_for(seconds: float) -> void:
	for i: int in roundi(seconds / STEP):
		mover.tick(STEP)


## Ticks until landing and returns the time spent in the air.
func _run_until_grounded() -> float:
	var ticks: int = 0
	while not mover.grounded and ticks < 1000:
		mover.tick(STEP)
		ticks += 1
	return ticks * STEP


# --- Shipped values match the design document ---

func test_shipped_config_matches_the_design() -> void:
	assert_eq(map.lane_count, 3)
	assert_eq(map.lane_width, 1.2)
	assert_eq([map.start_speed, map.max_speed, map.speed_ramp_duration], [8.0, 14.5, 150.0])
	assert_eq([simo.jump_height, simo.jump_air_time], [1.6, 0.65])
	assert_eq([simo.lane_change_duration, simo.slide_duration], [0.18, 0.7])
	assert_eq([input.buffer_time, input.coyote_time], [0.12, 0.08])
	assert_almost_eq(simo.gravity(), 30.3, 0.05)
	assert_almost_eq(simo.launch_speed(), 9.85, 0.05)


# --- Jump ---

func test_jump_height_and_air_time_match_config() -> void:
	mover.request_jump()
	var peak: float = 0.0
	var ticks: int = 0
	while not mover.grounded and ticks < 1000:
		mover.tick(STEP)
		peak = maxf(peak, mover.height)
		ticks += 1
	assert_almost_eq(peak, simo.jump_height, 0.01)
	assert_almost_eq(ticks * STEP, simo.jump_air_time, STEP)
	assert_eq(mover.height, 0.0)


func test_jump_is_the_same_at_other_tick_rates() -> void:
	for rate: int in [30, 60, 144]:
		mover.reset()
		mover.request_jump()
		var ticks: int = 0
		while not mover.grounded and ticks < 1000:
			mover.tick(1.0 / rate)
			ticks += 1
		assert_almost_eq(float(ticks) / rate, simo.jump_air_time, 1.0 / rate + 0.001, "%d Hz" % rate)


func test_no_double_jump() -> void:
	mover.request_jump()
	_run_for(0.2)
	var speed_before: float = mover.vertical_speed
	mover.request_jump()
	assert_eq(mover.vertical_speed, speed_before)


# --- Input buffer and coyote time ---

func test_jump_pressed_just_before_landing_is_remembered() -> void:
	mover.request_jump()
	_run_for(simo.jump_air_time - 0.1)
	watch_signals(mover)
	mover.request_jump()
	_run_for(0.15)
	assert_signal_emit_count(mover, "jumped", 1)


func test_jump_pressed_too_early_is_forgotten() -> void:
	mover.request_jump()
	_run_for(simo.jump_air_time - 0.2)
	watch_signals(mover)
	mover.request_jump()
	_run_for(0.4)
	assert_signal_not_emitted(mover, "jumped")
	assert_true(mover.grounded)


func test_coyote_jump_works_just_after_leaving_an_edge() -> void:
	mover.ground_height = 1.0
	mover.reset()
	mover.ground_height = 0.0
	_run_for(0.06)
	assert_false(mover.grounded)
	mover.request_jump()
	assert_almost_eq(mover.vertical_speed, simo.launch_speed(), 0.001)


func test_coyote_jump_expires() -> void:
	mover.ground_height = 1.0
	mover.reset()
	mover.ground_height = 0.0
	_run_for(0.11)
	mover.request_jump()
	assert_lt(mover.vertical_speed, 0.0)


# --- Slide ---

func test_slide_halves_body_height_for_its_duration() -> void:
	mover.request_slide()
	assert_almost_eq(mover.body_height(), simo.body_height * 0.5, 0.001)
	_run_for(simo.slide_duration - 0.02)
	assert_true(mover.sliding)
	_run_for(0.04)
	assert_false(mover.sliding)
	assert_almost_eq(mover.body_height(), simo.body_height, 0.001)


func test_slide_in_the_air_slams_down_then_slides() -> void:
	mover.request_jump()
	_run_for(simo.jump_air_time / 2.0)
	mover.request_slide()
	assert_lt(_run_until_grounded(), 0.1)
	assert_true(mover.sliding)


func test_jump_cancels_a_slide() -> void:
	mover.request_slide()
	_run_for(0.1)
	mover.request_jump()
	assert_false(mover.sliding)
	assert_false(mover.grounded)


func test_the_last_request_wins() -> void:
	mover.request_jump()
	_run_for(0.3)
	mover.request_slide()
	mover.request_jump()
	_run_until_grounded()
	assert_false(mover.sliding)


# --- Lanes ---

func test_lane_change_takes_the_configured_time() -> void:
	mover.request_lane(1)
	_run_for(simo.lane_change_duration - 0.02)
	assert_lt(mover.lane_x, map.lane_width)
	_run_for(0.03)
	assert_eq(mover.lane_x, map.lane_width)
	assert_almost_eq(mover.lean_amount(), 0.0, 0.001)


func test_lane_change_eases_out() -> void:
	mover.request_lane(1)
	_run_for(simo.lane_change_duration / 2.0)
	assert_gt(mover.lane_x, map.lane_width * 0.6)


func test_cannot_leave_the_street() -> void:
	watch_signals(mover)
	for i: int in 5:
		mover.request_lane(-1)
	_run_for(0.3)
	assert_eq(mover.lane, 0)
	assert_eq(mover.lane_x, -map.lane_width)
	assert_signal_emit_count(mover, "lane_changed", 1)


func test_double_tap_crosses_two_lanes_without_a_jump_in_position() -> void:
	mover.request_lane(-1)
	_run_for(0.3)
	mover.request_lane(1)
	_run_for(0.05)
	var before: float = mover.lane_x
	mover.request_lane(1)
	assert_eq(mover.lane_x, before)
	_run_for(simo.lane_change_duration + 0.01)
	assert_eq(mover.lane_x, map.lane_width)


func test_lanes_can_change_in_the_air_and_while_sliding() -> void:
	mover.request_jump()
	mover.request_lane(1)
	_run_for(0.2)
	assert_false(mover.grounded)
	assert_eq(mover.lane, 2)
	_run_until_grounded()
	mover.request_slide()
	mover.request_lane(-1)
	_run_for(0.2)
	assert_true(mover.sliding)
	assert_eq(mover.lane_x, 0.0)


# --- Speed ---

func test_speed_rises_smoothly_from_start_to_max() -> void:
	assert_eq(mover.speed, map.start_speed)
	var previous: float = map.start_speed
	for second: int in 121:
		var now: float = map.speed_at(second)
		assert_true(now >= previous - 0.0001 and now - previous < 0.2, "second %d" % second)
		previous = now
	assert_almost_eq(map.speed_at(150.0), map.max_speed, 0.001)
	assert_almost_eq(map.speed_at(500.0), map.max_speed, 0.001)
