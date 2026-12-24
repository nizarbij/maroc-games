class_name HomeHud
extends CanvasLayer
## The words of the last scene, and what Simo brought home.

signal again_pressed

const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)

@export var words: ShopWords
@export var sheet: Texture2D
@export var curtain_seconds: float = 0.9

@onready var _said: Label = %Said
@onready var _end: Control = %EndScreen
@onready var _grid: GridContainer = %Grid
@onready var _sample: Control = %Sample
@onready var _curtain: ColorRect = %Curtain


func _ready() -> void:
	(%EndTitle as Label).text = words.home_title
	(%EndTitle as Label).modulate = GOLD_COLOR
	(%AgainButton as Button).text = words.home_again
	(%AgainButton as Button).pressed.connect(again_pressed.emit)
	_end.visible = false
	_curtain.visible = true
	var opening: Tween = create_tween()
	opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.4)
	opening.tween_callback(_curtain.hide)


func tell(line: String) -> void:
	_said.text = line


func show_end(shop: ShopConfig) -> void:
	_said.text = ""
	_end.visible = true
	_end.modulate.a = 0.0
	create_tween().tween_property(_end, "modulate:a", 1.0, 0.6)
	var spent: int = 0
	_grid.remove_child(_sample)
	for good: int in Wallet.goods:
		var many: int = Wallet.goods[good]
		spent += many * shop.price(good)
		var one: Control = _sample.duplicate()
		(one.get_node("Picture") as TextureRect).texture = shop.cell(good, sheet)
		(one.get_node("Many") as Label).text = "×%d" % many
		_grid.add_child(one)
	_sample.queue_free()
	_grid.visible = not Wallet.goods.is_empty()
	(%EndReason as Label).text = words.home_empty if Wallet.goods.is_empty() else words.home_full
	(%Spent as Label).visible = spent > 0
	(%Spent as Label).text = words.home_spent % spent
