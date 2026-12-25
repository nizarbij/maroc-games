class_name BiyConfig
extends Resource
## Every number of the seventh round: marbles on the earth of a derb.

@export_group("Marbles")
@export var radius: float = 0.0135
## The big marble they shoot with, and the one of the chase.
@export var shooter_radius: float = 0.018
@export var chase_radius: float = 0.0145
## Metres per second for all the force, and how much of it the earth takes each second.
@export var most_speed: float = 3.5
@export var brake: float = 1.5
## What is left of the speed after two marbles meet, and after one meets the edge.
@export var bounce: float = 0.90
@export var edge_bounce: float = 0.30
## No marble rolls further from the middle than this: a rim of earth and feet.
@export var ground: float = 1.75
@export var steps: int = 6

@export_group("Circle and rows")
## Marbles each player has at the beginning, and lays down for each round.
@export var pocket: int = 9
@export var stake: int = 3
## Who has more marbles after so many rounds has won. Who cannot lay down his stake has lost.
@export var most_rounds: int = 3
@export var most_shots: int = 30
## The line they shoot from, "l-lari", as metres from the middle.
@export var line: float = 1.30
## First both throw at the line from so far away. The nearer one begins.
@export var line_throw: float = 1.55
@export var line_good: float = 0.10
@export var line_beside: float = 0.12
@export var circle: float = 0.20
@export var circle_gap: float = 0.095
## About two spans between the two rows, as in the article.
@export var rows_apart: float = 0.36
@export var row_gap: float = 0.17
## Who hits two marbles has so many seconds to say "halal" before the other says "haram".
@export var call_least: float = 0.55
@export var call_most: float = 1.0

@export_group("Hole")
@export var hole: float = 0.055
## Around the hole the ground goes down a little.
@export var slope: float = 0.125
@export var slope_pull: float = 2.3
@export var hole_deep: float = 0.045
## A faster marble jumps over the hole.
@export var falls_below: float = 1.15
## About a metre, as in the article.
@export var hole_line: float = 1.0
@export var hole_stake: int = 2
## The marbles of a handful do not all fly the same: degrees, and share of the speed.
@export var spread: float = 2.6
@export var spread_speed: float = 0.07
@export var most_throws: int = 40

@export_group("Chase")
@export var chase_wins: int = 3
@export var chase_least: float = 1.0
@export var chase_far: float = 0.85

@export_group("Prizes")
## Circle, rows, hole, chase.
@export var prizes: Array[int] = [30, 30, 20, 20]

@export_group("Your hand")
@export var turn_most: float = 40.0
## Degrees each second: slow at first, faster while the key is held.
@export var turn_slow: float = 2.5
@export var turn_fast: float = 24.0
@export var turn_grows: float = 0.9
## Along the line: how far, and metres each second.
@export var side_most: float = 0.5
@export var side_speed: float = 0.35
@export var charge_seconds: float = 0.85
## Nobody holds a marble still. Degrees while aiming, with all the force, and what each second of
## holding adds.
@export var sway: float = 2.2
@export var tremble: float = 4.2
@export var tires: float = 0.6
## The thumb slips: degrees of luck, and more with all the force.
@export var slip: float = 0.12
@export var slip_strong: float = 0.45
## The line of light shows the way of the thumb, not where the marble will arrive.
@export var aim_long: float = 0.20
## Degrees beside the target when Simo begins to aim.
@export var starts_beside: float = 5.0

@export_group("The other player")
## His mistakes, in degrees and in share of the force.
@export var aim_error: float = 1.6
@export var force_error: float = 0.06
@export var throw_error: float = 1.9
@export var thinks_least: float = 0.45
@export var thinks_most: float = 0.85

@export_group("Hands")
@export var behind: float = 0.56
## Simo kneels further back: his own body must not be in his eyes.
@export var behind_own: float = 0.84
@export var beside: float = 0.13
## The fist with the marble on the first finger: how high the marble is, how far the palm turns up,
## how far the hand points down. Below, the same for the hollow hand with a handful.
@export var grip_high: float = 0.062
@export var grip_roll: float = 8.0
@export var grip_down: float = 0.18
@export var cup_high: float = 0.13
@export var cup_roll: float = 72.0
@export var cup_down: float = 0.05
@export var cup_at: Vector3 = Vector3(0.0, 0.083, 0.034)
@export var throw_back: float = 0.10
@export var throw_ahead: float = 0.13
@export var throw_rises: float = 0.9
## Fingers: slow to close, quick to flick.
@export var close_speed: float = 12.0
@export var flick_speed: float = 55.0
@export var twist: float = 0.6
@export var lean_most: float = 78.0
@export var lean_own: float = 24.0
@export var knee_wrist: Vector3 = Vector3(0.24, 0.24, 0.26)
@export var kneel_seconds: float = 0.45
@export var flick_seconds: float = 0.07
@export var room: float = 0.70

@export_group("Pace")
@export var look_seconds: float = 0.7
@export var after_shot: float = 0.35
@export var take_seconds: float = 0.55
@export var toast_seconds: float = 0.8
@export var longest_roll: float = 6.0

@export_group("View")
@export var own_back: float = 0.36
@export var own_high: float = 0.54
## The picture is so much larger than the way from the hand to the target, within these degrees.
@export var own_margin: float = 1.28
@export var own_view_least: float = 34.0
@export var own_view_most: float = 58.0
@export var his_ahead: float = 0.52
@export var his_far: float = 1.25
@export var his_high: float = 0.62
@export var title_from: Vector3 = Vector3(1.75, 0.95, 2.05)
@export var title_at: Vector3 = Vector3(-0.15, 0.53, -0.25)
@export var title_field_of_view: float = 52.0
@export var end_from: Vector3 = Vector3(0.75, 0.95, -0.55)
@export var end_at: Vector3 = Vector3(-0.35, 0.60, 1.2)
@export var view_seconds: float = 0.7
@export var street_db: float = -4.0
