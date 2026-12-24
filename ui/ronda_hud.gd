class_name RondaHud
extends CanvasLayer
## Everything written on the screen in the fourth round. It only shows and listens: the
## controller decides.

signal play_pressed(points: int)
signal again_pressed
signal back_pressed
signal pause_pressed

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GAIN_COLOR: Color = Color(0.66, 0.96, 0.58)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)

@export var words: RondaWords
@export var config: RondaConfig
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
@onready var _pause: Label = %PauseLabel
@onready var _curtain: ColorRect = %Curtain
@onready var _points: Array[Label] = [%PointsLeft, %PointsRight]
@onready var _taken: Array[Label] = [%CardsLeft, %CardsRight]


func _ready() -> void:
	(%Title as Label).text = words.ronda_title
	(%Subtitle as Label).text = words.ronda_subtitle
	(%Intro as Label).text = words.ronda_intro + "\n" + words.ronda_rule
	(%ShortButton as Button).text = words.ronda_short
	(%LongButton as Button).text = words.ronda_long
	(%HomeButton as Button).text = words.top_back
	(%BackButton as Button).text = words.top_back
	(%AgainButton as Button).text = words.again
	(%NameLeft as Label).text = words.ronda_you
	(%NameRight as Label).text = words.ronda_rival
	(%HelpChoose as Label).text = words.ronda_help_choose
	(%HelpPlay as Label).text = words.ronda_help_play
	(%HelpTouch as Label).text = words.ronda_help_touch
	(%HelpPause as Label).text = words.help_pause
	_pause.text = words.pause
	(%ShortButton as Button).pressed.connect(play_pressed.emit.bind(config.short_game))
	(%LongButton as Button).pressed.connect(play_pressed.emit.bind(config.long_game))
	(%AgainButton as Button).pressed.connect(again_pressed.emit)
	(%HomeButton as Button).pressed.connect(back_pressed.emit)
	(%BackButton as Button).pressed.connect(back_pressed.emit)
	(%PauseButton as Button).pressed.connect(pause_pressed.emit)
	_title.visible = true
	_panel.visible = false
	_end.visible = false
	_curtain.visible = true
	_opening = create_tween()
	_opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.5)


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


func show_count(cards: Array[int], points: Array[int]) -> void:
	_count.visible = true
	(%CountTitle as Label).text = words.ronda_count
	for i: int in 2:
		var line: Label = %CountLeft if i == 0 else %CountRight
		line.text = "%s\n%d %s\n%s" % [words.ronda_you if i == 0 else words.ronda_rival, cards[i], words.ronda_cards, "%d+" % points[i] if points[i] > 0 else "0"]
		line.modulate = GOLD_COLOR if points[i] > 0 else CREAM


func hide_count() -> void:
	_count.visible = false


## `prize` is 0 for a lost game.
func show_end(title: String, reason: String, prize: int) -> void:
	_panel.visible = false
	_end.visible = true
	_end_title.text = title
	_end_title.modulate = GOLD_COLOR if prize > 0 else LOSS_COLOR
	(%EndReason as Label).text = reason
	(%Prize as Control).visible = prize > 0
	(%PrizeNumber as Label).text = "+%d" % prize


func show_pause(paused: bool) -> void:
	_pause.visible = paused


## Black before another place is shown.
func close_curtain() -> Tween:
	_opening.kill()
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, 0.3)
	return closing
