class_name TrombiaHud
extends CanvasLayer
## Everything written on the screen in the second round. It only shows: the controller decides.

signal play_pressed
signal back_pressed
signal next_pressed
signal pause_pressed

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GAIN_COLOR: Color = Color(0.66, 0.96, 0.58)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)
const WON_POINT: String = "★"
const FREE_POINT: String = "☆"
## The bar turns red below this.
const WEAK: float = 0.22

@export var words: TopWords
@export var toast_seconds: float = 1.6
@export var curtain_seconds: float = 0.7

## Opens the black curtain. Stopped when the player leaves before it is open, or the two would fight.
var _opening: Tween
var _toast_left: float = 0.0
var _time: float = 0.0

@onready var _title: Control = %TitleScreen
@onready var _play: Button = %PlayButton
@onready var _panel: Control = %GamePanel
@onready var _prompt: Label = %Prompt
@onready var _gauge: TopGauge = %Gauge
@onready var _toast: Label = %Toast
@onready var _bars: Array[ProgressBar] = [%BarLeft, %BarRight]
@onready var _points: Array[Label] = [%PointsLeft, %PointsRight]
@onready var _end: Control = %EndScreen
@onready var _end_title: Label = %EndTitle
@onready var _end_reason: Label = %EndReason
@onready var _pause: Label = %PauseLabel
@onready var _curtain: ColorRect = %Curtain


func _ready() -> void:
	(%Title as Label).text = words.top_title
	(%Subtitle as Label).text = words.top_subtitle
	(%Intro as Label).text = words.top_intro
	(%NameLeft as Label).text = words.top_you
	(%NameRight as Label).text = words.top_rival
	(%HelpWind as Label).text = words.top_help_wind
	(%HelpPush as Label).text = words.top_help_push
	(%HelpPause as Label).text = words.help_pause
	_pause.text = words.pause
	_play.text = words.play
	(%AgainButton as Button).text = words.again
	(%BackButton as Button).text = words.top_back
	(%HomeButton as Button).text = words.top_back
	_play.pressed.connect(play_pressed.emit)
	(%AgainButton as Button).pressed.connect(play_pressed.emit)
	(%BackButton as Button).pressed.connect(back_pressed.emit)
	(%HomeButton as Button).pressed.connect(back_pressed.emit)
	(%NextButton as Button).text = words.round_three
	(%NextButton as Button).pressed.connect(next_pressed.emit)
	(%PauseButton as Button).pressed.connect(pause_pressed.emit)
	show_title()
	_curtain.visible = true
	_opening = create_tween()
	_opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.5)


func _process(delta: float) -> void:
	_time += delta
	_toast_left = maxf(0.0, _toast_left - delta)
	_toast.visible = _toast_left > 0.0
	_toast.modulate.a = minf(1.0, _toast_left / toast_seconds * 2.5)
	if _title.visible:
		_play.pivot_offset = _play.size * 0.5
		_play.scale = Vector2.ONE * (1.0 + 0.025 * sin(_time * 3.0))
	if _prompt.visible:
		_prompt.pivot_offset = _prompt.size * 0.5
		_prompt.scale = Vector2.ONE * (1.0 + 0.02 * sin(_time * 5.0))


func show_title() -> void:
	_title.visible = true
	_panel.visible = false
	_end.visible = false


func show_game() -> void:
	_title.visible = false
	_panel.visible = true
	_end.visible = false


func show_end(title: String, reason: String, won: bool) -> void:
	_panel.visible = false
	_end.visible = true
	_end_title.text = title
	_end_title.modulate = GOLD_COLOR if won else LOSS_COLOR
	_end_reason.text = reason
	(%NextButton as Button).visible = won


func prompt(line: String, color: Color = CREAM) -> void:
	_prompt.text = line
	_prompt.modulate = color
	_prompt.visible = line != ""


func toast(line: String, color: Color = GOLD_COLOR) -> void:
	_toast.text = line
	_toast.modulate = color
	_toast_left = toast_seconds


func show_points(points: PackedInt32Array, needed: int) -> void:
	for i: int in 2:
		_points[i].text = WON_POINT.repeat(points[i]) + FREE_POINT.repeat(needed - points[i])


func show_spin(which: int, spin: float) -> void:
	_bars[which].value = spin
	_bars[which].modulate = Color(1.0, 0.45, 0.35) if spin < WEAK else Color.WHITE


func show_string(wound: float, from: float, to: float) -> void:
	_gauge.visible = true
	_gauge.show_value(TopGauge.Shows.STRING, wound, from, to)


## `needle` goes from -1 to 1.
func show_needle(needle: float, gold: float) -> void:
	_gauge.visible = true
	_gauge.show_value(TopGauge.Shows.PULL, needle * 0.5 + 0.5, 0.5 - gold * 0.5, 0.5 + gold * 0.5)


func hide_gauge() -> void:
	_gauge.visible = false


func show_pause(paused: bool) -> void:
	_pause.visible = paused


## Black before another place is shown.
func close_curtain() -> Tween:
	_opening.kill()
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, 0.3)
	return closing
