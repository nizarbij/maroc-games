class_name InputConfig
extends Resource
## How forgiving the controls are. Shared by every map and character.

@export_group("Forgiveness")
## A jump or slide pressed slightly too early is remembered for this long.
@export var buffer_time: float = 0.12
## A jump still works for this long after running off an edge.
@export var coyote_time: float = 0.08

@export_group("Touch")
## Finger travel that counts as a swipe, as a share of the screen's shorter side.
@export_range(0.01, 0.5) var swipe_min_fraction: float = 0.06
@export var tap_max_duration: float = 0.25

@export_group("Gamepad stick")
@export_range(0.1, 1.0) var stick_press: float = 0.55
## The stick must come back below this before it can change lane again.
@export_range(0.0, 1.0) var stick_release: float = 0.35
