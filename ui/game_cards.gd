class_name GameCards
extends HFlowContainer
## One picture for each game of the menu, on the first screen. A new game of GameMenu.GAMES
## appears here by itself.

signal chosen(scene: String)

@export var card: PackedScene


func _ready() -> void:
	for i: int in GameMenu.GAMES.size():
		var game: String = GameMenu.GAMES[i]
		var each: Button = card.instantiate()
		each.name = game
		(each.get_node("Picture") as TextureRect).texture = load("res://ui/art/game_%s.jpg" % game)
		(each.get_node("Name") as Label).text = "%d. %s" % [i + 1, Menu.name_of(game)]
		each.pressed.connect(chosen.emit.bind(GameMenu.SCENES[game]))
		each.gui_input.connect(_on_key.bind(each, GameMenu.SCENES[game]))
		add_child(each)


## A button lets its keys go on to the street behind it, where Space and the arrow up start the run.
func _on_key(event: InputEvent, each: Button, scene: String) -> void:
	if event.is_action(&"ui_accept"):
		each.accept_event()
		if event.is_pressed() and not event.is_echo():
			chosen.emit(scene)
	elif event.is_action(&"jump") and (not event.is_action(&"ui_up") or each.find_valid_focus_neighbor(SIDE_TOP) == null):
		each.accept_event()


## The arrows and Space choose too.
func take_focus() -> void:
	(get_child(0) as Button).grab_focus()
