class_name PictureQuality
extends Node
## Keeps the game fluid on this computer: measures the time between two pictures and chooses the
## finest step that stays fluid. Most of it happens behind the title. The time of the graphics
## card alone would lie: it slows its own clock down when it has little to do.

const SAVED: String = "user://picture.cfg"

@export var config: QualityConfig
@export var sun: DirectionalLight3D
@export var world: WorldEnvironment

var step: int = 0

var _view: Viewport
var _times: PackedFloat32Array = []
var _card: PackedFloat32Array = []
var _rest: float = 1.0
var _running: bool = false
## The finest step that has not already proved too slow.
var _best: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_view = get_viewport()
	RenderingServer.viewport_set_measure_render_time(_view.get_viewport_rid(), true)
	EventBus.run_state_changed.connect(func(state: RunController.State) -> void: _running = state == RunController.State.RUNNING)
	var saved: ConfigFile = ConfigFile.new()
	var found: int = saved.get_value("picture", "step", config.first_step) if saved.load(SAVED) == OK else config.first_step
	apply(clampi(found, 0, config.scales.size() - 1))


func _process(delta: float) -> void:
	_rest -= delta
	if _rest > 0.0:
		return
	_times.append(delta * 1000.0)
	_card.append(RenderingServer.viewport_get_measured_render_time_gpu(_view.get_viewport_rid()))
	if _times.size() < config.pictures:
		return
	_times.sort()
	var usual: float = _times[_times.size() / 2]
	_card.sort()
	var card: float = _card[_card.size() / 2]
	_times.clear()
	_card.clear()
	if usual > config.slow_ms and card > usual * config.card_share and step < config.scales.size() - 1:
		_best = step + 1
		_change(step + 1)
	elif usual < config.fast_ms and card < usual * config.card_share and step > _best and not _running:
		_change(step - 1)


func _change(to: int) -> void:
	apply(to)
	var saved: ConfigFile = ConfigFile.new()
	saved.set_value("picture", "step", to)
	saved.save(SAVED)


func apply(to: int) -> void:
	step = to
	_rest = config.rest_seconds if _running else 0.4
	_view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	_view.scaling_3d_scale = config.scales[step]
	_view.msaa_3d = config.edge_samples[step] as Viewport.MSAA
	sun.directional_shadow_max_distance = config.shadow_metres[step]
	world.environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY if config.mirrors[step] else Environment.REFLECTION_SOURCE_DISABLED
