class_name Obstacle
extends Node3D
## Something in the way, and solid: the player bumps into it. A babouche or the horn makes
## people and parked things move. Fixed parts of the street stay.

const GROUP: StringName = &"obstacles"

## How the player gets past it without throwing anything.
enum WayPast { AROUND, OVER, UNDER }
## What it sounds like to run into it.
enum Touched { PERSON, THING, VEHICLE }

@export var way_past: WayPast = WayPast.AROUND

## Jumping over needs this height. Sliding under needs a body lower than this.
@export var pass_height: float = 0.45
## Half its length along the street, for collisions.
@export var half_length: float = 0.45
@export var cleared_by_special: bool = true
## People to whom nobody throws a slipper. They make way only for the Baraka.
@export var respected: bool = false
## Steps to whichever side the player is not on.
@export var either_way: bool = false
## Once moved aside it is still solid, this close to its new place.
@export var cleared_reach: float = 0.6
## An obstacle two lanes wide stands on the line between its lanes.
@export_range(1, 3) var lanes_wide: int = 1
## Animals are never hit: they move away while the slipper is still this many metres
## off, and it flies on.
@export var dodges_at: float = 0.0
@export var touched: Touched = Touched.PERSON

@export_group("Words")
## One of these is said on the way, and one once corrected. Kept short: they are read running.
@export var says: PackedStringArray
@export var answers: PackedStringArray
@export var words_height: float = 2.15

var cleared: bool = false
## Set by the track. Metres ahead of the player along the street, and across it.
var ahead: float = 0.0
var lane_x: float = 0.0
## The chunk it was built with, or -1 when StreetLife placed it.
var chunk_index: int = -1
var metres: float = 0.0

var _movers: Array[StepAside] = []


func _ready() -> void:
	add_to_group(GROUP)
	for node: Node in find_children("*", "StepAside", true, false):
		_movers.append(node as StepAside)


## Everyone and everything steps aside. It stops being an obstacle at once.
func clear(player_x: float = 0.0) -> void:
	if cleared:
		return
	cleared = true
	for mover: StepAside in _movers:
		var towards_player: bool = signf(mover.move_by.x) == signf(player_x - lane_x)
		mover.go(either_way and towards_player)


## Puts the obstacle back when its chunk is reused.
func reset() -> void:
	cleared = false
	for mover: StepAside in _movers:
		mover.back()


## Called by the track on every step. Traffic overrides it to drive.
func place(from_player: float) -> void:
	ahead = from_player


## True where the player cannot be. While it steps aside it lets the player pass.
func blocks(x: float, lane_width: float, margin: float) -> bool:
	if not cleared:
		return absf(lane_x - x) < lane_width * (0.5 * lanes_wide + margin)
	for mover: StepAside in _movers:
		if mover.arrived and mover.position.y > -1.0 and absf(lane_x + mover.position.x - x) < cleared_reach:
			return true
	return false


## True when it reaches the player from behind.
func comes_from_behind() -> bool:
	return false


func lets_through(height: float, body_height: float) -> bool:
	match way_past:
		WayPast.OVER:
			return height >= pass_height
		WayPast.UNDER:
			return body_height <= pass_height
	return false


func covers(x: float, lane_width: float) -> bool:
	return absf(lane_x - x) < lane_width * 0.5 * lanes_wide
