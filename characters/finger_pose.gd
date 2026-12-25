class_name FingerPose
extends Resource
## How the right hand of one person shoots marbles: for each bone of tools/art/add_fingers.py the
## degrees it curls towards the palm (x) and leans aside (y).

## The marble lies on the curled first finger, the thumb is bent behind it.
@export var ready: Dictionary[StringName, Vector2] = {}
## The thumb has shot forward.
@export var flick: Dictionary[StringName, Vector2] = {}
## A hollow hand with a handful, and the same hand after the throw.
@export var cup: Dictionary[StringName, Vector2] = {}
@export var open: Dictionary[StringName, Vector2] = {}
## Where the marble is held, from the wrist: x to the thumb, y along the fingers, z out of the palm.
@export var marble: Vector3
