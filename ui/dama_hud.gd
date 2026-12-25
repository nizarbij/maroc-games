class_name DamaHud
extends CardHud
## What only draughts writes on the screen. The frame is that of the card games; the numbers are
## the men that are left.


func _ready() -> void:
	super()
	var own: DamaWords = words
	(%HelpChoose as Label).text = own.dama_help_choose
	(%HelpPlay as Label).text = own.dama_help_move
	(%HelpTouch as Label).text = own.dama_help_cancel


func _write_words() -> void:
	var own: DamaWords = words
	(%Title as Label).text = own.dama_title
	(%Subtitle as Label).text = own.dama_subtitle
	(%Intro as Label).text = own.dama_intro + "\n" + own.dama_rule
	(%ShortButton as Button).text = own.dama_short
	(%LongButton as Button).text = own.dama_long


## The two buttons of the title: 0 for the short game, 1 for the long one.
func _lengths() -> Vector2i:
	return Vector2i(0, 1)


func name_of(who: int) -> String:
	return words.ronda_you if who == 0 else (words as DamaWords).dama_rival


func show_result(won: bool, even: bool, prize: int) -> void:
	var own: DamaWords = words
	show_end(won, prize)
	if even:
		_end_title.text = own.dama_even_title
		_end_title.modulate = GOLD_COLOR
	(%EndReason as Label).text = own.dama_even if even else own.dama_won if won else own.dama_lost
