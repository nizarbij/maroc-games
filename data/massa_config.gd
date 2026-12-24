class_name MassaConfig
extends Resource
## Every number of the third round, the street football between two garages. Metres and seconds.

@export_group("Match")
@export var goals_to_win: int = 5
@export var prize_dirhams: int = 20
@export var kickoff_seconds: float = 0.7
## Everybody runs back to the own side, at most this long.
@export var kickoff_longest: float = 2.2
@export var goal_seconds: float = 1.7

## Where the player on the road waits, on the own side.
@export var kickoff_back: float = 1.2

@export_group("Street")
## From the middle of the street to each shutter.
@export var half_length: float = 5.2
## The two side lines: in front of the children, and the chalk line towards the camera.
@export var far_line: float = -4.4
@export var near_line: float = 2.7
@export var goal_width: float = 3.4
@export var goal_height: float = 2.7
@export var kerb_at: float = 3.1
## A ball is put down this far from the kerb.
@export var kerb_room: float = 0.5
@export var kerb_height: float = 0.13
@export var canopy_height: float = 3.4
@export var canopy_depth: float = 1.2

@export_group("Two against two")
## The street is wider: each pavement, with its garage, stands this much further away.
@export var road_wider: float = 1.5
@export var wide_pass_speed: float = 11.5
@export var wide_view_from: Vector3 = Vector3(0.0, 3.15, 9.9)
@export var wide_view_follow: Vector2 = Vector2(0.30, 0.10)

@export_group("Ball")
@export var ball_radius: float = 0.11
@export var gravity: float = 9.8
## A light ball: the air stops it.
@export var air: float = 0.035
@export var roll: float = 1.5
@export var bounce: float = 0.56
@export var wall_bounce: float = 0.62
## Against the edge of the pavement: what is left of the speed, and how high it hops.
@export var kerb_bounce: float = 0.72
@export var kerb_hop: float = 0.16
## A ball that nobody kicked for so long is played back to the middle.
@export var lost_seconds: float = 2.5
@export var lost_speed: float = 4.5

@export_group("Players")
@export var run_speed: float = 5.4
@export var acceleration: float = 26.0
@export var turn_speed: float = 14.0
@export var reach: float = 0.95
@export var reach_height: float = 1.15
@export var body: float = 0.33
## A leg stretched to stop a low shot.
@export var leg: float = 0.5
@export var leg_height: float = 0.6
@export var tall: float = 1.75
## A button pressed early waits this long for the ball.
@export var button_waits: float = 0.55
@export var kick_rest: float = 0.32
## With nobody touching the arrows, the player goes to the ball alone.
@export var runs_alone: bool = true

@export_group("Ball at the feet")
@export var ball_pace: float = 0.8
@export var dribble_ahead: float = 0.40
## The ball runs ahead and comes back, so many times in a second.
@export var dribble_swing: float = 0.22
@export var dribble_steps: float = 2.6
@export var dribble_pull: float = 17.0
## A touch must be kicked before this.
@export var dead_longest: float = 5.0
## Slower than this on the road, a ball is for both.
@export var slow_ball: float = 2.5
@export var control_reach: float = 0.68
@export var control_height: float = 0.95
## A faster ball bounces off. A pass of the friend may be faster.
@export var control_speed: float = 8.0
## Before the one who kicked may have the ball again.
@export var own_kick_waits: float = 0.35
## With the shoot button held, the player goes on this fast.
@export var aim_pace: float = 0.3
## After a touch, a kick-off or a save, the others stay this far away for so long.
@export var room: float = 1.6
@export var room_seconds: float = 0.6
@export var touch_seconds: float = 0.6

@export_group("Trick and tackle")
@export var trick_seconds: float = 0.34
@export var trick_rest: float = 1.8
@export var trick_pace: float = 1.45
@export var trick_beats: float = 1.7
@export var trick_works: float = 0.75
## The keeper of the others believes the trick this often, and leans at this speed.
@export var trick_fools: float = 0.45
@export var trick_leads: float = 2.4
@export var trick_stun: float = 0.6
@export var tackle_reach: float = 0.72
@export var tackle_works: float = 0.5
## How long somebody must stay close before a tackle.
@export var you_tackle: float = 0.45
@export var tackle_lunge: float = 0.22
@export var lunge_reach: float = 1.35
@export var your_lunge: float = 0.5
@export var failed_tackle: float = 0.6
@export var lost_stun: float = 0.5

@export_group("Kicks")
## The best shot: close, well behind the ball, in front of the garage.
@export var shot_speed: float = 20.0
## The first kick after a goal starts the game softly.
@export var kickoff_speed: float = 6.0
@export var pass_speed_least: float = 5.0
@export var pass_speed_most: float = 9.5
@export var push_speed: float = 6.5
## A shot aims this far inside the posts.
@export var inside_post: float = 0.32
@export var shot_low: float = 0.4
@export var shot_high: float = 1.7
@export var your_error: float = 0.18

## A pass from the road to somebody on the pavement flies this high.
@export var pass_lift: float = 0.62

@export_group("Combos")
## The next move must follow within this time.
@export var combo_seconds: float = 3.2
@export var combo_most: int = 5
## For each move of the combo, a shot is this much faster, and misses this much less.
@export var combo_speeds: float = 0.045
@export var combo_aims: float = 0.12
## From so many moves on the shot burns: the arms of the keeper reach only this share.
@export var fire_from: int = 3
@export var fire_reach: float = 0.72
@export var lift_speed: float = 4.9
@export var lift_ahead: float = 0.45
@export var lift_rest: float = 0.16
## A ball higher than this is hit in the air, up to this height after the own lift.
@export var volley_from: float = 0.42
@export var volley_height: float = 1.75
@export var one_two_seconds: float = 0.8
@export var lifts_often: float = 0.4

@export_group("Power of a shot")
## Full power up to this distance from the garage, the least from the second one on.
@export var strong_until: float = 4.0
@export var weak_from: float = 9.5
@export var far_share: float = 0.8
## Between the line from the foot to the ball and the line from the ball to the garage.
@export var strike_good: float = 25.0
@export var strike_bad: float = 95.0
@export var strike_share: float = 0.38
## Between the shot and the straight line out of the garage.
@export var garage_good: float = 32.0
@export var garage_bad: float = 72.0
@export var garage_share: float = 0.5
## A ball that crosses the shot is harder to hit well.
@export var cross_share: float = 0.82
@export var least_power: float = 0.28
## A bad strike also misses its corner: the error grows by this at no power.
@export var weak_error: float = 1.4

@export_group("Held button and curl")
## Holding the button this long gives the full shot. A tap gives the least one.
@export var charge_seconds: float = 0.45
@export var tap_share: float = 0.6
## Held longer than this, the ball goes over the garage.
@export var charge_too_much: float = 1.35
@export var charge_most: float = 1.8
@export var too_much_height: float = 5.0
## How far a curled ball bends on its way, at most, and how hard the air pushes it.
@export var curl_metres: float = 1.3
@export var curl_push: float = 22.0
@export var curl_speed: float = 0.92
@export var rival_curls: Array[float] = [0.15, 0.25, 0.35, 0.45, 0.55]

@export_group("Keeper")
## In front of the own garage, the keeper plays with the hands.
@export var keeper_zone: float = 2.05
## With a shot on its way, a keeper runs only at this share.
@export var keeper_steps: float = 0.35
@export var arms: float = 0.6
@export var arms_height: float = 2.0
@export var dive_reach: float = 0.9
@export var dive_opens: float = 0.2
@export var dive_seconds: float = 1.05
@export var dive_speed: float = 1.7
## The dive begins this long before the ball arrives.
@export var dive_before: float = 0.32
## Your own dive, with the shoot button: longer arms, and a leap up to so many times faster.
@export var your_dive_reach: float = 1.08
@export var dive_help: float = 1.9
@export var your_steps: float = 0.62
## The keeper keeps the buttons for a moment after a shot.
@export var save_stays: float = 1.2
## Time runs slower while a shot flies to your garage.
@export var save_slow: float = 0.5
@export var hand: float = 0.26
## A slower ball stays in the hands, a faster one is pushed away.
@export var hold_speed: float = 8.5
@export var hold_seconds: float = 0.55

@export_group("Others")
## They prepare a shot for so long.
@export var rival_winds: Array[float] = [0.62, 0.55, 0.48, 0.42, 0.36]
@export var thinks: float = 0.14
## Five numbers: at your first goal they play less well, at the last one better.
## With one touch on the road, they need this long to kick.
@export var rival_first: Array[float] = [0.18, 0.14, 0.1, 0.07, 0.04]
## One against one, they run for a ball on the road unless you are faster by this.
@export var duel_slack: float = 0.35
@export var wander_speed: float = 1.7
## Deeper on their pavement than this, the ball is out of reach from the road.
@export var presses_from: float = 0.8
@export var rival_error: Array[float] = [0.62, 0.53, 0.45, 0.37, 0.3]
@export var rival_speed: Array[float] = [0.85, 0.89, 0.92, 0.95, 0.98]
@export var rival_waits: Array[float] = [0.7, 0.6, 0.5, 0.42, 0.35]
## Before a defender moves to a shot.
@export var rival_reacts: Array[float] = [0.24, 0.21, 0.18, 0.15, 0.12]
@export var you_react: float = 0.12
@export var pass_share: float = 0.45
@export var rival_tackles: Array[float] = [0.6, 0.52, 0.45, 0.38, 0.32]
## At each thought, when somebody comes close.
@export var rival_tricks: Array[float] = [0.05, 0.08, 0.11, 0.14, 0.18]
@export var shoots_often: float = 0.17
## The two of a team change places when the other one is nearer to the garage by this much.
@export var change_places: float = 0.8
## A button pressed to change the player keeps that player for so long.
@export var switch_stays: float = 2.5
## With the ball, both leave the garage with this chance, more when the ball is far up.
@export var both_out: float = 0.3
@export var both_out_far: float = 0.35
@export var plan_seconds: float = 4.0
## They look for a better place before a shot weaker than this, but not for longer than this.
@export var shoots_from: float = 0.6
@export var patience: float = 1.9
## How far in front of its garage a defender waits.
@export var guard_depth: float = 1.0

@export_group("Look")
## Length of the running clip: metres of one loop.
@export var stride: float = 4.0
## The kick clip starts this far, so that the foot meets the ball.
@export var kick_from: float = 0.2
@export var kick_shown: float = 0.42
@export var turns_in: float = 0.07
## The body leans in to reach a ball kicked at arm's length.
@export var lunge_seconds: float = 0.3
@export var foot_ahead: float = 0.42
## Half the width of a standing body: on the edge of the pavement it stands on the higher side.
@export var foot_wide: float = 0.2
## The dotted line shows when the ball is this near.
@export var aim_from: float = 2.4
@export var ball_scale: float = 1.15
## A faster ball leaves a trail.
@export var trail_from: float = 9.0
## The body jumps to a ball in the air.
@export var volley_hop: float = 0.24
@export var stick_pixels: float = 90.0
## The player is told to come closer after a shot weaker than this.
@export var weak_told: float = 0.5

## The foot that goes for the ball of another.
@export var tackle_shown: float = 0.34
## The body leans over in a trick, in degrees.
@export var trick_leans: float = 22.0

@export_group("View")
@export var view_from: Vector3 = Vector3(0.0, 2.75, 7.9)
@export var view_at: Vector3 = Vector3(0.0, 0.85, -0.9)
@export var view_follow: Vector2 = Vector2(0.22, 0.10)
@export var field_of_view: float = 47.0
@export var view_seconds: float = 0.35
@export var shake: float = 0.04
@export var title_from: Vector3 = Vector3(0.2, 1.5, 8.6)
@export var title_at: Vector3 = Vector3(0.1, 1.55, -5.0)

@export var end_from: Vector3 = Vector3(0.7, 1.45, 3.0)
@export var end_at: Vector3 = Vector3(0.9, 1.15, 0.0)

@export_group("Supporters")
## The music. Two songs would have the same loudness: one in the left ear, one in the right.
@export var songs_db: float = -9.0
@export var songs_title_db: float = -5.0
@export var songs_seconds: float = 1.5


## The numbers of the street for so many players on each side.
func for_teams(each: int) -> MassaConfig:
	if each < 2:
		return self
	var wide: MassaConfig = duplicate()
	wide.half_length += road_wider
	wide.kerb_at += road_wider
	wide.strong_until += road_wider
	wide.weak_from += road_wider
	wide.pass_speed_most = wide_pass_speed
	wide.view_from = wide_view_from
	wide.view_follow = wide_view_follow
	return wide


## Where something of the narrow street stands in the wide one: the road is stretched, what
## stands on the pavements moves with them. The far crossing stays as it is.
func widened(place: Vector3) -> Vector3:
	var more: float = road_wider * (1.0 - smoothstep(14.0, 20.0, -place.z))
	var side: float = clampf(place.x / kerb_at, -1.0, 1.0)
	return Vector3(place.x + side * more, place.y, place.z)
