class_name BiyHud
extends CardHud
## What the marbles write on the screen: the frame of the card games, a third game on the title,
## and the bar for the force.

## Simo says "halal" or "haram".
signal call_pressed

@onready var _call: Button = %CallButton
@onready var _gauge: SlapGauge = %Gauge


func _ready() -> void:
	super()
	var own: BiyWords = words
	(%HelpChoose as Label).text = own.biy_help_aim
	(%HelpPlay as Label).text = own.biy_help_shoot
	(%HelpTouch as Label).text = own.biy_help_target
	(%ThirdButton as Button).pressed.connect(play_pressed.emit.bind(BiyMatch.Kind.HOLE))
	(%FourthButton as Button).pressed.connect(play_pressed.emit.bind(BiyMatch.Kind.CHASE))
	_call.pressed.connect(call_pressed.emit)


func _write_words() -> void:
	var own: BiyWords = words
	(%Title as Label).text = own.biy_title
	(%Subtitle as Label).text = own.biy_subtitle
	(%Intro as Label).text = "\n".join([own.biy_rule_circle, own.biy_rule_row, own.biy_rule_hole, own.biy_rule_chase])
	(%ShortButton as Button).text = own.biy_circle
	(%LongButton as Button).text = own.biy_row
	(%ThirdButton as Button).text = own.biy_hole
	(%FourthButton as Button).text = own.biy_chase


func _lengths() -> Vector2i:
	return Vector2i(BiyMatch.Kind.CIRCLE, BiyMatch.Kind.ROW)


func name_of(who: int) -> String:
	return words.ronda_you if who == 0 else (words as BiyWords).biy_rival


func show_force(at: Vector2, force: float, good: Vector2, works: bool) -> void:
	_gauge.visible = true
	_gauge.position = (at + Vector2(120.0, -_gauge.size.y * 0.75)).clamp(Vector2(20.0, 90.0), _panel.size - _gauge.size - Vector2(20.0, 20.0))
	_gauge.show_force(force, good, works)


## The word to say now, and the share of the time that is left. Empty: nothing to say.
func offer_call(line: String, left: float) -> void:
	_call.visible = line != ""
	_call.text = line
	(_call.get_node("Left") as ColorRect).size.x = _call.size.x * left


func hide_force() -> void:
	_gauge.visible = false


func show_result(won: bool, even: bool, prize: int) -> void:
	var own: BiyWords = words
	show_end(won, prize)
	if even:
		_end_title.text = own.biy_even_title
		_end_title.modulate = GOLD_COLOR
	(%EndReason as Label).text = own.biy_draw if even else own.biy_won if won else own.biy_lost
