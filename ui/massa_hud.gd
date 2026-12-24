class_name MassaHud
extends CanvasLayer
## Everything written on the screen in the third round, and the three big buttons with the stick
## for fingers. It only shows and listens: the controller decides.

signal play_pressed(each: int)
signal again_pressed
signal back_pressed
signal next_pressed
signal pause_pressed
signal shoot_down
signal shoot_up
signal pass_pressed
signal trick_pressed

enum Pad { SHOOT, PASS, TRICK }

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GAIN_COLOR: Color = Color(0.66, 0.96, 0.58)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)
const NO_FINGER: int = -1

@export var words: MassaWords
@export var toast_seconds: float = 1.5
@export var curtain_seconds: float = 0.7

## Where the finger pushes: at most 1 long.
var stick: Vector2 = Vector2.ZERO
## A finger that slides on the shoot button curls the ball: -1 up, 1 down.
var swipe: float = 0.0
var stick_pixels: float = 90.0

## Opens the black curtain. Stopped when the player leaves before it is open, or the two would fight.
var _opening: Tween
var _toast_left: float = 0.0
var _combo_left: float = 0.0
var _stick_finger: int = NO_FINGER
var _shoot_finger: int = NO_FINGER
var _from: Vector2 = Vector2.ZERO
var _shoot_from: Vector2 = Vector2.ZERO

@onready var _title: Control = %TitleScreen
@onready var _panel: Control = %GamePanel
@onready var _toast: Label = %Toast
@onready var _end: Control = %EndScreen
@onready var _end_title: Label = %EndTitle
@onready var _pause: Label = %PauseLabel
@onready var _curtain: ColorRect = %Curtain
@onready var _shoot: Control = %ShootPad
@onready var _pass: Control = %PassPad
@onready var _trick: Control = %TrickPad
@onready var _base: Control = %StickBase
@onready var _knob: Control = %StickKnob
@onready var _combo: Label = %Combo
@onready var _gauge: ShotGauge = %Gauge
@onready var _way: Control = %PassWay


func _ready() -> void:
	(%Title as Label).text = words.massa_title
	(%Subtitle as Label).text = words.massa_subtitle
	(%Intro as Label).text = words.massa_intro + "\n" + words.massa_rule + "\n" + words.massa_combo_help
	(%OneButton as Button).text = words.massa_one
	(%TwoButton as Button).text = words.massa_two
	(%HomeButton as Button).text = words.top_back
	(%BackButton as Button).text = words.top_back
	(%AgainButton as Button).text = words.again
	(%NextButton as Button).text = words.round_four
	(%NextButton as Button).pressed.connect(next_pressed.emit)
	(%ShootWord as Label).text = words.massa_shoot
	show_ball_is_yours(true)
	(%HelpMove as Label).text = words.massa_help_move
	(%HelpShoot as Label).text = words.massa_help_shoot
	(%HelpPass as Label).text = words.massa_help_pass
	(%HelpTrick as Label).text = words.massa_help_trick
	(%HelpPause as Label).text = words.help_pause
	_pause.text = words.pause
	(%KeyMove as Label).text = words.massa_help_move
	(%KeyShoot as Label).text = words.massa_shoot
	(%KeyPass as Label).text = words.massa_help_pass
	(%KeyTrick as Label).text = words.massa_help_trick
	(%PassWayWord as Label).text = words.massa_pass
	# A telephone has no keys. Many laptops have a touch screen too: they still show them.
	(%Keys as Control).visible = not OS.has_feature("mobile")
	(%OneButton as Button).pressed.connect(play_pressed.emit.bind(1))
	(%TwoButton as Button).pressed.connect(play_pressed.emit.bind(2))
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
	_combo_left = maxf(0.0, _combo_left - delta)
	_combo.visible = _combo_left > 0.0
	_combo.modulate.a = minf(1.0, _combo_left * 2.0)
	_toast.visible = _toast_left > 0.0
	_toast.modulate.a = minf(1.0, _toast_left / toast_seconds * 2.5)


## Several fingers at once: the left half of the screen is the stick, the right has the buttons.
func _input(event: InputEvent) -> void:
	if not _panel.visible or get_tree().paused:
		return
	if event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event
		if touch.pressed:
			_finger_down(touch.index, touch.position)
		elif touch.index == _stick_finger:
			_stick_finger = NO_FINGER
			stick = Vector2.ZERO
			_base.visible = false
		elif touch.index == _shoot_finger:
			_shoot_finger = NO_FINGER
			shoot_up.emit()
	elif event is InputEventScreenDrag:
		var drag: InputEventScreenDrag = event
		if drag.index == _stick_finger:
			stick = ((drag.position - _from) / stick_pixels).limit_length(1.0)
			_knob.position = (_base.size - _knob.size) * 0.5 + stick * _base.size * 0.3
		elif drag.index == _shoot_finger:
			swipe = clampf((drag.position.y - _shoot_from.y) / (stick_pixels * 0.5), -1.0, 1.0)


func _finger_down(index: int, at: Vector2) -> void:
	if _shoot.get_global_rect().has_point(at):
		_shoot_finger = index
		_shoot_from = at
		swipe = 0.0
		press(Pad.SHOOT)
		shoot_down.emit()
	elif _pass.visible and _pass.get_global_rect().has_point(at):
		press(Pad.PASS)
		pass_pressed.emit()
	elif _trick.get_global_rect().has_point(at):
		press(Pad.TRICK)
		trick_pressed.emit()
	elif at.x < _panel.size.x * 0.5 and at.y > _panel.size.y * 0.25:
		_stick_finger = index
		_from = at
		_base.visible = true
		_base.global_position = at - _base.size * 0.5
		_knob.position = (_base.size - _knob.size) * 0.5


## The button on the screen moves, also when a key was used.
func press(which: Pad) -> void:
	var pad: Control = [_shoot, _pass, _trick][which]
	pad.pivot_offset = pad.size * 0.5
	var push: Tween = create_tween()
	push.tween_property(pad, "scale", Vector2.ONE * 0.88, 0.05)
	push.tween_property(pad, "scale", Vector2.ONE, 0.14)


## Two buttons change their work: pass or change player, trick or tackle.
func show_ball_is_yours(yours: bool) -> void:
	(%PassWord as Label).text = words.massa_pass if yours else words.massa_switch
	(%TrickWord as Label).text = words.massa_trick if yours else words.massa_tackle


## Over the friend, while the ball may be passed: the key and the word.
func show_pass_way(shown: bool, at: Vector2) -> void:
	_way.visible = shown
	if shown:
		var most: Vector2 = _panel.size - _way.size - Vector2(12.0, 12.0)
		_way.position = (at - Vector2(_way.size.x * 0.5, _way.size.y)).clamp(Vector2(12.0, 84.0), most)


## In front of the garage the shoot button dives.
func show_dive(danger: bool) -> void:
	var word: String = words.massa_dive if danger else words.massa_shoot
	var label: Label = %ShootWord
	if label.text != word:
		label.text = word
		if danger:
			press(Pad.SHOOT)


## The move and the count, bigger and warmer with every move.
func show_combo(move: String, count: int, burns_from: int) -> void:
	_combo.text = "%s  x%d" % [move, count] if count > 1 else move
	_combo.modulate = CREAM.lerp(Color(1.0, 0.45, 0.12), clampf(float(count - 1) / (burns_from - 1), 0.0, 1.0))
	_combo_left = 1.6
	_combo.pivot_offset = _combo.size * 0.5
	var jump: Tween = create_tween()
	jump.tween_property(_combo, "scale", Vector2.ONE * (1.1 + 0.15 * count), 0.07)
	jump.tween_property(_combo, "scale", Vector2.ONE, 0.25)


func show_game(each: int) -> void:
	_title.visible = false
	_panel.visible = true
	_end.visible = false
	_pass.visible = each > 1
	(%RowPass as Control).visible = each > 1
	(%NameLeft as Label).text = words.massa_you if each == 1 else words.massa_yours
	(%NameRight as Label).text = words.massa_rival if each == 1 else words.massa_rivals


func show_goals(goals: PackedInt32Array) -> void:
	for i: int in 2:
		var label: Label = %GoalsLeft if i == 0 else %GoalsRight
		var text: String = "%d" % goals[i]
		if label.text != text and goals[i] > 0:
			label.pivot_offset = label.size * 0.5
			var jump: Tween = create_tween()
			jump.tween_property(label, "scale", Vector2.ONE * 1.6, 0.1)
			jump.tween_property(label, "scale", Vector2.ONE, 0.35)
		label.text = text


func show_end(title: String, reason: String, won: bool) -> void:
	_panel.visible = false
	_end.visible = true
	_end_title.text = title
	_end_title.modulate = GOLD_COLOR if won else LOSS_COLOR
	(%EndReason as Label).text = reason
	(%Prize as Control).visible = won
	(%NextButton as Control).visible = won


func show_prize(dirhams: int) -> void:
	(%PrizeNumber as Label).text = "+%d" % dirhams


func toast(line: String, color: Color = GOLD_COLOR) -> void:
	_toast.text = line
	_toast.modulate = color
	_toast_left = toast_seconds


## How strong a shot would be from here: red, yellow, green.
static func power_color(power: float) -> Color:
	return LOSS_COLOR.lerp(GOLD_COLOR, clampf(inverse_lerp(0.3, 0.6, power), 0.0, 1.0)).lerp(Color(0.35, 1.0, 0.4), clampf(inverse_lerp(0.6, 0.85, power), 0.0, 1.0))


## The bar over the head of the player, while the button is held.
func show_charge(shown: bool, at: Vector2, charge: float, too_much: float, most: float, power: float) -> void:
	_gauge.visible = shown
	if shown:
		_gauge.global_position = at - Vector2(_gauge.size.x * 0.5, _gauge.size.y)
		_gauge.show_charge(charge, too_much, most, power_color(power))


func show_pause(paused: bool) -> void:
	_pause.visible = paused


## Black before another place is shown.
func close_curtain() -> Tween:
	_opening.kill()
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, 0.3)
	return closing
