class_name DebugOverlay
extends CanvasLayer
## Performance and run numbers. F3 shows or hides it.

var _speed: float = 0.0
var _distance: float = 0.0
var _chunks: int = 0

@onready var _label: Label = %Stats


func _ready() -> void:
	visible = false
	EventBus.run_progressed.connect(_on_run_progressed)
	EventBus.active_chunks_changed.connect(_on_active_chunks_changed)


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"toggle_debug"):
		visible = not visible


func _process(_delta: float) -> void:
	if not visible:
		return
	_label.text = "\n".join([
		"FPS          %d" % Performance.get_monitor(Performance.TIME_FPS),
		"Draw calls   %d" % Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"Triangles    %d" % Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		"Speed        %.1f m/s" % _speed,
		"Distance     %.0f m" % _distance,
		"Seed         none (Milestone 2)",
		"Chunks       %d" % _chunks,
	])


func _on_run_progressed(distance: float, speed: float) -> void:
	_distance = distance
	_speed = speed


func _on_active_chunks_changed(count: int) -> void:
	_chunks = count
