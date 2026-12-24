extends GutTest
## Every device must produce the same requests.

var reader: PlayerInput


func before_each() -> void:
	reader = PlayerInput.new()
	reader.config = load("res://data/input_default.tres")
	add_child_autofree(reader)
	watch_signals(EventBus)


func _key(code: Key, echo: bool = false) -> void:
	var event: InputEventKey = InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	event.echo = echo
	reader.handle_event(event)


func _button(index: JoyButton) -> void:
	var event: InputEventJoypadButton = InputEventJoypadButton.new()
	event.button_index = index
	event.pressed = true
	reader.handle_event(event)


func _stick(value: float) -> void:
	var event: InputEventJoypadMotion = InputEventJoypadMotion.new()
	event.axis = JOY_AXIS_LEFT_X
	event.axis_value = value
	reader.handle_event(event)


func _touch(pressed: bool, at: Vector2, index: int = 0) -> void:
	var event: InputEventScreenTouch = InputEventScreenTouch.new()
	event.pressed = pressed
	event.position = at
	event.index = index
	reader.handle_event(event)


func _drag(at: Vector2, index: int = 0) -> void:
	var event: InputEventScreenDrag = InputEventScreenDrag.new()
	event.position = at
	event.index = index
	reader.handle_event(event)


func test_keyboard() -> void:
	for code: Key in [KEY_A, KEY_LEFT]:
		_key(code)
		assert_signal_emitted_with_parameters(EventBus, "lane_change_requested", [-1])
	for code: Key in [KEY_D, KEY_RIGHT]:
		_key(code)
		assert_signal_emitted_with_parameters(EventBus, "lane_change_requested", [1])
	for code: Key in [KEY_SPACE, KEY_W, KEY_UP, KEY_S, KEY_DOWN, KEY_E, KEY_SHIFT, KEY_ESCAPE]:
		_key(code)
	assert_signal_emit_count(EventBus, "jump_requested", 3)
	assert_signal_emit_count(EventBus, "slide_requested", 2)
	assert_signal_emit_count(EventBus, "special_requested", 2)
	assert_signal_emit_count(EventBus, "pause_requested", 1)


func test_holding_a_key_counts_once() -> void:
	_key(KEY_D)
	_key(KEY_D, true)
	assert_signal_emit_count(EventBus, "lane_change_requested", 1)


func test_gamepad_buttons() -> void:
	for index: JoyButton in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_START, JOY_BUTTON_DPAD_LEFT]:
		_button(index)
	assert_signal_emit_count(EventBus, "jump_requested", 1)
	assert_signal_emit_count(EventBus, "slide_requested", 1)
	assert_signal_emit_count(EventBus, "special_requested", 1)
	assert_signal_emit_count(EventBus, "pause_requested", 1)
	assert_signal_emitted_with_parameters(EventBus, "lane_change_requested", [-1])


func test_one_stick_push_is_one_lane() -> void:
	for value: float in [0.2, 0.6, 0.9, 1.0, 0.5, 0.8]:
		_stick(value)
	assert_signal_emit_count(EventBus, "lane_change_requested", 1)
	_stick(0.0)
	_stick(1.0)
	assert_signal_emit_count(EventBus, "lane_change_requested", 2)
	_stick(-1.0)
	assert_signal_emitted_with_parameters(EventBus, "lane_change_requested", [-1])


func test_swipes_fire_during_the_drag_and_only_once() -> void:
	var start: Vector2 = Vector2(400, 300)
	_touch(true, start)
	_drag(start + Vector2(400, 10))
	assert_signal_emitted_with_parameters(EventBus, "lane_change_requested", [1])
	_drag(start + Vector2(500, 10))
	_touch(false, start + Vector2(500, 10))
	assert_signal_emit_count(EventBus, "lane_change_requested", 1)
	assert_signal_not_emitted(EventBus, "special_requested")


func test_swipe_up_jumps_and_swipe_down_slides() -> void:
	_touch(true, Vector2(300, 300))
	_drag(Vector2(310, 0))
	_touch(false, Vector2(310, 0))
	assert_signal_emit_count(EventBus, "jump_requested", 1)
	_touch(true, Vector2(300, 0))
	_drag(Vector2(310, 300))
	assert_signal_emit_count(EventBus, "slide_requested", 1)


func test_tap_is_special() -> void:
	_touch(true, Vector2(300, 300))
	_touch(false, Vector2(302, 301))
	assert_signal_emit_count(EventBus, "special_requested", 1)


func test_two_fingers_are_independent() -> void:
	_touch(true, Vector2(100, 300), 0)
	_touch(true, Vector2(500, 300), 1)
	_drag(Vector2(900, 300), 1)
	assert_signal_emit_count(EventBus, "lane_change_requested", 1)
	_drag(Vector2(100, 0), 0)
	assert_signal_emit_count(EventBus, "jump_requested", 1)
