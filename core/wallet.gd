extends Node
## Autoload: the dirhams of the whole game. Every round adds to them, they are kept on the disk
## (user:// is the game's own folder), and they are spent at the grocer's.

signal changed(dirhams: int, change: int)
## Something was bought, or given back.
signal goods_changed

const SAVED: String = "user://wallet.cfg"
const CASH: Array[AudioStream] = [preload("res://audio/cash_1.wav"), preload("res://audio/cash_5.wav"), preload("res://audio/cash_10.wav")]
const CASH_DB: float = -7.0

var dirhams: int = 0
## What Simo carries home: which good (its cell in packs.png) and how many.
var goods: Dictionary[int, int] = {}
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
		goods.assign(saved.get_value("wallet", "goods", {}))


## `heard` is false for coins that already rang when they were picked up.
func add(amount: int, heard: bool = true) -> void:
	if amount <= 0:
		return
	_set_to(dirhams + amount, amount)
	if heard:
		_ring(amount)


func _ring(amount: int) -> void:
	_sound.stream = CASH[0 if amount < 5 else (1 if amount < 10 else 2)]
	_sound.play()


## False when there is not enough.
func spend(amount: int) -> bool:
	if amount > dirhams:
		return false
	_set_to(dirhams - amount, -amount)
	return true


## A good goes into the bag and its price is paid. False when there is not enough money.
func buy(good: int, price: int) -> bool:
	if not spend(price):
		return false
	_ring(price)
	goods[good] = goods.get(good, 0) + 1
	_save()
	goods_changed.emit()
	return true


## The grocer takes a good back and returns the money.
func give_back(good: int, price: int) -> bool:
	if goods.get(good, 0) == 0:
		return false
	goods[good] -= 1
	if goods[good] == 0:
		goods.erase(good)
	add(price)
	goods_changed.emit()
	return true


## At home the bag is emptied: the next game begins with another one.
func empty_bag() -> void:
	goods.clear()
	_save()
	goods_changed.emit()


func _set_to(value: int, change: int) -> void:
	dirhams = value
	changed.emit(dirhams, change)
	_save()


func _save() -> void:
	if keeps:
		var saved: ConfigFile = ConfigFile.new()
		saved.set_value("wallet", "dirhams", dirhams)
		saved.set_value("wallet", "goods", goods)
		saved.save(SAVED)
