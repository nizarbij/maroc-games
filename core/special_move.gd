class_name SpecialMove
extends Node3D
## What the Special button does. Simo throws a babouche; the taxi flashes and honks.
## Each map puts its own version in the run scene.

@warning_ignore("unused_signal")
signal used


func setup(_map: MapConfig, _mover: LaneMover, _track: GreyboxTrack) -> void:
	pass


func reset() -> void:
	pass


## Returns false when it is not ready.
func use() -> bool:
	return false


func tick(_delta: float) -> void:
	pass
