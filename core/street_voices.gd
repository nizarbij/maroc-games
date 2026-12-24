class_name StreetVoices
extends Node3D
## What people say, written over their heads, and a warning before a driver does something
## without a signal. Labels are made once and reused.

@export var label_count: int = 6
@export var talks_from: float = 17.0
@export var seconds: float = 1.7
## Never more than this many at the same time, or nobody would read them.
@export var at_once: int = 1
@export var pixel_size: float = 0.0046
@export var font: Font = preload("res://ui/fonts/Lalezar-Regular.ttf")
## From this distance on, words keep the same size on the screen.
@export var full_size_at: float = 6.0
@export var word_color: Color = Color(1.0, 0.97, 0.88)
@export var answer_color: Color = Color(1.0, 0.86, 0.42)
@export var alarm_color: Color = Color(1.0, 0.3, 0.16)


class Bubble:
	var label: Label3D
	var actor: StreetActor
	var left: float = 0.0


var _track: GreyboxTrack
var _life: StreetLife
var _mover: LaneMover
var _bubbles: Array[Bubble] = []
var _alarms: Array[Label3D] = []
## The meeting point at which each one last spoke, so that nobody repeats themselves.
var _said: Dictionary[StreetActor, float] = {}


func setup(track: GreyboxTrack, life: StreetLife, mover: LaneMover) -> void:
	_track = track
	_life = life
	_mover = mover
	for i: int in label_count:
		var bubble: Bubble = Bubble.new()
		bubble.label = _new_label(60)
		_bubbles.append(bubble)
	for i: int in 3:
		var alarm: Label3D = _new_label(190)
		alarm.text = "!"
		alarm.modulate = alarm_color
		_alarms.append(alarm)
	EventBus.habit_corrected.connect(_on_corrected)


func reset() -> void:
	_said.clear()
	for bubble: Bubble in _bubbles:
		bubble.left = 0.0
		bubble.actor = null
		bubble.label.visible = false
	for alarm: Label3D in _alarms:
		alarm.visible = false


func tick(delta: float) -> void:
	var busy: int = 0
	for bubble: Bubble in _bubbles:
		if bubble.actor == null:
			continue
		bubble.left -= delta
		if bubble.left <= 0.0 or bubble.actor.ahead < -2.0 or not bubble.actor.visible:
			bubble.actor = null
			bubble.label.visible = false
			continue
		busy += 1
		_follow(bubble)
	var alarm: int = 0
	for actor: StreetActor in _life.active():
		if alarm < _alarms.size() and actor.about_to_surprise(_mover.speed):
			_alarms[alarm].position = actor.position + Vector3.UP * (actor.words_height + 0.75)
			_alarms[alarm].visible = true
			alarm += 1
		if busy >= at_once or actor.words == "" or actor.cleared or actor.ahead < 4.0 or actor.ahead > talks_from:
			continue
		if _said.get(actor, INF) == actor.meets_at:
			continue
		_said[actor] = actor.meets_at
		_say(actor, actor.words, word_color)
		busy += 1
	for i: int in range(alarm, _alarms.size()):
		_alarms[i].visible = false


func _on_corrected(target: Obstacle) -> void:
	var actor: StreetActor = target as StreetActor
	if actor != null and not actor.answers.is_empty():
		_say(actor, actor.answers[randi() % actor.answers.size()], answer_color)


func _say(actor: StreetActor, words: String, color: Color) -> void:
	var chosen: Bubble = _bubbles[0]
	for bubble: Bubble in _bubbles:
		if bubble.actor == actor:
			chosen = bubble
			break
		if bubble.left < chosen.left:
			chosen = bubble
	chosen.actor = actor
	chosen.left = seconds
	chosen.label.text = words
	chosen.label.modulate = color
	chosen.label.visible = true
	_follow(chosen)
	EventBus.spoke.emit(actor, words)


func _follow(bubble: Bubble) -> void:
	bubble.label.position = bubble.actor.position + Vector3.UP * bubble.actor.words_height
	bubble.label.pixel_size = pixel_size * maxf(1.0, bubble.actor.ahead / full_size_at)


func _new_label(size: int) -> Label3D:
	var label: Label3D = Label3D.new()
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.pixel_size = pixel_size
	label.font_size = size
	label.outline_size = roundi(size * 0.34)
	label.outline_modulate = Color(0.12, 0.07, 0.05)
	label.double_sided = false
	label.no_depth_test = false
	label.render_priority = 2
	label.outline_render_priority = 1
	label.width = 760.0
	label.font = font
	label.text_direction = TextServer.DIRECTION_RTL
	label.language = "ar"
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	label.offset = Vector2(0, size * 0.5)
	label.visible = false
	_track.add_child(label)
	return label
