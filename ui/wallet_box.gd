class_name WalletBox
extends PanelContainer
## The dirhams of the whole game, with a coin. The number climbs when money comes in.

@export var climb_seconds: float = 0.8

var _shown: float = 0.0

@onready var _number: Label = $Row/Number
@onready var _coin: TextureRect = $Row/Coin


func _ready() -> void:
	_show(Wallet.dirhams)
	Wallet.changed.connect(_on_changed)


func _show(value: float) -> void:
	_shown = value
	_number.text = "%d" % roundi(value)


func _on_changed(dirhams: int, _change: int) -> void:
	create_tween().tween_method(_show, _shown, float(dirhams), climb_seconds)
	_coin.pivot_offset = _coin.size * 0.5
	var jump: Tween = create_tween()
	jump.tween_property(_coin, "scale", Vector2.ONE * 1.35, 0.08)
	jump.tween_property(_coin, "scale", Vector2.ONE, 0.25)
