class_name RunHud
extends CanvasLayer
## Everything written on the screen: the title, the run, the end. All words come from
## HudWords, in Darija. During a run the middle stays empty, for the street.

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GAIN_COLOR: Color = Color(0.66, 0.96, 0.58)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)
const CHANGE_SECONDS: float = 0.9
const TOAST_SECONDS: float = 1.5
const WARNING_SECONDS: float = 1.5
## The reason is said after the title of the end.
const REASON_AFTER: float = 1.3

@export var words: HudWords
## The picture opens from black while the graphics card prepares its first frames.
@export_range(0.0, 5.0, 0.1) var curtain_seconds: float = 0.9
@export_range(0.1, 3.0, 0.1) var curtain_fade_seconds: float = 0.6
## The clock turns red below this.
@export var hurry_seconds: float = 8.0
## Smaller gains than this do not pop up.
@export var smallest_popup: int = 15
## The scene of the next round. Without one, its buttons stay hidden.
@export_file("*.tscn") var next_round: String
@export_file("*.tscn") var third_round: String
@export_file("*.tscn") var fourth_round: String
@export_file("*.tscn") var fifth_round: String
## Where the money is spent.
@export_file("*.tscn") var shop: String
@export_range(0.1, 2.0, 0.1) var leave_seconds: float = 0.3

var _distance: float = 0.0
var _score: int = 0
var _combo: int = 1
var _purse: int = 0
var _babouches: int = 0
var _has_errand: bool = false
var _change_left: float = 0.0
var _toast_left: float = 0.0
var _warning_left: float = 0.0
var _time: float = 0.0
var _leaving: bool = false
var _going_to: String = ""
## Opens the black curtain. Stopped when the player leaves before it is open, or the two would fight.
var _opening: Tween

@onready var _curtain: ColorRect = %Curtain
@onready var _title_screen: Control = %TitleScreen
@onready var _play_button: Button = %PlayButton
@onready var _intro: Label = %Intro
@onready var _floating: Array[Node] = %Floating.get_children()
@onready var _run_panel: Control = %RunPanel
@onready var _pause_button: Button = %PauseButton
@onready var _special_label: Label = %SpecialLabel
@onready var _babouche_box: Control = %BaboucheBox
@onready var _babouche_label: Label = %BaboucheLabel
@onready var _purse_label: Label = %PurseLabel
@onready var _purse_icon: TextureRect = %PurseIcon
@onready var _score_label: Label = %ScoreLabel
@onready var _combo_label: Label = %ComboLabel
@onready var _errand_box: Control = %ErrandBox
@onready var _clock_label: Label = %ClockLabel
@onready var _order_label: Label = %OrderLabel
@onready var _guide_label: Label = %GuideLabel
@onready var _change_label: Label = %ChangeLabel
@onready var _toast_label: Label = %ToastLabel
@onready var _warning_label: Label = %WarningLabel
@onready var _baraka_bar: ProgressBar = %BarakaBar
@onready var _baraka_label: Label = %BarakaLabel
@onready var _end_panel: Control = %EndScreen
@onready var _shade: ColorRect = $EndScreen/Shade
@onready var _card: Control = $EndScreen/Card
@onready var _end_title: Label = %EndTitle
@onready var _end_reason: Label = %EndReason
@onready var _end_score: Label = %EndScore
@onready var _end_purse: Label = %EndPurse
@onready var _again_button: Button = %AgainButton
@onready var _next_button: Button = %RoundTwoButton
@onready var _next_title_button: Button = %RoundTwoTitle
@onready var _third_title_button: Button = %RoundThreeTitle
@onready var _fourth_title_button: Button = %RoundFourTitle
@onready var _fifth_title_button: Button = %RoundFiveTitle
@onready var _shop_title_button: Button = %ShopTitle


func _ready() -> void:
	EventBus.run_state_changed.connect(_on_run_state_changed)
	EventBus.run_ended.connect(_on_run_ended)
	EventBus.special_status_changed.connect(_on_special_status_changed)
	EventBus.babouches_changed.connect(_on_babouches_changed)
	EventBus.babouches_empty.connect(func() -> void: _tell(words.empty, LOSS_COLOR, true))
	EventBus.babouche_found.connect(func() -> void: _tell(words.found, GOLD_COLOR, false))
	EventBus.special_wasted.connect(func(target: Obstacle) -> void: _tell(words.shame if target.respected else words.stuck, LOSS_COLOR, true))
	EventBus.near_missed.connect(func(_target: Obstacle) -> void: _tell(words.near, GOLD_COLOR, false))
	EventBus.coin_taken.connect(_on_coin_taken)
	EventBus.purse_changed.connect(_on_purse_changed)
	EventBus.score_changed.connect(_on_score_changed)
	EventBus.combo_changed.connect(_on_combo_changed)
	EventBus.baraka_changed.connect(_on_baraka_changed)
	EventBus.run_progressed.connect(_on_run_progressed)
	EventBus.errand_changed.connect(_on_errand_changed)
	EventBus.errand_progressed.connect(_on_errand_progressed)
	EventBus.errand_done.connect(_on_errand_done)
	EventBus.errand_missed.connect(func(line: String) -> void: _tell(line, LOSS_COLOR, true))
	EventBus.warned.connect(_on_warned)
	_pause_button.pressed.connect(EventBus.pause_requested.emit)
	_play_button.pressed.connect(EventBus.jump_requested.emit)
	_again_button.pressed.connect(EventBus.jump_requested.emit)
	_next_button.pressed.connect(_leave_for.bind(next_round))
	_next_title_button.pressed.connect(_leave_for.bind(next_round))
	_third_title_button.pressed.connect(_leave_for.bind(third_round))
	_third_title_button.visible = third_round != ""
	_fourth_title_button.pressed.connect(_leave_for.bind(fourth_round))
	_fourth_title_button.visible = fourth_round != ""
	_fifth_title_button.pressed.connect(_leave_for.bind(fifth_round))
	_fifth_title_button.visible = fifth_round != ""
	_shop_title_button.pressed.connect(_leave_for.bind(shop))
	_shop_title_button.visible = shop != ""
	_next_title_button.visible = next_round != ""
	_write_words()
	_on_run_state_changed(RunController.State.READY)
	_curtain.visible = true
	_opening = create_tween()
	_opening.tween_interval(curtain_seconds)
	_opening.tween_property(_curtain, "modulate:a", 0.0, curtain_fade_seconds)
	_opening.tween_callback(_curtain.hide)


func _write_words() -> void:
	(%Title as Label).text = words.title
	(%Subtitle as Label).text = words.subtitle
	_play_button.text = words.play
	_again_button.text = words.again
	_next_button.text = words.round_two
	_next_title_button.text = words.round_two
	_third_title_button.text = words.round_three
	_fourth_title_button.text = words.round_four
	_fifth_title_button.text = words.round_five
	_shop_title_button.text = words.round_shop
	(%HelpLane as Label).text = words.help_lane
	(%HelpJump as Label).text = words.help_jump
	(%HelpSlide as Label).text = words.help_slide
	(%HelpThrow as Label).text = words.help_throw
	(%HelpPause as Label).text = words.help_pause


## The story of the map, under the title.
func show_intro(text: String) -> void:
	_intro.text = text


## The next place is read from the disk behind the black curtain, without freezing the window.
func _leave_for(place: String) -> void:
	if _leaving:
		return
	_leaving = true
	_going_to = place
	ResourceLoader.load_threaded_request(place)
	_opening.kill()
	_curtain.visible = true
	create_tween().tween_property(_curtain, "modulate:a", 1.0, leave_seconds)


func _leave_when_ready() -> void:
	if _curtain.modulate.a < 1.0 or ResourceLoader.load_threaded_get_status(_going_to) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	_leaving = false
	var place: PackedScene = ResourceLoader.load_threaded_get(_going_to) as PackedScene
	if place == null:
		_curtain.visible = false
		return
	get_tree().change_scene_to_packed(place)


func _process(delta: float) -> void:
	if _leaving:
		_leave_when_ready()
	_change_left = _fade(_change_label, _change_left - delta, CHANGE_SECONDS)
	_toast_left = _fade(_toast_label, _toast_left - delta, TOAST_SECONDS)
	_warning_left = _fade(_warning_label, _warning_left - delta, WARNING_SECONDS)
	if _title_screen.visible:
		_time += delta
		# Coins and babouches float in front of the gate; the button breathes.
		for i: int in _floating.size():
			var each: Control = _floating[i]
			each.pivot_offset = each.size * 0.5
			each.rotation = sin(_time * 1.1 + i * 1.7) * 0.10
			each.scale = Vector2.ONE * (1.0 + 0.04 * sin(_time * 1.6 + i * 2.3))
		_play_button.pivot_offset = _play_button.size * 0.5
		_play_button.scale = Vector2.ONE * (1.0 + 0.025 * sin(_time * 3.0))


func _fade(label: Label, left: float, whole: float) -> float:
	left = maxf(0.0, left)
	label.visible = left > 0.0
	label.modulate.a = minf(1.0, left / whole * 2.0)
	return left


func _toast(line: String, color: Color) -> void:
	_toast_label.text = line
	_toast_label.modulate = color
	_toast_left = TOAST_SECONDS


## Shown and heard.
func _tell(line: String, color: Color, urgent: bool) -> void:
	_toast(line, color)
	EventBus.announced.emit(line, urgent)


func _on_run_state_changed(state: RunController.State) -> void:
	var running: bool = state == RunController.State.RUNNING
	var over: bool = state == RunController.State.GAME_OVER or state == RunController.State.WIN
	_title_screen.visible = state == RunController.State.READY
	_run_panel.visible = running
	_errand_box.visible = _has_errand
	_combo_label.visible = _combo > 1
	_end_panel.visible = over
	# The winner stands on the left in his new clothes: the card leaves him the place.
	var won: bool = state == RunController.State.WIN
	_next_button.visible = won and next_round != ""
	_shade.color.a = 0.12 if won else 0.55
	_card.position.x = (_end_panel.size.x - _card.size.x) * (0.94 if won else 0.5)
	if running:
		EventBus.announced.emit(words.go, true)
	if over:
		_end_title.modulate = GOLD_COLOR if state == RunController.State.WIN else LOSS_COLOR
		_end_score.text = "%d %s  ·  %d %s" % [_score, words.points, roundi(_distance), words.metres]
		_end_purse.text = "%d" % _purse


func _on_run_ended(title: String, reason: String) -> void:
	_end_title.text = title
	_end_reason.text = reason
	EventBus.announced.emit(title, true)
	create_tween().tween_callback(func() -> void: EventBus.announced.emit(reason, true)).set_delay(REASON_AFTER)


func _on_run_progressed(distance: float, _speed: float) -> void:
	_distance = distance


## Maps without babouches show a line of text instead.
func _on_special_status_changed(text: String) -> void:
	_special_label.text = text


func _on_babouches_changed(count: int) -> void:
	_babouche_box.visible = true
	_babouche_label.text = "×%d" % count
	_babouche_label.modulate = CREAM if count > 1 else LOSS_COLOR
	if count > _babouches:
		_pop(_babouche_box)
	_babouches = count


func _on_coin_taken(dirhams: int) -> void:
	if dirhams == 5:
		_tell(words.five, GOLD_COLOR, false)
	elif dirhams == 10:
		_tell(words.ten, GOLD_COLOR, true)


func _on_purse_changed(dirhams: int, change: int) -> void:
	_purse = dirhams
	_purse_label.text = "%d" % dirhams
	if change > 0:
		_pop(_purse_icon)


## A short jump of an icon, when its number goes up.
func _pop(what: Control) -> void:
	what.pivot_offset = what.size * 0.5
	var jump: Tween = create_tween()
	jump.tween_property(what, "scale", Vector2.ONE * 1.28, 0.06)
	jump.tween_property(what, "scale", Vector2.ONE, 0.16)


## Only the big changes pop up. Metres and coins count quietly.
func _on_score_changed(value: int, change: int) -> void:
	_score = value
	_score_label.text = "%d" % value
	if change >= 0 and change < smallest_popup:
		return
	_change_label.text = "%+d" % change
	_change_label.modulate = LOSS_COLOR if change < 0 else GAIN_COLOR
	_change_left = CHANGE_SECONDS


func _on_combo_changed(combo: int) -> void:
	var better: bool = combo > _combo
	_combo = combo
	_combo_label.text = "×%d" % combo
	_combo_label.visible = combo > 1
	if better:
		_pop(_combo_label)
	if better and combo >= 4:
		_tell(words.combo, GOLD_COLOR, false)


func _on_baraka_changed(share: float, burning: bool) -> void:
	_baraka_bar.value = share
	var full: bool = share >= 1.0 and not burning
	if full and _baraka_label.text != words.baraka_full:
		_tell(words.baraka_full, GOLD_COLOR, false)
	_baraka_label.text = words.baraka_full if full else words.baraka
	_baraka_label.modulate = GOLD_COLOR if burning or full else CREAM


func _on_errand_changed(text: String, number: int, total: int) -> void:
	_has_errand = true
	_order_label.text = "%s  %d/%d" % [text, number, total]
	if _run_panel.visible:
		EventBus.announced.emit(text, false)


func _on_errand_progressed(metres: float, lane_x: float, seconds: float) -> void:
	_clock_label.text = "%d" % ceili(seconds)
	_clock_label.modulate = LOSS_COLOR if seconds < hurry_seconds else CREAM
	_guide_label.text = "%d %s %s" % [roundi(metres), words.metres, words.to_left if lane_x < 0.0 else words.to_right]


func _on_errand_done(line: String, seconds: int) -> void:
	_tell(line, GAIN_COLOR, true)
	_change_label.text = "+%d" % seconds
	_change_label.modulate = GAIN_COLOR
	_change_left = CHANGE_SECONDS


## Shown above the lane that must be left.
func _on_warned(lane_x: float, line: String) -> void:
	_warning_label.text = line
	_warning_label.modulate = LOSS_COLOR
	var shift: float = signf(lane_x) * get_viewport().get_visible_rect().size.x * 0.22 if absf(lane_x) > 0.1 else 0.0
	_warning_label.offset_left = shift
	_warning_label.offset_right = shift
	_warning_left = WARNING_SECONDS
