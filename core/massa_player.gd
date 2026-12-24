class_name MassaPlayer
extends RefCounted
## One player of the third round, as the rules see it: a place, a speed and a wish.

enum Want { NOTHING, PASS, SHOOT }

## 0 attacks towards +x, 1 towards -x.
var team: int
var number: int
var place: Vector2
var speed: Vector2 = Vector2.ZERO
## Where the player wants to go: a direction, at most 1 long.
var wish: Vector2 = Vector2.ZERO
var facing: Vector2 = Vector2.RIGHT
var want: Want = Want.NOTHING
var want_left: float = 0.0
## The shot that was asked: how long the button was held (1 is full, more is too much), and the
## corner it curls into (-1 up the street, 1 towards the camera, 0 straight).
var charge: float = 1.0
var spin: float = 0.0
## Until the next kick is possible.
var rest: float = 0.0
## Beaten by a trick, or having lost the ball: almost stands still.
var stun: float = 0.0
## The quick step past somebody: how long it lasts, and until the next one.
var trick_left: float = 0.0
var trick_rest: float = 0.0
var trick_way: Vector2 = Vector2.RIGHT
## How long an opponent has been close enough to take the ball.
var tackle_for: float = 0.0
## How long a loose ball has been within reach.
var near_for: float = 0.0
## How long the ball has been at the feet.
var had_ball: float = 0.0
## Where the player stands when the game starts again.
var home: Vector2 = Vector2.ZERO
## A keeper's dive: -1 up the street, 1 towards the camera, 0 none; and for how long already.
var dive: float = 0.0
var dive_for: float = 0.0
## How fast the body flies aside.
var dive_pace: float = 0.0
## A shot that is prepared: seconds until the kick.
var wind_left: float = 0.0
## How long a shot has been coming to this player's garage.
var shot_for: float = 0.0


func _init(side: int, index: int) -> void:
	team = side
	number = index


func attack() -> float:
	return 1.0 if team == 0 else -1.0


func diving() -> bool:
	return dive != 0.0


func tricking() -> bool:
	return trick_left > 0.0


func ask(what: Want, seconds: float, held: float = 1.0, curl: float = 0.0) -> void:
	want = what
	charge = held
	spin = curl
	want_left = seconds
