class_name StreetChunk
extends Node3D
## A 30 m piece of street. It is straight, or turns 90 degrees to one side:
## 10 m straight, a quarter circle 10 m long, then 10 m straight.
## tools/art/build_medina.py builds the turning models with the same numbers.

enum Turn { RIGHT = -1, NONE = 0, LEFT = 1 }

const TURN_START: float = 10.0
const TURN_LENGTH: float = 10.0
const TURN_RADIUS: float = TURN_LENGTH / (PI * 0.5)

@export var turn: Turn = Turn.NONE
## From the middle to the walls. Zero is the usual width of the map.
@export var half_width: float = 0.0
## How far from the middle a body can stand on each side, one number every FREE_STEP metres.
## Measured on the model by build_medina.py: goods, steps and walls all count.
@export var free_left: PackedFloat32Array
@export var free_right: PackedFloat32Array

## Metres from the start of the chunk to a large door where a crowd comes out. Zero for none.
@export var door_at: float = 0.0

## The doors of the houses on each wall, in metres from the start of the chunk.
@export var doors_left: PackedFloat32Array
@export var doors_right: PackedFloat32Array

const FREE_STEP: float = 0.5


## Where the middle of the street is after `metres`, and which way it faces.
## Works for any chunk scene: those without this script are straight.
static func pose_on(chunk: Node3D, metres: float) -> Transform3D:
	var way: int = (chunk as StreetChunk).turn if chunk is StreetChunk else Turn.NONE
	if way == Turn.NONE or metres <= TURN_START:
		return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, -metres))
	var angle: float = minf(metres - TURN_START, TURN_LENGTH) / TURN_RADIUS
	var basis: Basis = Basis(Vector3.UP, angle * way)
	var on_arc: Vector3 = Vector3(-way * TURN_RADIUS * (1.0 - cos(angle)), 0.0, -TURN_START - TURN_RADIUS * sin(angle))
	var beyond: float = maxf(0.0, metres - TURN_START - TURN_LENGTH)
	return Transform3D(basis, on_arc + basis * Vector3(0.0, 0.0, -beyond))
