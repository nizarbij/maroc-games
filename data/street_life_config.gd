class_name StreetLifeConfig
extends Resource
## How full a street is: rows of obstacles, passers-by, coins.

@export var encounters: Array[Encounter]

@export_group("Rows")
## The run starts with this many quiet seconds.
@export var quiet_seconds: float = 5.0
## Seconds of free running between two rows, at the start and once the street is at its worst.
@export var gap_seconds_start: float = 1.45
@export var gap_seconds_worst: float = 0.95
## Never closer than this, in metres.
@export var smallest_gap: float = 7.0
## Metres run before the street is at its worst.
@export var worst_after: float = 900.0
## Chance that a row closes every lane but one, at the start and at the worst.
@export_range(0.0, 1.0) var tight_start: float = 0.25
@export_range(0.0, 1.0) var tight_worst: float = 0.75
## Chance that something passable also stands in the free lane.
@export_range(0.0, 1.0) var passable_chance: float = 0.45
## Rows are planned and shown this far ahead.
@export var seen_from: float = 80.0
## Rows keep this far from a delivery.
@export var stop_clearance: float = 8.0
## A row this close before a large door waits for the crowd that comes out of it.
@export var door_waits: float = 14.0
## The same for a group that comes out of a house.
@export var house_waits: float = 16.0
## No row in a bend, or this soon after it: nobody could see it coming.
@export var after_bend: float = 7.0

@export_group("Street")
## From the middle to the walls, or to the kerb.
@export var half_width: float = 2.75
## Somebody overtaking is announced this many seconds before.
@export var warning_seconds: float = 1.1

@export_group("Passers-by")
@export var passers: Array[PackedScene]
@export var passer_copies: int = 1
## One every so many metres on each side, more or less.
@export var passer_gap: float = 6.0
@export var passer_x: float = 2.2
## No passer-by, nor what they carry, comes closer to the middle of the street than this:
## the outer lane plus the shoulder of the player.
@export var passer_nearest: float = 1.47
## How far somebody who only stands sticks out from the wall behind.
@export var passer_depth: float = 0.19
## Those who walk may come this much closer to the lanes to pass in front of them.
@export var passer_squeeze: float = 0.10
## Room each one keeps from the next, along the street.
@export var passer_room: float = 1.1
## From the middle of a body to its shoulder.
@export var body_half_width: float = 0.3
@export var passer_height: float = 0.0
@export var passer_view: float = 60.0

@export_group("Coins")
## One scene per coin of the kingdom, what each is worth in dirhams, and how many are made.
@export var coin_scenes: Array[PackedScene]
@export var coin_worths: PackedInt32Array = [1, 5, 10]
@export var coin_counts: PackedInt32Array = [30, 6, 4]
@export var coins_in_line: int = 4
## Laid round every bend, where there is nothing else.
@export var coins_in_bend: int = 6
## Chance that a line ends with 5 dirhams.
@export_range(0.0, 1.0) var five_chance: float = 0.4
@export var coin_spacing: float = 1.7
## Chance that the free lane of a row is shown with coins.
@export_range(0.0, 1.0) var coin_chance: float = 0.6
@export var coin_height: float = 0.75
@export var coin_reach: float = 0.7

@export_group("Babouches")
## Slippers lying on the way. The player throws them and must find new ones.
@export var babouche_scene: PackedScene
@export var babouche_copies: int = 4
## Metres between two of them when the player has none left, and when they have plenty.
@export var babouche_gap_empty: float = 22.0
@export var babouche_gap_full: float = 75.0
@export var babouche_plenty: int = 5
@export var babouche_height: float = 0.55

@export_group("Motion")
## Bodies nearer than the first distance move at every picture, then one in 2, 4, 8.
@export var motion_metres: PackedFloat32Array = [13.0, 26.0, 48.0]
## Those further behind the player than this are out of the picture.
@export var motion_behind: float = 5.0

@export_group("Near the camera")
## Things closer to the camera than this are not drawn, and are whole again from the second
## distance on. The player is about 4.6 metres away.
@export var fade_gone_at: float = 2.4
@export var fade_whole_at: float = 4.3
