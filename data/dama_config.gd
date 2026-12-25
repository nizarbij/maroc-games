class_name DamaConfig
extends Resource
## Every number of the sixth round: draughts in the courtyard of a riad.

@export_group("Game")
## The two prizes that the title offers: a quick game with fewer men, and the real one.
@export var short_rows: int = 3
@export var long_rows: int = 4
@export var prize_short: int = 20
@export var prize_long: int = 40
@export var prize_draw: int = 5
## Moves of both players with kings only and nothing taken: then nobody can win any more.
@export var quiet_moves: int = 50
## The same when one king alone is hunted by three pieces or less.
@export var lonely_moves: int = 32

@export_group("The other player")
## How many moves he looks ahead, and for how long he may think.
@export var looks_ahead: int = 4
@export var most_seconds: float = 1.6
@export var thinks_least: float = 0.8
## How often he plays any move, without thinking.
@export var mistakes: float = 0.12
@export var worth_man: int = 100
@export var worth_king: int = 290
## For each row a man has gone forward, and for staying in the middle.
@export var worth_row: int = 3
@export var worth_middle: int = 2
## Men on the first row keep the others from a king.
@export var worth_guard: int = 5

@export_group("Board")
@export var middle: Vector3 = Vector3(0.0, 0.636, 0.0)
## One square, in metres.
@export var square: float = 0.045
@export var man_radius: float = 0.0178
@export var man_high: float = 0.0105
@export var light_wood: Color = Color(0.86, 0.66, 0.42)
@export var dark_wood: Color = Color(0.13, 0.065, 0.04)
## Where the taken men are put, on both sides of the board.
@export var taken_at: Vector3 = Vector3(0.295, 0.592, 0.17)
@export var slide_seconds: float = 0.28
@export var jump_seconds: float = 0.30
@export var jump_high: float = 0.05
@export var take_seconds: float = 0.34
@export var after_move: float = 0.20
@export var toast_seconds: float = 0.7

@export_group("Hands")
## As the other player sits, on the far side; Simo has them turned round.
@export var left_wrist: Vector3 = Vector3(0.22, 0.655, -0.44)
@export var left_fingers: Vector2 = Vector2(-0.5, 0.85)
@export var right_wrist: Vector3 = Vector3(-0.22, 0.655, -0.44)
@export var right_fingers: Vector2 = Vector2(0.4, 0.92)
@export var fingers_down: float = 0.12
@export var hand_long: float = 0.15
@export var hand_high: float = 0.06
@export var least_lean: float = 4.0
@export var most_lean: float = 44.0
## The body turns while it bends, the right shoulder first; then it rises from the stool and follows.
@export var twist: float = 0.45
@export var follows_most: float = 0.24
@export var grab_seconds: float = 0.42
@export var back_seconds: float = 0.45

@export_group("View")
@export var view_from: Vector3 = Vector3(0.0, 1.27, 0.54)
@export var view_at: Vector3 = Vector3(0.0, 0.63, -0.07)
@export var field_of_view: float = 48.0
@export var title_from: Vector3 = Vector3(2.55, 1.25, 0.25)
@export var title_at: Vector3 = Vector3(-1.0, 0.92, -0.35)
@export var title_field_of_view: float = 50.0
@export var end_from: Vector3 = Vector3(1.75, 1.30, -0.85)
@export var end_at: Vector3 = Vector3(-0.5, 0.86, 0.25)
@export var view_seconds: float = 0.9
@export var music_db: float = -12.0
