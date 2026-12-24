class_name RondaConfig
extends Resource
## Every number of the fourth round, the card game on the big square of Marrakech.

@export_group("Rules")
## The two lengths of a game that the title offers. 41 is the real one.
@export var short_game: int = 21
@export var long_game: int = 41
@export var ronda_points: int = 1
@export var tringla_points: int = 5
@export var missa_points: int = 1
## The same card as the one just thrown: the second, the third and the fourth of them.
@export var hit_points: Array[int] = [1, 5, 10]
## Of the 40 cards, each one after these gives a point.
@export var half_of_cards: int = 20
@export var prize_short: int = 20
@export var prize_long: int = 40

@export_group("The other player")
## How often a card is played without thinking.
@export var mistakes: float = 0.25
@export var thinks_least: float = 0.7
@export var thinks_most: float = 1.5
@export var values_hit: float = 2.6
@export var values_missa: float = 2.2
@export var fears_hit: float = 1.6
@export var fears_run: float = 0.9
@export var fears_missa: float = 1.2

@export_group("Cards")
@export var card_size: Vector2 = Vector2(0.105, 0.1635)
@export var deal_seconds: float = 0.24
@export var deal_gap: float = 0.09
@export var throw_seconds: float = 0.26
@export var take_seconds: float = 0.42
## The taken cards are shown for a moment before they leave.
@export var shown_seconds: float = 0.55
@export var after_play: float = 0.25
@export var count_seconds: float = 3.4
## The game pauses this long for a call: ronda, bount, missa.
@export var call_seconds: float = 0.9
@export var lift: float = 0.018
## Between two cards of the hand at the bottom of the screen.
@export var card_gap: float = 0.113
## From the camera to that hand.
@export var hand_at: Vector3 = Vector3(0.0, -0.274, -0.80)
## One card is thinner; this keeps two of them from flickering.
@export var card_thick: float = 0.0009
@export var deck_at: Vector3 = Vector3(-0.46, 0.624, -0.06)
@export var table_at: Vector3 = Vector3(0.0, 0.624, -0.262)
@export var table_gap: Vector2 = Vector2(0.134, 0.202)
## Cards on the table are drawn larger, to look as big as those of your hand.
@export var table_scale: float = 1.16
## The taken cards of the other player.
@export var his_pile_at: Vector3 = Vector3(0.40, 0.624, -0.33)
@export var pile_at: Vector3 = Vector3(0.47, 0.624, -0.03)

@export_group("Hands")
## All of these as the other player sits, on the far side; Simo has them turned round.
## His cards lie face down at the edge of the table, one beside the other, under the left hand.
@export var his_cards_at: Vector3 = Vector3(0.085, 0.631, -0.585)
@export var his_cards_gap: float = 0.060
@export var his_cards_open: float = 0.13
@export var his_cards_scale: float = 0.8
## The wrists, and which way the fingers point: x across, y towards the middle of the table.
@export var left_wrist: Vector3 = Vector3(0.245, 0.665, -0.745)
@export var left_fingers: Vector2 = Vector2(-0.42, 0.9)
@export var right_wrist: Vector3 = Vector3(-0.215, 0.665, -0.745)
@export var right_fingers: Vector2 = Vector2(0.25, 0.97)
@export var fingers_down: float = 0.12
## From the wrist to the finger tips, and how high the wrist is while they hold a card.
@export var hand_long: float = 0.165
@export var hand_high: float = 0.045
## He lays a card down as far as this; from there it slides.
@export var lays_until: float = -0.40
## Degrees the body bends over the table for that.
@export var bends: float = 24.0
@export var grab_seconds: float = 0.28
@export var carry_seconds: float = 0.30
@export var back_seconds: float = 0.42

@export_group("View")
## During the game: from above the table, so that every card is read; of the other player only
## the hands are seen.
@export var view_from: Vector3 = Vector3(0.0, 1.66, -0.06)
@export var view_at: Vector3 = Vector3(0.0, 0.62, -0.31)
@export var field_of_view: float = 50.0
@export var title_from: Vector3 = Vector3(2.15, 1.42, 1.95)
@export var title_at: Vector3 = Vector3(-0.75, 1.02, -0.75)
@export var end_from: Vector3 = Vector3(1.35, 1.35, -1.25)
@export var end_at: Vector3 = Vector3(-0.42, 0.98, 0.8)
@export var title_field_of_view: float = 60.0
@export var view_seconds: float = 0.85
## Degrees of the lamp over the table: narrow during the game, so that the rest stays dim.
@export var lamp_wide: float = 48.0
@export var lamp_narrow: float = 25.0
@export var street_db: float = 0.0
