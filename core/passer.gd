class_name Passer
extends Node3D
## Somebody who belongs to the street and is never in the way: an artisan at work, a
## neighbour at a door, two friends who talk, people walking along the walls with their bags.
## Only there to be alive. One scene may hold several people: each child is one.

@export var clip: StringName = &"act"
## Metres per second along the street; negative comes towards the player.
@export var walks: float = 0.0
## Speed at which the feet of each person do not slide, in the order of the children.
@export var walk_strides: PackedFloat32Array
@export var run_strides: PackedFloat32Array
## From the middle to the widest point across the street, load included.
@export var half_width: float = 0.26
## Added at both ends for a group that stands or walks in a line along the wall.
@export var half_long: float = 0.0
## Somebody with a big load, or a group, stays along the street when standing, so that nothing
## sticks out into the lanes.
@export var keeps_straight: bool = false
## Not animated beyond this distance, and hidden a little further.
@export var seen_from: float = 55.0
## The noise of the work, heard from nearby.
@export var noise: AudioStream
@export var noise_db: float = -6.0

const TURN_SPEED: float = 5.0

## Set by StreetLife: metres from the start of the run, and across the street.
var metre: float = 0.0
var x: float = 0.0
## False while something is in the way.
var walking: bool = false
## Speed of the walk just now: slower behind somebody slow.
var pace: float = 0.0
## Where it looks, relative to the street.
var facing: float = 0.0
var near: bool = true

var _legs: Array[Legs] = []
var _noise: AudioStreamPlayer3D
var _check: float = 0.0


func _ready() -> void:
	for child: Node in get_children():
		var i: int = _legs.size()
		var legs_of_one: Legs = Legs.new(child, get_instance_id() * 0.37 + i * 1.9)
		legs_of_one.walk_stride = walk_strides[i] if i < walk_strides.size() else 0.0
		legs_of_one.run_stride = run_strides[i] if i < run_strides.size() else 0.0
		legs_of_one.rest_clip = clip
		legs_of_one.rest()
		_legs.append(legs_of_one)
	_check = fposmod(get_instance_id() * 0.013, 0.25)
	if noise != null:
		_noise = AudioStreamPlayer3D.new()
		_noise.stream = noise
		_noise.volume_db = noise_db
		_noise.unit_size = 4.0
		_noise.bus = &"Effects"
		_noise.max_distance = 30.0
		add_child(_noise)


## Puts it at a new place, looking the right way at once.
func appear(at: float, across: float) -> void:
	metre = at
	x = across
	walking = walks != 0.0
	pace = absf(walks)
	facing = _wanted()
	_move_legs()


## Walks on, and turns little by little. Returns true when its place or its turn changed.
func step(delta: float, across: float) -> bool:
	var wanted: float = _wanted()
	var turning: bool = absf(angle_difference(facing, wanted)) > 0.01
	facing = rotate_toward(facing, wanted, TURN_SPEED * delta)
	if walks != 0.0:
		_move_legs()
	if walking:
		metre += signf(walks) * pace * delta
		x = move_toward(x, across, pace * 0.5 * delta)
	return walking or turning


func legs() -> Legs:
	return _legs[0]


## How far it sticks out from the wall behind it. Somebody who stands alone has the back to it.
func depth(of_one: float) -> float:
	return half_width if walks != 0.0 or keeps_straight else of_one


func _move_legs() -> void:
	for each: Legs in _legs:
		each.move(pace if walking else 0.0)


## People models face +z, towards the player. Standing ones look across the street.
func _wanted() -> float:
	if walking or keeps_straight:
		return PI if walks > 0.0 else 0.0
	return -signf(x) * 1.15


func _process(delta: float) -> void:
	_check -= delta
	if _check > 0.0:
		return
	_check = 0.25
	# The player always runs towards -z from the origin.
	near = global_position.z < 9.0 and global_position.length() < seen_from
	visible = near
	for each: Legs in _legs:
		each.set_awake(near)
	if _noise != null and near and not _noise.playing and global_position.length() < 26.0:
		_noise.play()
