class_name Encounter
extends Resource
## One kind of trouble that can happen in a street, and when StreetLife may use it.

@export var scene: PackedScene
## How often it is chosen, compared with the others.
@export var weight: float = 1.0
## Copies made when the map loads. More copies allow it to be seen more often.
@export_range(1, 6) var copies: int = 2
## First metre where it may appear.
@export var from_metre: float = 0.0
## Fills its row alone, because it moves across lanes or needs room.
@export var alone: bool = false
## Can stand in the lane that is meant to stay free: it can be jumped or slid under,
## or it steps back by itself.
@export var passable: bool = false
## Only in front of a large door (StreetChunk.door_at), where people come out.
@export var from_door: bool = false
## Comes out of the door of a house, on the side of that door.
@export var from_house: bool = false
## Only in the lanes next to the walls.
@export var outer_lanes_only: bool = false
