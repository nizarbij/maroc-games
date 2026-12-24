class_name ShopHud
extends CanvasLayer
## Everything written on the screen at the grocer's: the good in the hand, the list of what was
## bought, the total. It only shows and listens: the controller decides.

signal play_pressed
signal buy_pressed
signal return_pressed(good: int)
signal home_pressed
signal earn_pressed

const LOSS_COLOR: Color = Color(1.0, 0.42, 0.32)
const GOLD_COLOR: Color = Color(1.0, 0.84, 0.4)

@export var words: ShopWords
@export var sheet: Texture2D
@export var writing: Font
@export var curtain_seconds: float = 0.7

var _config: ShopConfig
var _said_left: float = 0.0

@onready var _title: Control = %TitleScreen
@onready var _panel: Control = %GamePanel
@onready var _offer: Control = %Offer
@onready var _said: Label = %Said
@onready var _bubble: Control = %Bubble
@onready var _list: VBoxContainer = %List
@onready var _row: Control = %Row
@onready var _curtain: ColorRect = %Curtain


func _ready() -> void:
	(%Title as Label).text = words.shop_title
	(%Subtitle as Label).text = words.shop_subtitle
	(%Intro as Label).text = words.shop_intro
	(%StartButton as Button).text = words.shop_start
	(%HomeButton as Button).text = words.top_back
	(%ListTitle as Label).text = words.shop_list
	(%Empty as Label).text = words.shop_empty
	(%BuyButton as Button).text = words.shop_help_buy
	(%LeaveButton as Button).text = words.shop_home
	(%EarnButton as Button).text = words.shop_earn
	(%KeyChoose as Label).text = words.shop_help_choose
	(%KeyBuy as Label).text = words.shop_help_buy
	(%KeyBack as Label).text = words.shop_help_back
	(%StartButton as Button).pressed.connect(play_pressed.emit)
	(%BuyButton as Button).pressed.connect(buy_pressed.emit)
	(%LeaveButton as Button).pressed.connect(home_pressed.emit)
	(%EarnButton as Button).pressed.connect(earn_pressed.emit)
	(%HomeButton as Button).pressed.connect(earn_pressed.emit)
	(%Keys as Control).visible = not OS.has_feature("mobile")
	_list.remove_child(_row)
	_title.visible = true
	_panel.visible = false
	_bubble.visible = false
	_offer.visible = false
	_curtain.visible = true
	var opening: Tween = create_tween()
	opening.tween_property(_curtain, "modulate:a", 0.0, curtain_seconds).set_delay(0.4)
	opening.tween_callback(_curtain.hide)


func _exit_tree() -> void:
	if _row != null and _row.get_parent() == null:
		_row.free()


func setup(config: ShopConfig) -> void:
	_config = config


func _process(delta: float) -> void:
	_said_left = maxf(0.0, _said_left - delta)
	_bubble.visible = _said_left > 0.0
	_bubble.modulate.a = minf(1.0, _said_left * 3.0)


func show_shop() -> void:
	_title.visible = false
	_panel.visible = true
	# The front prices stand behind the keys.
	create_tween().tween_property(%Keys, "modulate:a", 0.0, 0.6).set_delay(_config.keys_seconds)


## The grocer speaks.
func say(line: String, seconds: float) -> void:
	_said.text = line
	_said_left = seconds


func show_offer(good: int) -> void:
	_offer.visible = true
	(%OfferPicture as TextureRect).texture = _config.cell(good, sheet)
	(%OfferName as Label).text = words.good(good)
	(%OfferPrice as Label).text = "%d %s" % [_config.price(good), words.shop_dirhams]
	(%OfferPrice as Label).modulate = GOLD_COLOR if Wallet.dirhams >= _config.price(good) else LOSS_COLOR


func hide_offer() -> void:
	_offer.visible = false


## Not enough money: the price shakes its head.
func refuse() -> void:
	var price: Label = %OfferPrice
	price.modulate = LOSS_COLOR
	price.pivot_offset = price.size * 0.5
	var shake: Tween = create_tween()
	for way: float in [0.12, -0.12, 0.08, 0.0]:
		shake.tween_property(price, "rotation", way, 0.06)


## The list of the shopping: a picture, the name, how many, the price of them all.
func show_list() -> void:
	for old: Node in _list.get_children():
		_list.remove_child(old)
		old.queue_free()
	var total: int = 0
	for good: int in Wallet.goods:
		var many: int = Wallet.goods[good]
		var cost: int = many * _config.price(good)
		total += cost
		var row: Button = _row.duplicate()
		(row.get_node("Line/Picture") as TextureRect).texture = _config.cell(good, sheet)
		(row.get_node("Line/Name") as Label).text = words.good(good)
		(row.get_node("Line/Many") as Label).text = "×%d" % many
		(row.get_node("Line/Cost") as Label).text = "%d" % cost
		row.pressed.connect(return_pressed.emit.bind(good))
		_list.add_child(row)
	(%Empty as Control).visible = Wallet.goods.is_empty()
	(%Total as Label).text = "%s: %d %s" % [words.shop_total, total, words.shop_dirhams]
	if _offer.visible:
		var price: int = (%OfferPrice as Label).text.to_int()
		(%OfferPrice as Label).modulate = GOLD_COLOR if Wallet.dirhams >= price else LOSS_COLOR
