class_name CardHud
extends CanvasLayer
## What every card game writes on the screen: title, points, calls, the end. RondaHud and HezHud
## extend it. It only shows and listens: the controller decides.

signal play_pressed(points: int)
signal again_pressed
signal back_pressed

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GAIN_COLOR: Color = Color(0.66, 0.96, 0.58)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)

@export var words: CardWords
@export var config: CardTableConfig
@export var toast_seconds: float = 1.6
@export var curtain_seconds: float = 0.7

## Opens the black curtain. Stopped when the player leaves before it is open, or the two would fight.
var _opening: Tween
var _toast_left: float = 0.0
var _shown: Array[int] = [0, 0]

@onready var _title: Control = %TitleScreen
@onready var _panel: Control = %GamePanel
@onready var _toast: Label = %Toast
@onready var _say: Label = %Say
@onready var _count: Control = %Count
@onready var _end: Control = %EndScreen
@onready var _end_title: Label = %EndTitle
@onready var _curtain: ColorRect = %Curtain
@onready var _points: Array[Label] = [%PointsLeft, %PointsRight]
@onready var _taken: Array[Label] = [%CardsLeft, %CardsRight]


func _ready() -> void:
	_write_words()
	(%HomeButton as Button).text = words.top_back
	(%BackButton as Button).text = words.top_back
	(%AgainButton as Button).text = words.again
	(%NameLeft as Label).text = name_of(0)
	(%NameRight as Label).text = name_of(1)
	(%HelpChoose as Label).text = words.ronda_help_choose
	(%HelpPlay as Label).text = words.ronda_help_play
	(%HelpPause as Label).text = words.help_pause
	(%ShortButton as Button).pressed.connect(play_pressed.emit.bind(_lengths().x))
	(%LongButton as Button).pressed.connect(play_pressed.emit.bind(_lengths().y))
	(%AgainButton as Button).pressed.connect(again_pressed.emit)
	(%HomeButton as Button).pressed.connect(back_pressed.emit)
	(%BackButton as Button).pressed.connect(back_pressed.emit)
	(%PauseButton as Button).pressed.connect(Menu.toggle)
	_title.visible = true
	_panel.visible = false
	_end.visible = false
	_curtain.visible = true
	_opening = create_tween()
	_opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.5)


## The title and the rules of the game.
func _write_words() -> void:
	pass


## The points of the two games that the title offers.
func _lengths() -> Vector2i:
	return Vector2i(config.short_game, config.long_game)


func name_of(who: int) -> String:
	return words.ronda_you if who == 0 else words.ronda_rival


func _process(delta: float) -> void:
	_toast_left = maxf(0.0, _toast_left - delta)
	_toast.visible = _toast_left > 0.0
	_toast.modulate.a = minf(1.0, _toast_left / toast_seconds * 2.5)


func show_game(points: int) -> void:
	_title.visible = false
	_panel.visible = true
	_end.visible = false
	_count.visible = false
	_say.text = ""
	_shown = [0, 0]
	(%Target as Label).text = "%d" % points


## The points, and how many cards each has taken in this deal.
func show_score(points: Array[int], cards: Array[int]) -> void:
	for i: int in 2:
		if points[i] != _shown[i]:
			_points[i].pivot_offset = _points[i].size * 0.5
			var jump: Tween = create_tween()
			jump.tween_property(_points[i], "scale", Vector2.ONE * 1.5, 0.1)
			jump.tween_property(_points[i], "scale", Vector2.ONE, 0.35)
			_shown[i] = points[i]
		_points[i].text = "%d" % points[i]
		_taken[i].text = "%d %s" % [cards[i], words.ronda_cards]


## Whose turn it is.
func say(line: String, yours: bool) -> void:
	_say.text = line
	_say.modulate = GAIN_COLOR if yours else CREAM


func toast(line: String, points: int, yours: bool) -> void:
	_toast.text = line + ("  %d+" % points if points > 0 else "")
	_toast.modulate = GOLD_COLOR if yours else LOSS_COLOR
	_toast_left = toast_seconds


func hide_count() -> void:
	_count.visible = false


## `prize` is 0 for a lost game.
func show_end(won: bool, prize: int) -> void:
	_panel.visible = false
	_end.visible = true
	_end_title.text = words.ronda_won_title if won else words.ronda_lost_title
	_end_title.modulate = GOLD_COLOR if won else LOSS_COLOR
	(%EndReason as Label).text = words.ronda_won if won else words.ronda_lost
	(%Prize as Control).visible = prize > 0
	(%PrizeNumber as Label).text = "+%d" % prize


## Black before another place is shown.
func close_curtain() -> Tween:
	_opening.kill()
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, 0.3)
	return closing
