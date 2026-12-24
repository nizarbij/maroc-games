class_name RunBody
extends Node3D
## What the player sees of themselves during a run: Simo on foot, or a taxi.
## It only shows what the LaneMover decides. The run controller talks to this class,
## so each map can bring its own body.


func setup(_config: CharacterConfig, _mover: LaneMover) -> void:
	pass


func start_running() -> void:
	pass


func update_pose(_delta: float) -> void:
	pass


func stop_running() -> void:
	pass


func play_special() -> void:
	pass


func play_hit() -> void:
	pass


## The clothes won at the end of the round, if this body can wear any.
func wear_prize() -> void:
	pass
