class_name RondaConfig
extends CardTableConfig
## Every number of the fourth round, ronda. The table itself is in CardTableConfig.

@export_group("Ronda")
@export var ronda_points: int = 1
@export var tringla_points: int = 5
@export var missa_points: int = 1
## The same card as the one just thrown: the second, the third and the fourth of them.
@export var hit_points: Array[int] = [1, 5, 10]
## Of the 40 cards, each one after these gives a point.
@export var half_of_cards: int = 20

@export_group("What the other player values")
@export var values_hit: float = 2.6
@export var values_missa: float = 2.2
@export var fears_hit: float = 1.6
@export var fears_run: float = 0.9
@export var fears_missa: float = 1.2

@export_group("The table of ronda")
## The taken cards are shown for a moment before they leave.
@export var shown_seconds: float = 0.55
## The game pauses this long for a call: ronda, bount, missa.
@export var call_seconds: float = 0.9
@export var table_at: Vector3 = Vector3(0.0, 0.624, -0.262)
@export var table_gap: Vector2 = Vector2(0.134, 0.202)
## Cards on the table are drawn larger, to look as big as those of your hand.
@export var table_scale: float = 1.16
## The taken cards of the other player.
@export var his_pile_at: Vector3 = Vector3(0.40, 0.624, -0.33)
@export var pile_at: Vector3 = Vector3(0.47, 0.624, -0.03)
