class_name TopConfig
extends Resource
## Every number of the second round: the game of tops (trombia) on the roof.

@export_group("Winding the string")
## Seconds of holding the button for a full string.
@export var wind_seconds: float = 2.4
## Released between these two shares, the string holds perfectly.
@export var wind_good_from: float = 0.82
@export var wind_good_to: float = 0.97
## Beyond a full string it slips, and this much is left.
@export var wind_slipped: float = 0.45
## The least string that throws a top at all.
@export var wind_least: float = 0.2

@export_group("Pulling")
## Seconds for the needle to cross the gauge.
@export var needle_seconds: float = 0.85
## Half width of the golden zone, as a share of half the gauge.
@export var needle_gold: float = 0.16
## Without a press, the hand pulls by itself after this long.
@export var needle_patience: float = 6.0

@export_group("Spinning")
## Seconds a perfect throw spins when nobody touches it, and the worst throw.
@export var best_seconds: float = 30.0
@export var worst_seconds: float = 11.0
## A clean pull decides up to this share of the time.
@export var pull_share: float = 0.45
## Outside the chalk circle the roof is rough: the top slows down this many times faster.
@export var outside_drain: float = 4.0
@export var circle_radius: float = 1.45
## The low wall around the players sends the tops back.
@export var wall_radius: float = 1.95
@export var top_radius: float = 0.115
## Turns per second at full speed.
@export var turns: float = 13.0
## Below this share of its speed the top begins to stagger.
@export var stagger_below: float = 0.42
@export var stagger_degrees: float = 30.0
@export var throw_wobble_degrees: float = 16.0
@export var wobble_calms_in: float = 1.6
## The top leans over in a cone, this many times per second when fast, and when slow.
@export var cone_fast: float = 0.7
@export var cone_slow: float = 2.3
@export var fall_degrees: float = 62.0
@export var fall_seconds: float = 0.55

@export_group("Moving")
## Leaning with the arrows, in metres per second per second.
@export var push: float = 2.3
@export var fastest: float = 1.5
## Share of the speed lost every second on the tiles.
@export var drag: float = 0.85
## A free top draws slow curves by itself.
@export var wander: float = 0.45

@export_group("Knocks")
@export var bounce: float = 0.9
## Below this meeting speed it is only a touch.
@export var knock_from: float = 0.25
## Share of a full spin lost per metre per second of the meeting.
@export var knock_loss: float = 0.075
## How much the faster top has the upper hand in a knock. Zero: only the driving counts.
@export var spin_counts: float = 1.6
## The one who drives into the other loses only this share of it.
@export var driver_share: float = 0.35
## Two tops cannot hurt each other again before this.
@export var knock_rest: float = 0.35

@export_group("The other player")
## How well the other winds and pulls, from 0 to 1, in each game of the match.
@export var rival_least: Array[float] = [0.55, 0.65, 0.75]
@export var rival_most: Array[float] = [0.85, 0.95, 1.0]
## Share of the push that the other uses.
@export var rival_push: Array[float] = [0.6, 0.75, 0.9]
## Seconds between two changes of mind.
@export var rival_thinks: float = 0.55
## The other attacks when not more than this share behind, and flees otherwise.
@export var rival_nerve: float = 0.12

@export_group("Smash")
## The winner of the match throws his top on the fallen one. The needle is quicker this time.
@export var smash_needle_seconds: float = 0.62
@export var smash_patience: float = 5.0
## From this quality on, the fallen top breaks.
@export var smash_needed: float = 0.62
## The other player aims for this long, and is this precise.
@export var rival_aims: float = 1.5
@export var rival_smash_least: float = 0.45
## Seconds to enjoy the pieces.
@export var smash_seconds: float = 3.2
## The camera, relative to the fallen top.
@export var smash_from: Vector3 = Vector3(0.12, 0.92, 1.95)
@export var smash_at: Vector3 = Vector3(0.0, 0.30, 0.0)
@export var smash_height: float = 0.62

@export_group("Match")
@export var games_to_win: int = 2
## Dirhams for each game won, and for the whole match.
@export var game_dirhams: int = 5
@export var match_dirhams: int = 5
@export var throw_seconds: float = 0.74
## The moment in the throw when the top leaves the hand, and how high it flies.
@export var release_seconds: float = 0.42
@export var flight_height: float = 0.25
@export var after_game_seconds: float = 3.4

@export_group("Camera")
## Where it stands and what it looks at, for each part of the round.
@export var title_from: Vector3 = Vector3(0.0, 2.1, 4.6)
@export var title_at: Vector3 = Vector3(-0.6, 1.75, -4.0)
@export var wind_from: Vector3 = Vector3(0.25, 1.45, 3.5)
@export var wind_at: Vector3 = Vector3(-0.55, 0.95, -0.2)
@export var spin_from: Vector3 = Vector3(0.0, 1.62, 4.1)
@export var spin_at: Vector3 = Vector3(0.0, 0.62, -0.15)
## Relative to Simo, who stands on the left of the picture.
@export var end_from: Vector3 = Vector3(1.05, 1.45, 2.3)
@export var end_at: Vector3 = Vector3(0.62, 1.12, 0.0)
@export var field_of_view: float = 50.0
@export var view_seconds: float = 0.55
## Share of the way the eye follows the two tops.
@export var follow: float = 0.45
@export var shake: float = 0.03

@export_group("Hand")
## The big top in front of the camera while the string is wound.
@export var hand_top_at: Vector3 = Vector3(0.06, -0.215, -0.92)
@export var hand_top_scale: float = 1.15
## A finger this far from where it touched, in pixels, pushes the top fully.
@export var finger_pixels: float = 110.0
