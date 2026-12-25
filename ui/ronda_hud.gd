class_name RondaHud
extends CardHud
## What only ronda writes on the screen.


func _write_words() -> void:
	var own: RondaWords = words
	(%Title as Label).text = own.ronda_title
	(%Subtitle as Label).text = own.ronda_subtitle
	(%Intro as Label).text = own.ronda_intro + "\n" + own.ronda_rule
	(%ShortButton as Button).text = own.ronda_short
	(%LongButton as Button).text = own.ronda_long
	(%HelpTouch as Label).text = own.ronda_help_touch
	(%CountTitle as Label).text = own.ronda_count


func show_count(cards: Array[int], points: Array[int]) -> void:
	_count.visible = true
	for i: int in 2:
		var line: Label = %CountLeft if i == 0 else %CountRight
		line.text = "%s\n%d %s\n%s" % [name_of(i), cards[i], words.ronda_cards, "%d+" % points[i] if points[i] > 0 else "0"]
		line.modulate = GOLD_COLOR if points[i] > 0 else CREAM
