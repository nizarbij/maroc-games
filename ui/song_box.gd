class_name SongBox
extends CanvasLayer
## The radio of a scene: the name of the song, and two buttons to change it (B and N on a keyboard).
## The next song starts by itself. The next scene with the same list goes on where this one stopped.
## Without its files (they are not in the public repository) the box does not show.

@export var songs: SongList

## Song and seconds, kept between the scenes.
static var _number: int = 0
static var _seconds: float = 0.0

## The songs whose file exists.
var _here: Array[int] = []

@onready var _player: AudioStreamPlayer = %Player
@onready var _name: Label = %SongName


func _ready() -> void:
	for i: int in songs.files.size():
		if ResourceLoader.exists(songs.files[i]):
			_here.append(i)
	visible = not _here.is_empty()
	set_process_unhandled_input(visible)
	if not visible:
		return
	if _number not in _here:
		_number = _here[0]
	if OS.has_feature("mobile"):
		(%BackButton as Button).text = ""
		(%NextButton as Button).text = ""
	(%BackButton as Button).pressed.connect(change.bind(-1))
	(%NextButton as Button).pressed.connect(change.bind(1))
	_player.finished.connect(change.bind(1))
	_play(_seconds)


func _exit_tree() -> void:
	if _player.playing:
		_seconds = _player.get_playback_position()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"song_next"):
		change(1)
	elif event.is_action_pressed(&"song_back"):
		change(-1)


## One song further (1) or back (-1). After the last comes the first.
func change(step: int) -> void:
	_number = _here[posmod(_here.find(_number) + step, _here.size())]
	_play(0.0)


func title() -> String:
	return songs.titles[_number]


func _play(from: float) -> void:
	_player.stream = OptionalMusic.find(songs.files[_number])
	_player.volume_db = songs.volume_db + songs.gains[_number]
	_player.play(from)
	_name.text = title()
