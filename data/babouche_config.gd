class_name BaboucheConfig
extends Resource
## Simo's signature weapon: a pair of slippers he throws at bad habits.

## Slippers at the start of a run. They do not come back: new ones lie on the way.
@export_range(0, 20) var start_count: int = 4
## Simo cannot carry more than this.
@export_range(1, 20) var most: int = 9
## Slippers in one find: a pair.
@export_range(1, 4) var per_find: int = 2
## Slippers in the air at the same time.
@export_range(1, 6) var in_flight: int = 3
## Speed added to the running speed.
@export var throw_speed: float = 32.0
@export var throw_range: float = 45.0
@export var start_height: float = 1.2
@export var arc_height: float = 0.7
## Size in flight. Larger than life, so it is easy to follow.
@export var flight_scale: float = 2.6
@export var spins_per_second: float = 3.0
