class_name VehicleConfig
extends CharacterConfig
## A character that is a car. The lean values of the parent are its body roll.

@export_group("Vehicle")
@export var wheel_radius: float = 0.29
## How far the car points towards the lane it is changing to.
@export var yaw_degrees: float = 9.0
@export var front_wheel_degrees: float = 16.0
## Nose down while braking, nose up during a hop.
@export var brake_dive_degrees: float = 3.5
@export var hop_pitch_degrees: float = 6.0
@export var pitch_response: float = 12.0
## Length of the double flash of the headlights.
@export var flash_seconds: float = 0.6
## The engine's shaking, in metres.
@export var shake_height: float = 0.006
@export var shake_rate: float = 24.0
