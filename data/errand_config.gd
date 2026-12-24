class_name ErrandConfig
extends Resource
## The story of a run: what must be brought, to whom, and before when.

## Metres to the first stop, and between stops.
@export var first_stop: float = 150.0
@export var stop_gap: float = 170.0
@export_range(1, 20) var stop_count: int = 6
@export var points: int = 30
## Seconds on the clock at the start, and given back by each stop.
@export var start_seconds: float = 34.0
@export var seconds_per_stop: float = 15.0
## Given back all the same when the shop was missed.
@export var seconds_when_missed: float = 8.0
## A customer is served from this close to the middle of their lane, in lanes.
@export var reach: float = 0.6
## Where the customer stands, from the middle of the street.
@export var customer_x: float = 2.2
@export var customer_height: float = 0.0
@export var seen_from: float = 90.0

@export_group("Scenes")
@export var marker: PackedScene
@export var customers: Array[PackedScene]

@export_group("Words")
@export_multiline var intro: String
## What to do next, one line per stop.
@export var orders: PackedStringArray
@export var thanks: PackedStringArray
@export var missed: PackedStringArray
@export var late_title: String = "TROP TARD !"
@export_multiline var late: String
@export var won_title: String = "MABROUK !"
@export_multiline var won: String
