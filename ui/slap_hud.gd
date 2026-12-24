class_name SlapHud
extends CanvasLayer
## Everything written on the screen in the fifth round. It only shows and listens: the
## controller decides.

signal play_pressed
signal lay_pressed
## One sticker more (1) or less (-1) on the next pile.
signal more_pressed(step: int)
signal gesture_pressed
signal stop_pressed
signal again_pressed
signal back_pressed
## To the grocer's, with the money.
signal shop_pressed

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)

@export var words: SlapWords
@export var toast_seconds: float = 1.7
@export var curtain_seconds: float = 0.7

## Opens the black curtain. Stopped when the player leaves before it is open, or the two would fight.
var _opening: Tween
var _toast_left: float = 0.0
var _shown: Array[int] = [0, 0, 0]

@onready var _title: Control = %TitleScreen
@onready var _panel: Control = %GamePanel
@onready var _toast: Label = %Toast
@onready var _say: Label = %Say
@onready var _gauge: SlapGauge = %Gauge
@onready var _end: Control = %EndScreen
@onready var _end_title: Label = %EndTitle
@onready var _curtain: ColorRect = %Curtain
@onready var _points: Array[Label] = [%Points0, %Points1, %Points2]
@onready var _plates: Array[Control] = [%Plate0, %Plate1, %Plate2]


func _ready() -> void:
	(%Title as Label).text = words.slap_title
	(%Subtitle as Label).text = words.slap_subtitle
	(%Intro as Label).text = words.slap_intro + "\n" + words.slap_rule
	(%StartButton as Button).text = words.slap_start
	(%LayButton as Button).text = words.slap_lay
	(%StopButton as Button).text = words.slap_stop
	(%HomeButton as Button).text = words.top_back
	(%BackButton as Button).text = words.top_back
	(%AgainButton as Button).text = words.again
	(%NextButton as Button).text = words.round_shop
	(%LessButton as Button).text = "−"
	(%MoreButton as Button).text = "+"
	(%HitWord as Label).text = words.slap_hit
	for i: int in 3:
		(get_node("%%Name%d" % i) as Label).text = name_of(i)
	for help: String in ["HelpMove", "KeyMove"]:
		(get_node("%" + help) as Label).text = words.slap_help_move
	for help: String in ["HelpHit", "KeyHit"]:
		(get_node("%" + help) as Label).text = words.slap_help_hit
	for help: String in ["HelpEffect", "KeyEffect"]:
		(get_node("%" + help) as Label).text = words.slap_help_effect
	for help: String in ["HelpChange", "KeyChange"]:
		(get_node("%" + help) as Label).text = words.slap_help_change
	(%HelpPause as Label).text = words.help_pause
	(%StartButton as Button).pressed.connect(play_pressed.emit)
	(%LayButton as Button).pressed.connect(lay_pressed.emit)
	(%StopButton as Button).pressed.connect(stop_pressed.emit)
	(%MoreButton as Button).pressed.connect(more_pressed.emit.bind(1))
	(%LessButton as Button).pressed.connect(more_pressed.emit.bind(-1))
	(%GestureButton as Button).pressed.connect(gesture_pressed.emit)
	(%AgainButton as Button).pressed.connect(again_pressed.emit)
	(%NextButton as Button).pressed.connect(shop_pressed.emit)
	(%HomeButton as Button).pressed.connect(back_pressed.emit)
	(%BackButton as Button).pressed.connect(back_pressed.emit)
	(%PauseButton as Button).pressed.connect(Menu.toggle)
	# A telephone has no keys. Many laptops have a touch screen too: they still show them.
	(%Keys as Control).visible = not OS.has_feature("mobile")
	_title.visible = true
	_panel.visible = false
	_end.visible = false
	_gauge.visible = false
	_curtain.visible = true
	_opening = create_tween()
	_opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.5)


func _process(delta: float) -> void:
	_toast_left = maxf(0.0, _toast_left - delta)
	_toast.visible = _toast_left > 0.0
	_toast.modulate.a = minf(1.0, _toast_left / toast_seconds * 2.5)


func name_of(who: int) -> String:
	return [words.slap_you, words.slap_second, words.slap_third][who]


func show_game() -> void:
	_title.visible = false
	_end.visible = false
	_panel.visible = true
	(%Choose as Control).visible = false
	_say.text = ""


## The hand, the force and their keys: only while a pile is struck.
func show_pads(shown: bool) -> void:
	(%Pads as Control).visible = shown


func show_choice(count: int, most: int) -> void:
	(%Choose as Control).visible = true
	(%ChooseWord as Label).text = words.slap_choose
	(%StakeNumber as Label).text = "%d" % count
	(%LessButton as Button).disabled = count <= 1
	(%MoreButton as Button).disabled = count >= most


func hide_choice() -> void:
	(%Choose as Control).visible = false


func show_score(points: Array[int]) -> void:
	for i: int in 3:
		if points[i] != _shown[i]:
			_points[i].pivot_offset = _points[i].size * 0.5
			var jump: Tween = create_tween()
			jump.tween_property(_points[i], "scale", Vector2.ONE * 1.5, 0.1)
			jump.tween_property(_points[i], "scale", Vector2.ONE, 0.35)
			_shown[i] = points[i]
		_points[i].text = "%d" % points[i]


## Whose turn it is: their plate is bright.
func show_turn(who: int) -> void:
	for i: int in 3:
		_plates[i].modulate = Color.WHITE if i == who or who < 0 else Color(0.62, 0.62, 0.62, 0.85)
	if who < 0:
		_say.text = ""
		return
	_say.text = words.slap_turn if who == 0 else "%s %s" % [words.slap_waits, name_of(who)]
	_say.modulate = GOLD_COLOR if who == 0 else CREAM


func show_gesture(hollow: bool) -> void:
	(%GestureButton as Button).text = words.slap_hollow if hollow else words.slap_flat


## The bar beside the hand while the force is being chosen.
func show_force(at: Vector2, force: float, good: Vector2, works: bool) -> void:
	_gauge.visible = true
	_gauge.position = (at + Vector2(74.0, -_gauge.size.y * 0.5)).clamp(Vector2(20.0, 90.0), _panel.size - _gauge.size - Vector2(20.0, 20.0))
	_gauge.show_force(force, good, works)


func hide_force() -> void:
	_gauge.visible = false


func toast(line: String, good: bool) -> void:
	_toast.text = line
	_toast.modulate = GOLD_COLOR if good else LOSS_COLOR
	_toast_left = toast_seconds


func show_end(title: String, reason: String, prize: int, won: bool) -> void:
	_panel.visible = false
	_end.visible = true
	_end_title.text = title
	_end_title.modulate = GOLD_COLOR if won else LOSS_COLOR
	(%EndReason as Label).text = reason
	(%Prize as Control).visible = prize > 0
	(%PrizeNumber as Label).text = "+%d" % prize


## Black before another place is shown.
func close_curtain() -> Tween:
	_opening.kill()
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, 0.3)
	return closing
