class_name SlapConfig
extends Resource
## Every number of the fifth round, Ta9 Rba9: stickers slapped over with the bare hand.

@export_group("Rules")
## Each player shows this many stickers and stakes some of them.
@export var album: int = 8
@export var stake: int = 4
@export var prize: int = 20
## When the best two are equal.
@export var prize_shared: int = 10
## Every sticker that turns over belongs to the striker, not only the one aimed at.
## The owner still has to confirm this rule.
@export var all_turned_count: bool = true
## What a sticker is worth: plain, silver, gold.
@export var worth: Array[int] = [1, 2, 3]
## How hard it is to lift, in the same order.
@export var weight: Array[float] = [1.0, 1.28, 1.6]
## How often the others stake each kind.
@export var kinds: Array[float] = [0.55, 0.30, 0.15]

@export_group("The slap")
@export var card_size: float = 0.092
## Half turns of a plain sticker after a perfect slap with all the force.
@export var strength: float = 2.3
## The hand may miss the right spot by about this much, in metres.
@export var spread: float = 0.030
## The flat hand strikes this far outside the raised edge.
@export var beside: float = 0.022
## What is left when the wrong gesture is used.
@export var wrong_gesture: float = 0.30
## Half turns: from the first number the sticker falls on the other side, from the second it goes
## round completely and hides again.
@export var turns_from: float = 0.72
@export var turns_too_far: float = 1.62
## A sticker that did not turn slides, spins, and lies differently afterwards.
@export var slides: float = 0.035
@export var feels_within: float = 0.13

@export_group("The ground")
## Half the width and depth of the place where the stickers lie, and the least distance between two.
@export var area: Vector2 = Vector2(0.235, 0.165)
@export var apart: float = 0.118

@export_group("Your hand")
@export var hand_speed: float = 0.42
## Seconds from no force to all of it; then it goes down again.
@export var charge_seconds: float = 0.80
@export var turn_seconds: float = 20.0

@export_group("The others")
## How far they miss, in metres, and in force.
@export var aim_error: Array[float] = [0.021, 0.026]
@export var force_error: Array[float] = [0.17, 0.21]
@export var wrong_choice: Array[float] = [0.12, 0.2]
@export var thinks_least: float = 0.6
@export var thinks_most: float = 1.3

@export_group("Pace")
@export var raise_seconds: float = 0.30
@export var fall_seconds: float = 0.075
@export var flip_seconds: float = 0.55
@export var shown_seconds: float = 0.95
@export var take_seconds: float = 0.45
@export var after_slap: float = 0.25
@export var lay_seconds: float = 0.5
@export var order_seconds: float = 2.2

@export_group("Hands")
## From the wrist to the middle of the palm, and the height of the wrist on the ground.
@export var palm: float = 0.085
@export var wrist_high: float = 0.030
@export var hover: float = 0.10
@export var raised: float = 0.34
## Degrees the fingers bend for the hollow hand.
@export var hollow: float = 26.0
@export var lean_rest: float = 0.0
@export var lean_slap: float = 14.0

@export_group("View")
@export var view_from: Vector3 = Vector3(0.0, 0.92, 0.46)
@export var view_at: Vector3 = Vector3(0.0, 0.0, -0.045)
@export var field_of_view: float = 44.0
@export var title_from: Vector3 = Vector3(1.75, 1.25, 2.35)
@export var title_at: Vector3 = Vector3(-0.15, 0.62, -0.5)
@export var title_field_of_view: float = 52.0
@export var end_from: Vector3 = Vector3(0.95, 0.95, -1.35)
@export var end_at: Vector3 = Vector3(-0.35, 0.55, 0.75)
@export var view_seconds: float = 0.8
@export var street_db: float = -4.0
