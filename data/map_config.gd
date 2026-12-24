class_name MapConfig
extends Resource
## Everything that makes one map different from another, as plain data.
## Distances are metres, times are seconds, speeds are metres per second.

@export_group("Lanes")
@export_range(1, 6) var lane_count: int = 3
@export var lane_width: float = 2.0

@export_group("Speed")
@export var start_speed: float = 8.0
@export var max_speed: float = 18.0
## Time taken to go from start_speed to max_speed.
@export var speed_ramp_duration: float = 120.0
## Shape of the ramp. X is time (0 to 1), Y is how far between the two speeds (0 to 1).
@export var speed_curve: Curve

@export_group("Chunks")
@export var chunk_length: float = 30.0
@export var view_distance: float = 120.0
## How far behind the player a chunk's far edge goes before the chunk is reused.
@export var recycle_margin: float = 10.0

@export_group("Camera")
@export var camera_height: float = 3.2
@export var camera_distance: float = 5.5
@export var camera_look_ahead: float = 6.0
## Height of the point the camera looks at.
@export var camera_look_height: float = 1.0
## Share of the player's sideways movement that the camera copies.
@export_range(0.0, 1.0) var camera_lateral_follow: float = 0.6
@export var fov_start: float = 65.0
@export var fov_max: float = 75.0

## The picture at the end of the round, from the player's place.
@export var portrait_from: Vector3 = Vector3(0.75, 1.35, 3.3)
@export var portrait_at: Vector3 = Vector3(0.75, 0.98, 0.0)
@export var portrait_fov: float = 42.0
@export var portrait_seconds: float = 1.6

@export_group("Palette")
@export var sky_color: Color = Color.SKY_BLUE
@export var fog_color: Color = Color.WHITE
@export var sun_color: Color = Color.WHITE


## Position from 0 (start speed) to 1 (maximum speed) after `elapsed` seconds.
func speed_ratio_at(elapsed: float) -> float:
	var t: float = clampf(elapsed / speed_ramp_duration, 0.0, 1.0)
	return clampf(speed_curve.sample(t), 0.0, 1.0) if speed_curve else t


func speed_at(elapsed: float) -> float:
	return lerpf(start_speed, max_speed, speed_ratio_at(elapsed))


## Centre of a lane. Lane 0 is on the left and x = 0 is the middle of the street.
func lane_center_x(lane: int) -> float:
	return (lane - (lane_count - 1) / 2.0) * lane_width


## Chunks needed so the street always reaches the view distance.
func chunks_needed() -> int:
	return ceili((view_distance + recycle_margin) / chunk_length) + 1
