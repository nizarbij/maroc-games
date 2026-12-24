class_name CharacterConfig
extends Resource
## How a playable character (later, also a vehicle) moves and looks while moving.

@export_group("Lane change")
@export var lane_change_duration: float = 0.18
## 1 is linear. Higher values start faster and settle more softly.
@export var lane_ease_power: float = 2.0
@export var lean_degrees: float = 14.0
## How quickly the body reaches its lean angle. Higher is snappier.
@export var lean_response: float = 25.0

@export_group("Jump")
@export var jump_height: float = 1.6
@export var jump_air_time: float = 0.65
## Downward speed when slide is pressed in the air.
@export var slam_speed: float = 25.0

@export_group("Slide")
@export var slide_duration: float = 0.7
## Body height while sliding, as a share of the standing height.
@export_range(0.1, 1.0) var slide_height_ratio: float = 0.5

@export_group("Collisions")
## Half the length of the body, along the street.
@export var body_half_length: float = 0.3
## How far a body reaches into the next lane, as a share of the lane width.
@export var side_margin: float = 0.12
## A bump throws the player back, then they pick up speed again.
@export var bump_back_distance: float = 2.4
@export var bump_back_time: float = 0.32
@export var bump_recover_time: float = 1.1
## After a bump the player goes to a lane with nothing in it for this many metres.
@export var look_before_stepping: float = 5.0
@export var recoil_degrees: float = 18.0
## Leaving the lane of an obstacle this many seconds before it is a near miss.
@export var near_miss_time: float = 0.42

@export_group("Body")
@export var body_height: float = 1.7
## Seconds to blend from one animation to the next.
@export var pose_blend: float = 0.1
## Distance covered by one full left-right step cycle, at walking pace and flat out.
## Longer strides at high speed keep the legs from spinning.
@export var stride_length: float = 4.2
@export var stride_length_fast: float = 6.6
@export var fast_speed: float = 18.0
## Fit of the slippers on the feet.
@export var shoe_scale: float = 1.15
@export var shoe_forward: float = 0.07


## Constant gravity that gives exactly `jump_height` within `jump_air_time`.
func gravity() -> float:
	return 8.0 * jump_height / (jump_air_time * jump_air_time)


func launch_speed() -> float:
	return 4.0 * jump_height / jump_air_time


func slide_height() -> float:
	return body_height * slide_height_ratio

@export_group("Prize")
## Cream leather, worn with the jabador.
@export var prize_leather: Material
## A little to the side, so that the slit and the sleeve show.
@export var prize_turn: float = 0.32
@export var prize_turn_seconds: float = 1.0
