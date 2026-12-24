extends Node
## The very first scene. The people of a scene that is built before the first picture was drawn can
## come out torn to pieces on some graphics cards, so nothing is loaded before that.

const FIRST: String = "res://maps/medina/look_test.tscn"


func _ready() -> void:
	for i: int in 3:
		await get_tree().process_frame
	get_tree().change_scene_to_file(FIRST)
