class_name ShopController
extends Node3D
## The grocer's shop, where the dirhams of all the games are spent. Simo stands before the
## counter and is seen through his own eyes. The room carries its own light (lit_room.gdshader);
## only the grocer, the bag and the good in the air are lit by lamps.

enum State { WAITING, SHOPPING, LEAVING }

const STAND: StringName = &"shop/stand"

@export var config: ShopConfig
@export_file("*.tscn") var home: String
@export_file("*.tscn") var games: String
@export var clips: AnimationLibrary

var state: State = State.WAITING
## The place of the chosen good in config.stock, or -1.
var picked: int = -1

var _words: ShopWords
var _time: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
## Where each good stands on the counter.
var _places: Dictionary[int, Transform3D] = {}
var _lifted: Node3D
var _lift: Tween
var _bought: int = 0

@onready var _goods: Node3D = $Goods
@onready var _bag: GroceryBag = $Bag
@onready var _camera: Camera3D = $Camera
@onready var _hud: ShopHud = $ShopHud
@onready var _street: AudioStreamPlayer = $StreetSound
@onready var _grocer: AnimationPlayer = $Grocer.find_children("*", "AnimationPlayer", true, false)[0]


func _ready() -> void:
	_words = _hud.words
	# The counter already shows every good. These are the ones that rise and fly.
	for good: int in config.stock:
		var body: Node3D = _goods.get_node("good_%02d" % good)
		_places[good] = body.transform
		body.visible = false
	(_goods.get_node("bag") as Node3D).visible = false
	_bag.position = config.bag_at
	_bag.scale = Vector3.ONE * config.bag_scale
	_write_prices()
	_grocer.add_animation_library(&"shop", clips)
	_grocer.animation_finished.connect(func(_clip: StringName) -> void: _grocer.play(STAND, 0.3))
	_grocer.play(STAND)
	_hud.setup(config)
	_hud.play_pressed.connect(start)
	_hud.buy_pressed.connect(buy)
	_hud.return_pressed.connect(give_back)
	_hud.home_pressed.connect(go_home)
	_hud.earn_pressed.connect(func() -> void: Menu.go_to(games))
	Wallet.goods_changed.connect(_hud.show_list)
	_hud.show_list()
	for good: int in Wallet.goods:
		for i: int in Wallet.goods[good]:
			_bag.lay_in(GroceryBag.thing(good))
	(_street.stream as AudioStreamOggVorbis).loop = true
	_street.volume_db = config.street_db
	_street.play()
	_view_from = config.title_from
	_view_at = config.title_at
	_camera.fov = config.field_of_view
	_place_camera(1.0)


func _write_prices() -> void:
	for good: int in config.stock:
		var label: Label3D = Label3D.new()
		label.text = "%d %s" % [config.price(good), _words.shop_dirhams]
		label.font = _hud.writing
		label.font_size = 64
		label.pixel_size = 0.00088
		label.outline_size = 0
		label.modulate = Color(0.55, 0.05, 0.04)
		label.position = _goods.get_node("tag_%02d" % good).position + Vector3(0.0, 0.0, 0.002)
		add_child(label)


func start() -> void:
	if state != State.WAITING:
		return
	state = State.SHOPPING
	_hud.show_shop()
	_say(_words.shop_hello, config.hello_seconds)
	_grocer.play(&"shop/talk", 0.3)
	pick(3)


func _say(line: String, seconds: float) -> void:
	_hud.say(line, seconds)


# --- Choosing -----------------------------------------------------------------------------

func pick(place: int) -> void:
	if place == picked or state != State.SHOPPING:
		return
	_put_down()
	picked = place
	if place < 0:
		_hud.hide_offer()
		return
	var good: int = config.stock[place]
	_lifted = _goods.get_node("good_%02d" % good)
	_lifted.visible = true
	_lifted.transform = _places[good]
	_lifted.reset_physics_interpolation()
	var up: Vector3 = _places[good].origin + config.rises
	_lift = create_tween().set_parallel()
	_lift.tween_property(_lifted, "position", up, config.rise_seconds).set_trans(Tween.TRANS_SINE)
	_lift.tween_property(_lifted, "scale", _places[good].basis.get_scale() * config.grows, config.rise_seconds)
	_hud.show_offer(good)


func _put_down() -> void:
	if _lifted != null:
		_lift.kill()
		_lifted.visible = false
		_lifted = null


## The good under the mouse, or -1.
func place_under(at: Vector2) -> int:
	var best: int = -1
	var near: float = config.reach * get_viewport().get_visible_rect().size.y / 720.0
	for i: int in config.stock.size():
		var middle: Vector3 = _places[config.stock[i]].origin + Vector3(0.0, 0.07, 0.0)
		var away: float = _camera.unproject_position(middle).distance_to(at)
		if away < near:
			near = away
			best = i
	return best


func _step(across: int, back: int) -> void:
	var row: int = maxi(0, picked) / config.in_a_row
	var column: int = maxi(0, picked) % config.in_a_row
	row = clampi(row + back, 0, config.stock.size() / config.in_a_row - 1)
	pick(row * config.in_a_row + posmod(column + across, config.in_a_row))


# --- Buying -------------------------------------------------------------------------------

func buy() -> void:
	if state != State.SHOPPING or picked < 0:
		return
	var good: int = config.stock[picked]
	if not Wallet.buy(good, config.price(good)):
		_say(_words.shop_no_money, config.said_seconds)
		_hud.refuse()
		return
	var thing: Node3D = GroceryBag.thing(good)
	thing.transform = _lifted.transform
	_goods.add_child(thing)
	_fly_into_bag(thing)
	_grocer.play(&"shop/take", 0.2)
	_say([_words.shop_thanks_1, _words.shop_thanks_2, _words.shop_thanks_3][_bought % 3], config.said_seconds)
	_bought += 1


func _fly_into_bag(thing: Node3D) -> void:
	var from: Transform3D = thing.transform
	var over: Vector3 = config.bag_at + Vector3(0.0, 0.45, 0.0)
	var flight: Tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	flight.tween_method(func(t: float) -> void:
		thing.position = from.origin.lerp(over, t) + Vector3.UP * sin(t * PI) * config.fly_high
		thing.basis = Basis(Vector3(0.4, 1.0, 0.2).normalized(), t * TAU) * from.basis.scaled(Vector3.ONE * lerpf(1.0, 0.75, t)),
		0.0, 1.0, config.fly_seconds).set_trans(Tween.TRANS_SINE)
	flight.tween_callback(func() -> void:
		# Given back while it was still flying.
		if thing.has_meta(&"gone"):
			thing.queue_free()
		else:
			thing.remove_from_group(&"flying")
			_bag.lay_in(thing))
	thing.add_to_group(&"flying")


func give_back(good: int) -> void:
	if state != State.SHOPPING or not Wallet.give_back(good, config.price(good)):
		return
	_say(_words.shop_returned, config.said_seconds)
	if _bag.take_out(good):
		return
	for thing: Node in get_tree().get_nodes_in_group(&"flying"):
		if thing.get_meta(&"good") == good:
			thing.set_meta(&"gone", true)
			return


func go_home() -> void:
	if state != State.SHOPPING:
		return
	pick(-1)
	state = State.LEAVING
	_say(_words.shop_bye, config.bye_seconds + 1.0)
	_grocer.play(&"shop/talk", 0.3)
	await get_tree().create_timer(config.bye_seconds, false).timeout
	Menu.go_to(home)


# --- Every step ---------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_time += delta
	_place_camera(minf(1.0, delta / config.view_seconds * 2.2))
	if _lifted != null:
		_lifted.rotation.y = sin(_time * TAU * config.turns_per_second) * 0.5


func _place_camera(share: float) -> void:
	var from: Vector3 = config.view_from
	var at: Vector3 = config.view_at
	if state == State.WAITING:
		from = config.title_from + Vector3(sin(_time * 0.2) * 0.12, 0.0, 0.0)
		at = config.title_at
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_camera.look_at_from_position(_view_from, _view_at)


func _unhandled_input(event: InputEvent) -> void:
	if state == State.WAITING:
		if event.is_action_pressed(&"shoot"):
			start()
	elif state == State.SHOPPING:
		if event is InputEventMouseMotion:
			var under: int = place_under((event as InputEventMouseMotion).position)
			if under >= 0:
				pick(under)
		elif event is InputEventMouseButton:
			var click: InputEventMouseButton = event
			if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
				var under: int = place_under(click.position)
				if under >= 0:
					pick(under)
					buy()
		elif event.is_action_pressed(&"shoot"):
			buy()
		elif event.is_action_pressed(&"pass_ball") and picked >= 0:
			give_back(config.stock[picked])
		else:
			for way: Array in [[&"move_left", -1, 0], [&"move_right", 1, 0], [&"move_up", 0, 1], [&"move_down", 0, -1]]:
				if event.is_action_pressed(way[0]):
					_step(way[1], way[2])
