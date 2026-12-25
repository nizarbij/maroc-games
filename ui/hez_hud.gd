class_name HezHud
extends CardHud
## What only hez 2 writes on the screen: the button to draw, the four suits, the called suit.

signal draw_pressed
signal suit_chosen(suit: int)

var _suit: int = 0

@onready var _draw: Button = %DrawButton
@onready var _called: Control = %Called
@onready var _chooser: Control = %Chooser
@onready var _suits: Array[Button] = [%Suit0, %Suit1, %Suit2, %Suit3]


func _ready() -> void:
	super()
	_draw.pressed.connect(draw_pressed.emit)
	_draw.visible = false
	_called.visible = false
	_chooser.visible = false
	for suit: int in 4:
		(_suits[suit].get_node("Name") as Label).text = suit_name(suit)
		_suits[suit].pressed.connect(_choose_suit.bind(suit))
		_suits[suit].mouse_entered.connect(_pick_suit.bind(suit))


func _write_words() -> void:
	var own: HezWords = words
	(%Title as Label).text = own.hez_title
	(%Subtitle as Label).text = own.hez_subtitle
	(%Intro as Label).text = own.hez_intro + "\n" + own.hez_rule
	(%ShortButton as Button).text = own.hez_short
	(%LongButton as Button).text = own.hez_long
	(%HelpTouch as Label).text = own.hez_help_draw
	(%CountTitle as Label).text = own.hez_count
	(%ChooserTitle as Label).text = own.hez_which
	(%CalledTitle as Label).text = own.hez_called


func suit_name(suit: int) -> String:
	return words.get("hez_suit_%d" % suit)


func show_game(points: int) -> void:
	super(points)
	offer_draw("")
	show_called(-1)
	_chooser.visible = false


## The button beside the hand; empty words hide it.
func offer_draw(line: String) -> void:
	_draw.visible = line != ""
	_draw.text = line


## The suit that a 7 has called, or -1.
func show_called(suit: int) -> void:
	_called.visible = suit >= 0
	if suit >= 0:
		(%CalledIcon as TextureRect).texture = (_suits[suit].get_node("Icon") as TextureRect).texture
		(%CalledName as Label).text = suit_name(suit)


func ask_suit(first: int) -> void:
	_chooser.visible = true
	_pick_suit(first)


func _pick_suit(suit: int) -> void:
	_suit = suit
	for i: int in 4:
		_suits[i].modulate = Color.WHITE if i == suit else Color(0.6, 0.6, 0.6)
		_suits[i].scale = Vector2.ONE * (1.08 if i == suit else 1.0)


func _choose_suit(suit: int) -> void:
	if _chooser.visible:
		_chooser.visible = false
		suit_chosen.emit(suit)


func on_suit_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"move_left"):
		_pick_suit(maxi(0, _suit - 1))
	elif event.is_action_pressed(&"move_right"):
		_pick_suit(mini(3, _suit + 1))
	elif event.is_action_pressed(&"shoot"):
		_choose_suit(_suit)
	elif event is InputEventKey and event.is_pressed() and not event.is_echo():
		var number: int = (event as InputEventKey).physical_keycode - KEY_1
		if number >= 0 and number < 4:
			_choose_suit(number)


## Here points are bad: they are paid.
func show_count(cards: Array[int], points: Array[int]) -> void:
	_count.visible = true
	for i: int in 2:
		var line: Label = %CountLeft if i == 0 else %CountRight
		line.text = "%s\n%d %s\n%s" % [name_of(i), cards[i], words.ronda_cards, "%d+" % points[i] if points[i] > 0 else "0"]
		line.modulate = LOSS_COLOR if points[i] > 0 else GAIN_COLOR
