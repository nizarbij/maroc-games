extends Node
## Autoload: the dirhams of the whole game. Every round adds to them, they are kept on the disk
## (user:// is the game's own folder), and they are spent at the grocer's.

signal changed(dirhams: int, change: int)

const SAVED: String = "user://wallet.cfg"
const CASH: Array[AudioStream] = [preload("res://audio/cash_1.wav"), preload("res://audio/cash_5.wav"), preload("res://audio/cash_10.wav")]
const CASH_DB: float = -7.0

var dirhams: int = 0
## Tests and tools run without a window: they never touch the money of the player.
var keeps: bool = DisplayServer.get_name() != "headless"

var _sound: AudioStreamPlayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_sound = AudioStreamPlayer.new()
	_sound.bus = &"Coins"
	_sound.volume_db = CASH_DB
	add_child(_sound)
	var saved: ConfigFile = ConfigFile.new()
	if keeps and saved.load(SAVED) == OK:
		dirhams = saved.get_value("wallet", "dirhams", 0)


## `heard` is false for coins that already rang when they were picked up.
func add(amount: int, heard: bool = true) -> void:
	if amount <= 0:
		return
	_set_to(dirhams + amount, amount)
	if heard:
		_sound.stream = CASH[0 if amount < 5 else (1 if amount < 10 else 2)]
		_sound.play()


## False when there is not enough.
func spend(amount: int) -> bool:
	if amount > dirhams:
		return false
	_set_to(dirhams - amount, -amount)
	return true


func _set_to(value: int, change: int) -> void:
	dirhams = value
	changed.emit(dirhams, change)
	if keeps:
		var saved: ConfigFile = ConfigFile.new()
		saved.set_value("wallet", "dirhams", dirhams)
		saved.save(SAVED)
