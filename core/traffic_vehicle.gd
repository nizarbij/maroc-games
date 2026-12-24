class_name TrafficVehicle
extends Obstacle
## Something that drives while the player comes closer. Its place depends only on how far
## the player still is, so traffic never drifts and always meets the player where the
## chunk was designed: at its own position in the scene.

## Share of the player's speed. 0 is parked, 0.5 is slow traffic, below 0 comes towards the player.
@export_range(-1.0, 0.9) var pace: float = 0.4
## Starts to move when the player is this many metres from the meeting point.
@export var wakes_at: float = 110.0
## Swings from side to side: a driver on the phone, or one who cannot choose a lane.
@export var weave_width: float = 0.0
@export var weave_length: float = 45.0

var _rest: Vector3


func _ready() -> void:
	super()
	_rest = position


func place(from_player: float) -> void:
	var driven: float = -pace * minf(from_player, wakes_at)
	ahead = from_player + driven
	var phase: float = driven / weave_length * TAU
	# Streets with traffic are straight, so ahead is simply -z of the chunk.
	lane_x = _rest.x + sin(phase) * weave_width
	position = _rest + Vector3(sin(phase) * weave_width, 0.0, -driven)
	rotation.y = -atan(cos(phase) * weave_width * TAU / weave_length) if weave_width > 0.0 else 0.0
