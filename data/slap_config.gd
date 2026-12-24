class_name SlapConfig
extends Resource
## Every number of the fifth round, Ta9 Rba9: stickers slapped over with the bare hand.

@export_group("Rules")
## What each player owns at the beginning.
@export var cards: int = 10
## The most one player lays on a pile. All three lay the same number.
@export var most_stake: int = 5
## Dirhams for each sticker the best player owns more than at the beginning.
@export var prize_each: int = 2
## How many stickers are plain, silver, gold. Only their looks.
@export var kinds: Array[float] = [0.55, 0.30, 0.15]

@export_group("The slap")
@export var card_size: float = 0.098
## The hand may miss the right spot by about this much, in metres.
@export var spread: float = 0.034
## The flat hand strikes this far outside the raised edge.
@export var beside: float = 0.022
## Any hand that comes down on the stickers themselves is at least this good: enough for one of
## them, when the force is right.
@export var on_top: float = 0.64
@export var on_top_spread: float = 0.095
## What is left when the wrong gesture is used.
@export var wrong_gesture: float = 0.30
## The right force for one sticker and for the thickest pile, and how far from it still works.
@export var force_one: float = 0.45
@export var force_thick: float = 0.82
@export var force_width: float = 0.19
## The effect: the hand sweeps under a raised edge, and comes straight down on a flat pile. How
## far from the right sweep still helps (a full sweep is 1), and what is left without it.
@export var effect_width: float = 0.75
@export var no_effect: float = 0.62
## A slap this good turns one sticker over. A perfect one turns this share of all the others too.
@export var turns_from: float = 0.5
@export var turns_share: float = 1.5
## The pile slides and lies differently afterwards.
@export var slides: float = 0.03
@export var feels_within: float = 0.16

@export_group("The ground")
## The pile never slides further than this from the middle.
@export var area: Vector2 = Vector2(0.07, 0.05)
## How far a sticker lies turned, in radians, and beside the others, in metres.
@export var untidy: float = 0.32
@export var untidy_place: float = 0.009
@export var thick: float = 0.0026
## How high a raised edge stands, and a sticker jumps.
@export var bow_high: float = 0.036
@export var jump_high: float = 0.16
## The stickers that turned over fall around the pile, this far, and this far apart in radians.
@export var falls_far: float = 0.16
@export var falls_apart: float = 0.62
## Between two stickers while the stake is chosen, and where they lie.
@export var album_gap: float = 0.112
@export var album_z: float = 0.02
## What everybody owns lies beside them.
@export var piles: Array[Vector3] = [Vector3(0.36, 0.003, 0.10), Vector3(-0.29, 0.003, -0.08), Vector3(0.31, 0.003, -0.11)]

@export_group("Your hand")
## Your palm stays this close to the middle of the pile.
@export var aim_far: float = 0.12
@export var hand_speed: float = 0.42
## Seconds from no force to all of it; then it goes down again.
@export var charge_seconds: float = 0.65
## A full sweep of the hand, in metres on the ground, and how fast the arrow keys make it.
@export var sweep: float = 0.075
@export var sweep_speed: float = 4.5

@export_group("The others")
## How far they miss, in metres, and in force.
@export var aim_error: Array[float] = [0.0142, 0.0150]
## Even a bad slap comes down on the pile or just beside it.
@export var misses_most: float = 0.024
@export var force_error: Array[float] = [0.121, 0.130]
@export var effect_error: Array[float] = [0.51, 0.57]
@export var wrong_choice: Array[float] = [0.08, 0.12]
@export var thinks_least: float = 0.45
@export var thinks_most: float = 1.0

@export_group("Pace")
@export var raise_seconds: float = 0.30
@export var fall_seconds: float = 0.075
@export var flip_seconds: float = 0.55
@export var shown_seconds: float = 0.95
@export var take_seconds: float = 0.45
@export var after_slap: float = 0.25
@export var lay_seconds: float = 0.45
@export var lay_apart: float = 0.07
@export var order_seconds: float = 2.2

@export_group("Hands")
## From the wrist to the middle of the palm, and the height of the wrist on the ground.
@export var palm: float = 0.085
@export var wrist_high: float = 0.030
@export var hover: float = 0.10
@export var raised: float = 0.34
## Degrees the fingers bend for the hollow hand.
@export var hollow: float = 26.0
@export var open_hand: float = -9.0
@export var lean_rest: float = 0.0
## The body bends as far as the arm needs, never further than this. The right shoulder comes
## forward by so many degrees for each.
@export var lean_most: float = 80.0
## Simo, seen through his own eyes, would hide the stickers.
@export var lean_own: float = 12.0
@export var twist: float = 0.6
## The left wrist on the knee; the right one is its mirror.
@export var knee_wrist: Vector3 = Vector3(0.24, 0.24, 0.26)
## Compared with Simo: arms and hands of each player.
@export var sizes: Array[float] = [1.0, 1.0, 0.78]
## So far they reach without moving.
@export var easy_reach: float = 0.62
## No further than this, or the knees would cover the stickers.
@export var follows_most: float = 0.08
@export var hand_waits: Vector2 = Vector2(0.075, 0.115)
@export var shake: float = 0.006

@export_group("View")
@export var view_from: Vector3 = Vector3(0.0, 0.92, 0.46)
@export var view_at: Vector3 = Vector3(0.0, 0.0, 0.0)
@export var field_of_view: float = 39.0
@export var title_from: Vector3 = Vector3(1.75, 1.25, 2.35)
@export var title_at: Vector3 = Vector3(-0.15, 0.62, -0.5)
@export var title_field_of_view: float = 52.0
@export var end_from: Vector3 = Vector3(0.05, 1.12, -0.80)
@export var end_at: Vector3 = Vector3(-0.42, 0.62, 0.78)
@export var view_seconds: float = 0.8
@export var street_db: float = -4.0
