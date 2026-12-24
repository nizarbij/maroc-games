class_name PlayerInput
extends Node
## Turns keyboard, gamepad and touch events into EventBus requests, so the rest
## of the game never needs to know which device is used.

@export var config: InputConfig

var _stick_direction: int = 0
## Active fingers: touch index -> Touch.
var _touches: Dictionary[int, Touch] = {}


class Touch:
	var start_position: Vector2
	var start_msec: int
	var swiped: bool = false


func _unhandled_input(event: InputEvent) -> void:
	handle_event(event)


func handle_event(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		_handle_touch(event as InputEventScreenTouch)
	elif event is InputEventScreenDrag:
		_handle_drag(event as InputEventScreenDrag)
	elif event is InputEventJoypadMotion:
		_handle_stick(event as InputEventJoypadMotion)
	elif event.is_action_pressed(&"move_left"):
		EventBus.lane_change_requested.emit(-1)
	elif event.is_action_pressed(&"move_right"):
		EventBus.lane_change_requested.emit(1)
	elif event.is_action_pressed(&"jump"):
		EventBus.jump_requested.emit()
	elif event.is_action_pressed(&"slide"):
		EventBus.slide_requested.emit()
	elif event.is_action_pressed(&"special"):
		EventBus.special_requested.emit()
	elif event.is_action_pressed(&"pause"):
		EventBus.pause_requested.emit()


## A stick sends many events while held, so one push must count only once.
func _handle_stick(event: InputEventJoypadMotion) -> void:
	if event.axis != JOY_AXIS_LEFT_X:
		return
	var direction: int = int(signf(event.axis_value))
	if absf(event.axis_value) < config.stick_release:
		_stick_direction = 0
	elif absf(event.axis_value) >= config.stick_press and direction != _stick_direction:
		_stick_direction = direction
		EventBus.lane_change_requested.emit(direction)


func _handle_touch(event: InputEventScreenTouch) -> void:
	if event.pressed:
		var touch: Touch = Touch.new()
		touch.start_position = event.position
		touch.start_msec = Time.get_ticks_msec()
		_touches[event.index] = touch
		return
	var released: Touch = _touches.get(event.index)
	_touches.erase(event.index)
	if released == null or released.swiped or event.canceled:
		return
	var held_seconds: float = (Time.get_ticks_msec() - released.start_msec) / 1000.0
	if held_seconds <= config.tap_max_duration:
		EventBus.special_requested.emit()


## Fires as soon as the finger has moved far enough, without waiting for release.
func _handle_drag(event: InputEventScreenDrag) -> void:
	var touch: Touch = _touches.get(event.index)
	if touch == null or touch.swiped:
		return
	var travel: Vector2 = event.position - touch.start_position
	var screen: Vector2 = get_viewport().get_visible_rect().size
	if travel.length() < minf(screen.x, screen.y) * config.swipe_min_fraction:
		return
	touch.swiped = true
	if absf(travel.x) >= absf(travel.y):
		EventBus.lane_change_requested.emit(int(signf(travel.x)))
	elif travel.y < 0.0:
		EventBus.jump_requested.emit()
	else:
		EventBus.slide_requested.emit()
