class_name HezConfig
extends CardTableConfig
## Every number of the eighth round, "hez 2". The table itself is in CardTableConfig.

@export_group("Hez 2")
@export var cards_each: int = 5
## Cards the next player takes for each 2.
@export var bite: int = 2
## What a sota, a caballo and a rey cost in the hand at the end. The others cost their face.
@export var court_cost: int = 10
## The suit of a 7 must be followed until another 7. Else until somebody has followed it once: with
## two players the longer rule made deals of several hundred cards.
@export var call_lasts: bool = false
## A 2 as the last card must first make somebody draw.
@export var last_two_bites: bool = true

@export_group("What the other player values")
## How often he draws although he could play, while both still hold more than `few_cards`.
@export_range(0.0, 1.0) var bluffs: float = 0.08
## For each point a card would cost in the hand.
@export var values_cost: float = 0.12
@export var values_again: float = 1.6
## For each card that could follow the played one.
@export var values_follow: float = 0.5
## A 7 is kept for a bad moment.
@export var keeps_seven: float = 2.4
## A 2 is kept too, until the others have few cards.
@export var keeps_two: float = 0.6
@export var values_bite: float = 3.0
@export var few_cards: int = 2
## A sota cannot be the last card.
@export var fears_sota: float = 4.0

@export_group("The table of hez 2")
## The cards that were played, one over the other.
@export var pile_at: Vector3 = Vector3(0.11, 0.624, -0.29)
@export var pile_scale: float = 1.4
@export var pile_untidy: float = 0.16
## Between two cards that are drawn one after the other.
@export var draw_gap: float = 0.2
@export var shuffle_seconds: float = 0.6
@export var event_seconds: float = 0.8
## Where the cards that are left are turned up before they are paid.
@export var shown_at: Vector3 = Vector3(0.0, 0.632, -0.47)
@export var shown_gap: float = 0.115
@export var shown_width: float = 0.8
