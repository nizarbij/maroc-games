class_name StreetActor
extends Obstacle
## Somebody or something that StreetLife puts in the player's way, with a habit of its own.
##
## Its place depends only on how far the player still is, never on time. So whatever it does
## on the way, it always meets the player at the metre and in the lane that were planned,
## and a run can be tested without a screen.

enum Habit {
	STANDS,     ## Stays where it is, or walks along the street with `pace`.
	CROSSES,    ## Walks across the street and is in its lane when the player arrives.
	FOLLOWS,    ## Steps in front of the player, whatever the lane, until `settles_at`.
	STEPS_BACK, ## Sees the player and presses against the wall by itself.
	OVERTAKES,  ## Comes from behind, faster than the player.
	FALLS,      ## Drops from a roof into its lane.
	MERGES,     ## Drives in the next lane, then changes without a signal.
	BRAKES,     ## Drives, then stops dead.
}

## The brief asks for 0.8 s between a warning and a change of lane.
const WARNING_SECONDS: float = 0.9

@export_group("Habit")
@export var habit: Habit = Habit.STANDS
## Share of the player's speed. 0 stands, 0.5 is slow traffic, below 0 comes towards the
## player, above 1 overtakes.
@export_range(-1.0, 2.5) var pace: float = 0.0
## Starts to move when the player is this many metres from the meeting point.
@export var wakes_at: float = 110.0
## CROSSES: metres walked sideways for each metre the player runs. FOLLOWS: the same.
@export var sidestep: float = 0.14
## Metres before the meeting point where it stops following, steps back, lands or has merged.
@export var settles_at: float = 9.0
## Swings from side to side: a driver on the phone, or one who cannot choose a lane.
@export var weave_width: float = 0.0
@export var weave_length: float = 45.0
## Turns with the way it walks, for people who cross.
@export var turns_to_walk: bool = true
## How high it falls from.
@export var falls_from: float = 5.2

@export_group("When cleared")
## Drivers move to the next free lane, or onto the kerb. People go to the wall.
@export var is_vehicle: bool = false
## Vehicles also pull forwards while they make room.
@export var pulls_ahead: float = 0.0

@export_group("Sound")
## Heard when it speaks: a bray, a horn, a bell.
@export var voice: AudioStream

## Set by StreetLife for each appearance.
var meets_at: float = 0.0
var lane_width: float = 1.35
var side: float = 1.0
var from_x: float = 0.0
var escape_x: float = 0.0
var words: String = ""
## The lane in which it meets the player.
var meets_x: float = 0.0
## Its own turn, before the street turns it.
var facing: float = 0.0
## How far along the street it is from its meeting point. Frozen once it has cleared the
## way: somebody who stands against a wall does not slide along with the player.
var offset: float = 0.0
## How far to each side it can walk before the wall.
var room_left: float = 2.0
var room_right: float = 2.0
## Already bumped into: lets the player through from then on.
var yielding: bool = false
## Given by StreetLife: finds an empty place along a wall for somebody who clears the way.
## (metre, side, half width of the body) -> Vector2(metre, x)
var find_room: Callable
## For those who come out of a house: the side of the door, and how far the wall is.
var door_side: float = 1.0
var door_wall: float = 2.4

const TURN_SPEED: float = 9.0
## Half a player and half a person: closer than this, their bodies meet.
const BODY_REACH: float = 0.45

var _x: float = 0.0
var _last: float = INF
var _old_x: float = 0.0
var _old_offset: float = 0.0
var _speed: float = 0.0
var _visual: Array[Node3D] = []


func _ready() -> void:
	super()
	for child: Node in get_children():
		if child is Node3D:
			_visual.append(child as Node3D)


## Puts it at a new meeting point. `to_wall` is where it goes when it clears the way.
func appear(metre: float, x: float, from_side: float, to_wall: float) -> void:
	meets_at = metre
	lane_x = x
	_x = x
	side = from_side
	escape_x = to_wall
	_last = INF
	_speed = 0.0
	yielding = false
	reset()
	facing = 0.0


## How far along the street it is from its meeting point, when the player is `d` metres away.
func offset_at(d: float) -> float:
	match habit:
		Habit.BRAKES:
			return pace * maxf(0.0, minf(d, wakes_at) - settles_at) * -1.0
		_:
			return -pace * minf(d, wakes_at)


## Moves to where it is when the player is `d` metres from the meeting point.
func act(d: float, player_x: float, delta: float) -> void:
	if not cleared or is_vehicle:
		offset = offset_at(d)
	ahead = d + offset
	var first: bool = _last == INF
	var turn: float = 0.0
	match habit:
		Habit.CROSSES:
			if not cleared:
				_x = clampf(meets_x + side * sidestep * d, -room_left, room_right)
				lane_x = _x
				if turns_to_walk:
					turn = -PI * 0.5 * side
		Habit.FOLLOWS:
			if not cleared and ahead > settles_at and not first:
				_x = clampf(move_toward(_x, player_x, sidestep * maxf(0.0, _last - d)), -room_left, room_right)
				lane_x = _x
		Habit.STEPS_BACK:
			if not cleared and ahead < settles_at:
				clear(player_x)
		Habit.FALLS:
			var left: float = clampf((ahead - settles_at) / settles_at, 0.0, 1.0)
			for part: Node3D in _visual:
				part.position.y = left * left * falls_from
				part.rotation.x = left * 2.4
				part.visible = ahead < settles_at * 2.0
		Habit.MERGES:
			var done: float = smoothstep(settles_at * 2.1, settles_at, ahead)
			if not cleared:
				lane_x = lerpf(from_x, _x, done)
				turn = sin(done * PI) * 0.16 * signf(from_x - _x)
	if weave_width > 0.0 and not cleared:
		var phase: float = offset_at(d) / weave_length * TAU
		lane_x = _x + sin(phase) * weave_width
		turn = -atan(cos(phase) * weave_width * TAU / weave_length)
	if first or delta <= 0.0:
		_old_x = lane_x
		_old_offset = offset
		facing = turn
	elif not cleared:
		turn = _step(turn, delta)
		facing = rotate_toward(facing, turn, TURN_SPEED * delta) if habit in [Habit.CROSSES, Habit.FOLLOWS] else turn
	_last = d


## Legs follow the ground: they get the speed at which the body really moves.
func _step(turn: float, delta: float) -> float:
	var across: float = (lane_x - _old_x) / delta
	var along: float = (offset - _old_offset) / delta
	_old_x = lane_x
	_old_offset = offset
	var now: float = Vector2(across, along).length()
	match habit:
		Habit.CROSSES:
			# Pushed back by a bump, the player makes the whole street step back a little.
			now *= -1.0 if across * side > 0.0 else 1.0
			if now == 0.0:
				# Waits by the wall, looking at the street.
				turn = 0.0
		Habit.FOLLOWS:
			turn = PI * 0.5 * signf(across) if absf(across) > Legs.STILL else 0.0
		_:
			now *= -1.0 if along * pace < 0.0 else 1.0
	_speed = lerpf(_speed, now, minf(1.0, 14.0 * delta))
	if not is_vehicle:
		for mover: StepAside in _movers:
			mover.walk_at(_speed)
	return turn


## True just before it changes lane or brakes, so that the player can be warned in time.
func about_to_surprise(speed: float) -> bool:
	if cleared:
		return false
	match habit:
		Habit.MERGES:
			return ahead > settles_at and ahead < settles_at * 2.1 + speed * (1.0 - pace) * WARNING_SECONDS
		Habit.BRAKES:
			return ahead > half_length and ahead < settles_at + speed * WARNING_SECONDS
	return false


func comes_from_behind() -> bool:
	return habit == Habit.OVERTAKES


func clear(player_x: float = 0.0) -> void:
	if cleared:
		return
	cleared = true
	for mover: StepAside in _movers:
		var here: Vector3 = mover.position.rotated(Vector3.UP, facing)
		if is_vehicle:
			var way: Vector3 = Vector3(escape_x - lane_x - here.x, 0.0, mover.move_by.z).rotated(Vector3.UP, -facing)
			mover.go_across(way.x, way.z - pulls_ahead)
		elif mover.wall_gap != 0.0:
			var goal: Vector2 = Vector2(meets_at + offset - here.z - mover.move_by.z, signf(escape_x) * (absf(escape_x) - mover.wall_gap))
			if find_room.is_valid():
				goal = find_room.call(goal.x, signf(escape_x), mover.wall_gap)
			# It may have turned, so the way is given in its own axes.
			var way: Vector3 = Vector3(goal.y - lane_x - here.x, 0.0, meets_at + offset - goal.x - here.z).rotated(Vector3.UP, -facing)
			mover.go_across(way.x, way.z)
		else:
			mover.go(either_way and signf(mover.move_by.x) == signf(player_x - lane_x))


func blocks(x: float, width: float, margin: float) -> bool:
	if not cleared:
		return absf(lane_x - x) < width * (0.5 * lanes_wide + margin)
	# Nobody can be bumped into twice, or the player could be held there for ever.
	if yielding:
		return false
	for mover: StepAside in _movers:
		var there: float = lane_x + mover.position.rotated(Vector3.UP, facing).x
		# On the way to the wall only the body itself is solid: nobody is run through.
		if absf(there - x) < (cleared_reach if mover.arrived else BODY_REACH):
			return true
	return false


func set_awake(awake: bool) -> void:
	if awake == visible and awake != top_level:
		return
	visible = awake
	# While hidden it does not turn with the street, which saves work on every step.
	top_level = not awake
	for mover: StepAside in _movers:
		mover.set_awake(awake)

